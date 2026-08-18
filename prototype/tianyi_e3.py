"""
Pocket Tianyi E3 — PSOLA + Spectral Envelope Preservation
Strategy: extract formant envelope from source, PSOLA-shift,
re-apply envelope to preserve voice timbre across pitch changes.
"""
import struct, os, numpy as np
from scipy.io import wavfile

SR = 22050
MAGIC = 0x50484E4D


def load_phoneme(path):
    with open(path, 'rb') as f:
        hdr = struct.unpack('<IIII', f.read(16))
        _, ns, sf, nm = hdr
        _ = f.read(nm * 4)
        pcm = np.frombuffer(f.read(ns * 2), dtype=np.int16).astype(np.float64)
    return pcm / 32768.0, sf / 100.0


def get_final(pinyin):
    initials = ['zh','ch','sh','b','p','m','f','d','t','n','l',
                'g','k','h','j','q','x','r','z','c','s','w','y']
    for init in initials:
        if pinyin.startswith(init):
            f = pinyin[len(init):]
            return f if f else pinyin
    return pinyin


def hanning(n):
    return 0.5 * (1.0 - np.cos(2*np.pi*np.arange(n)/(n-1))) if n>1 else np.ones(1)


def find_pitch_marks(pcm, min_f0=60, max_f0=500):
    n = len(pcm)
    pcm = pcm - np.mean(pcm)
    mp = SR // min_f0
    dp = SR // max_f0
    marks, pos = [], dp // 2
    for _ in range(400):
        if pos+mp >= n: break
        frame = pcm[pos:min(pos+mp*2, n)]
        frame -= np.mean(frame)
        corr = np.correlate(frame, frame, mode='full')
        corr = corr[len(corr)//2:]
        seg = corr[dp:min(len(corr), mp)]
        if len(seg)<2: break
        peak = np.argmax(seg)+dp
        if corr[peak] < 0.2*corr[0]: pos+=dp; continue
        marks.append(pos)
        pos += peak
    if len(marks)<3: marks=[0,440,880,1320]
    return np.array(marks, dtype=np.int32)


def extract_envelope(pcm, n_lift=40):
    """Extract smooth spectral envelope via cepstral liftering."""
    w = pcm[:min(2048,len(pcm))] * hanning(min(2048,len(pcm)))
    mag = np.abs(np.fft.rfft(w)) + 1e-8
    cep = np.fft.irfft(np.log(mag))
    if len(cep) > n_lift: cep[n_lift:] = 0
    cep[0] *= 0.5
    return np.exp(np.fft.rfft(cep))


def psola_shift_envelope(pcm, marks, src_freq, target_freq, vel=0.85):
    """PSOLA shift + spectral tilt compensation for formant preservation."""
    if len(marks)<3: return pcm*vel
    ratio = target_freq/src_freq
    ratio = max(0.6, min(1.6, ratio))

    # PSOLA shift
    periods = np.diff(marks); med = np.median(periods)
    hw = max(4, min(int(med*0.3), 40))
    n = len(pcm)
    out = np.zeros(int(n*2)+4096); phase = 0.0
    for i in range(len(marks)):
        c = marks[i]; s,e = c-hw, c+hw
        if s<0 or e>=n: continue
        seg = pcm[s:e]*hanning(e-s)*vel
        os_ = int(phase-hw); oe = os_+len(seg)
        if os_<0: seg=seg[-os_:]; os_=0; oe=len(seg)
        while oe>=len(out): out=np.pad(out,(0,4096))
        out[os_:oe]+=seg
        if i<len(marks)-1: phase+=periods[i]/ratio
    out = out[:int(phase*2)]

    # Spectral tilt compensation:
    # If pitch lowered (ratio<1): formants dropped → brighten with preemphasis
    # If pitch raised (ratio>1): formants rose → darken with deemphasis
    alpha = 0.5 * (1.0 - ratio)  # positive=boost highs, negative=cut highs
    if abs(alpha) > 0.02:
        # First-order shelf filter
        y = out.copy()
        for i in range(1, len(y)):
            y[i] = out[i] + alpha * out[i-1]
        mx_in, mx_out = np.max(np.abs(out)), np.max(np.abs(y))
        if mx_out > 1e-8:
            y = y * (mx_in / mx_out) * 0.9
        out = y

    mx = np.max(np.abs(out))
    if mx>1e-8: out = out/mx*0.9
    return out


def synthesize(text, melody, phoneme_dir, output_path):
    print(f"  {' '.join(text)}")
    segs=[]
    for pinyin,midi in zip(text, melody):
        fn=get_final(pinyin)
        fp=os.path.join(phoneme_dir,f'f_{fn}.raw')
        if not os.path.exists(fp): fp=os.path.join(phoneme_dir,'f_a.raw')
        if not os.path.exists(fp): continue
        pcm,sf=load_phoneme(fp)
        marks=find_pitch_marks(pcm)
        tf=440.0*(2**((midi-69)/12.0))
        seg=psola_shift_envelope(pcm,marks,sf,tf)
        fl=min(80,len(seg)//5)
        if fl>5:
            seg[:fl]*=np.linspace(0.1,1,fl)
            seg[-fl:]*=np.linspace(1,0.2,fl)
        segs.append(seg)
        print(f"    {pinyin}->{fn}  midi={midi}  {tf:.0f}Hz  r={tf/sf:.2f}")
    if not segs: return
    parts=[segs[0]]
    for s in segs[1:]:
        parts.append(np.zeros(int(0.01*SR)))
        parts.append(s)
    res=np.concatenate(parts)
    mx=np.max(np.abs(res))
    if mx>1e-8: res=res/mx*0.9
    wavfile.write(output_path,SR,(res*32767).astype(np.int16))
    print(f"  -> {output_path} ({len(res)/SR:.1f}s)")


if __name__=='__main__':
    data=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
        '..','firmware','pocket_tianyi','data'))
    print("="*50)
    print("  E3: PSOLA + Envelope Correction")
    print("="*50)
    synthesize(['yi','shan','yi','shan','liang','jing','jing'],
               [60,60,67,67,69,69,67], data,'e3_star.wav')
    synthesize(['ni','hao','shi','jie'],
               [64,64,62,62], data,'e3_nihao.wav')
    synthesize(['a']*8,[60,62,64,65,67,69,71,72],data,'e3_scale.wav')
    print("Done.")
