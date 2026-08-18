"""
Pocket Tianyi — CVVC Synthesis (Consonant + Vowel)
Consonant from c_*.raw (original speed), vowel from f_*.raw (PSOLA-shifted).
"""
import struct, os
import numpy as np
from scipy.io import wavfile

SR = 22050; MAGIC = 0x50484E4D


def load_phoneme(path):
    with open(path,'rb') as f:
        hdr=struct.unpack('<IIII',f.read(16))
        _,ns,sf,nm=hdr
        marks=struct.unpack(f'<{nm}I',f.read(nm*4))
        pcm=np.frombuffer(f.read(ns*2),dtype=np.int16).astype(np.float64)
    return pcm/32768.0, np.array(marks,dtype=np.int32), sf/100.0


def load_raw(path):
    """Load raw PCM file (c_*.raw / f_*.raw) — no header, just int16."""
    data=np.fromfile(path,dtype=np.int16).astype(np.float64)
    return data/32768.0


def get_initial_final(pinyin):
    """Split pinyin into (initial, final). Returns ('', final) for zero-initial."""
    # Zero-initial: starts with y/w or pure vowel
    zero_initials = {'yi':'','ya':'','ye':'','yao':'','you':'','yan':'','yin':'','yang':'',
                     'ying':'','yong':'','wu':'','wa':'','wo':'','wai':'','wei':'','wan':'',
                     'wen':'','wang':'','weng':'','yu':'','yue':'','yun':'','yuan':''}
    if pinyin in zero_initials:
        return ('', pinyin)
    # a, o, e, ai, ei, ao, ou, an, en, ang, er = zero initial
    pure_vowels = {'a','o','e','ai','ei','ao','ou','an','en','ang','eng','er'}
    if pinyin in pure_vowels:
        return ('', pinyin)

    # Real initial
    cons = ['zh','ch','sh','b','p','m','f','d','t','n','l',
            'g','k','h','j','q','x','r','z','c','s']
    for c in cons:
        if pinyin.startswith(c):
            f = pinyin[len(c):]
            if f: return (c, f)
    return ('', pinyin)


def hanning(n):
    return 0.5*(1.0-np.cos(2*np.pi*np.arange(n)/(n-1))) if n>1 else np.ones(1)


def find_pitch_marks(pcm, min_f0=50, max_f0=500):
    n=len(pcm); pcm=pcm-np.mean(pcm)
    mp=SR//min_f0; dp=SR//max_f0
    marks=[]; pos=dp//2
    for _ in range(500):
        if pos+mp>=n: break
        frame=pcm[pos:min(pos+mp*2,n)]; frame-=np.mean(frame)
        corr=np.correlate(frame,frame,mode='full')
        corr=corr[len(corr)//2:]
        seg=corr[dp:min(len(corr),mp)]
        if len(seg)<2: break
        peak=np.argmax(seg)+dp
        if corr[peak]<0.2*corr[0]: pos+=dp; continue
        marks.append(pos); pos+=peak
    if len(marks)<3: marks=[0,440,880,1320]
    return np.array(marks,dtype=np.int32)


def psola_shift(pcm, marks, src_freq, target_freq, vel=0.85):
    if len(marks)<3: return pcm*vel
    ratio=target_freq/src_freq; ratio=max(0.6,min(1.6,ratio))
    periods=np.diff(marks); med=np.median(periods)
    hw=max(4,min(int(med*0.3),40))
    n=len(pcm); out=np.zeros(int(n*2)+4096); phase=0.0
    for i in range(len(marks)):
        c=marks[i]; s,e=c-hw,c+hw
        if s<0 or e>=n: continue
        seg=pcm[s:e]*hanning(e-s)*vel
        os_=int(phase-hw); oe=os_+len(seg)
        if os_<0: seg=seg[-os_:]; os_=0; oe=len(seg)
        while oe>=len(out): out=np.pad(out,(0,4096))
        out[os_:oe]+=seg
        if i<len(marks)-1: phase+=periods[i]/ratio
    out=out[:int(phase*2)]
    mx=np.max(np.abs(out))
    if mx>1e-8: out=out/mx*0.9
    return out


def build_syllable(pinyin, midi_note, data_dir):
    init, final = get_initial_final(pinyin)

    # --- Load consonant: use onset of f_<init>.raw (full recording) ---
    # This preserves the natural consonant→vowel transition.
    cons = np.zeros(0)
    if init and len(init) > 0:
        fipath = os.path.join(data_dir, f'f_{init}.raw')
        if os.path.exists(fipath):
            raw_data = np.fromfile(fipath, dtype=np.int16).astype(np.float64) / 32768.0
            onset_len = min(int(0.12 * SR), len(raw_data) // 3)
            if onset_len > 50:
                cons = raw_data[:onset_len]
                cons = cons - np.mean(cons)
                # Short fade in, keep natural tail
                fi_l = min(15, len(cons)//6)
                if fi_l > 3: cons[:fi_l] *= np.linspace(0.2, 1, fi_l)
                # Very gentle tail fade for smooth handoff
                tail = min(20, len(cons)//4)
                if tail > 3: cons[-tail:] *= np.linspace(1, 0.5, tail)

    # --- Load vowel (PSOLA shift to target pitch) ---
    fpath = os.path.join(data_dir, f'f_{final}.raw')
    if not os.path.exists(fpath):
        fpath = os.path.join(data_dir, 'f_a.raw')
    if not os.path.exists(fpath):
        return np.zeros(SR // 2)

    vow, marks, src_freq = load_phoneme(fpath)
    if len(marks) < 3:
        marks = find_pitch_marks(vow)

    target_freq = 440.0 * (2 ** ((midi_note - 69) / 12.0))
    vow_shifted = psola_shift(vow, marks, src_freq, target_freq)

    # Abut consonant + vowel (consonant already has a natural decay)
    if len(cons) > 30 and len(vow_shifted) > 50:
        # Brief overlap at handoff
        ov = min(80, len(cons)//3, len(vow_shifted)//4)
        if ov > 5:
            fi, fo = np.linspace(0,1,ov), np.linspace(1,0,ov)
            cons[-ov:] *= fo
            vow_shifted[:ov] *= fi
        result = np.concatenate([cons, vow_shifted])
    else:
        result = vow_shifted

    # Smooth fade in (very short, just to prevent click)
    fi_len = min(40, len(result)//4)
    if fi_len > 3:
        result[:fi_len] *= np.linspace(0.3, 1, fi_len)

    # Smooth fade out
    fo_len = min(200, len(result)//4)
    if fo_len > 5:
        result[-fo_len:] *= np.linspace(1, 0.1, fo_len)

    # Cleanup
    result = result - np.mean(result)
    mx = np.max(np.abs(result))
    if mx > 1e-8: result = result / mx * 0.85

    return result


def synthesize(text, melody, data_dir, output_path):
    print(f"  {' '.join(text)}")
    segs = []
    for pinyin, midi in zip(text, melody):
        init, final = get_initial_final(pinyin)
        seg = build_syllable(pinyin, midi, data_dir)
        segs.append(seg)
        print(f"    {pinyin} [{init}+{final}] MIDI={midi} {len(seg)}smp")

    if not segs: return
    gap = np.zeros(int(0.006 * SR))
    parts = [segs[0]]
    for s in segs[1:]:
        parts.append(gap); parts.append(s)
    result = np.concatenate(parts)
    result = result - np.mean(result)
    mx = np.max(np.abs(result))
    if mx > 1e-8: result = result / mx * 0.9
    wavfile.write(output_path, SR, (result*32767).astype(np.int16))
    print(f"  -> {output_path} ({len(result)/SR:.1f}s)")


if __name__ == '__main__':
    data = os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..', 'firmware', 'pocket_tianyi', 'data'))

    print("=" * 55)
    print("  Pocket Tianyi — CVVC (Consonant+Vowel Synthesis)")
    print("=" * 55)

    synthesize(['yi','shan','yi','shan','liang','jing','jing'],
               [60,60,67,67,69,69,67], data, 'cvvc_star.wav')

    synthesize(['ni','hao','shi','jie'],
               [64,64,62,62], data, 'cvvc_nihao.wav')

    synthesize(['zhu','ni','sheng','ri','kuai','le'],
               [60,62,64,65,67,69], data, 'cvvc_birthday.wav')

    # 声母覆盖测试 — 每种辅音一个字
    print("\n[4] 声母覆盖测试")
    synthesize(['ba','pa','ma','fa','da','ta','na','la','ga','ka','ha'],
               [60]*11, data, 'cvvc_consonants1.wav')
    synthesize(['ji','qi','xi','zha','cha','sha','za','ca','sa','re'],
               [64]*10, data, 'cvvc_consonants2.wav')

    # 两只老虎
    print("\n[5] 两只老虎")
    synthesize(['liang','zhi','lao','hu','liang','zhi','lao','hu',
                'pao','de','kuai','pao','de','kuai'],
               [60,62,64,60,60,62,64,60, 65,67,65,65,67,65],
               data, 'cvvc_tiger.wav')

    # 韵母覆盖测试 — 同音高不同韵母
    print("\n[6] 韵母覆盖测试")
    synthesize(['a','e','i','o','u','ai','ei','ao','ou','an','en','ang'],
               [60]*12, data, 'cvvc_finals.wav')

    print("\nDone! Listen to cvvc_*.wav")
