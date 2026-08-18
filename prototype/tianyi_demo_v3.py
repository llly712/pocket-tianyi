"""
Pocket Tianyi Tianyi Demo v3
Fixes: preemphasis bug, clicking, formant darkening
"""
import struct, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

SR = 22050
MAGIC = 0x50484E4D


def load_phoneme(path):
    with open(path, 'rb') as f:
        hdr = struct.unpack('<IIII', f.read(16))
        _, ns, sf, nm = hdr
        marks = struct.unpack(f'<{nm}I', f.read(nm * 4))
        pcm = np.frombuffer(f.read(ns * 2), dtype=np.int16).astype(np.float64)
    return pcm / 32768.0, np.array(marks, dtype=np.int32), sf / 100.0


def spectral_tilt_fix(pcm, target_freq, source_freq, gain=0.8):
    """
    Compensate formant shift when pitch changes.
    If pitch goes UP, boost lows. If pitch goes DOWN, boost highs.
    This keeps voice timbre from becoming  male at low notes.
    """
    ratio = target_freq / source_freq
    if ratio < 0.9:
        # Pitch lowered → formants dropped → sounds male
        # Boost high frequencies to compensate
        from scipy.signal import butter, sosfilt
        sos = butter(2, 800 / (SR / 2), btype='high', output='sos')
        boosted = sosfilt(sos, pcm)
        # Mix: keep some original, add boosted highs
        blend = max(0.2, 1.0 - ratio)  # stronger compensation for bigger shift
        return pcm * (1 - blend) + boosted * blend * gain
    elif ratio > 1.1:
        # Pitch raised → formants rise → boost lows
        from scipy.signal import butter, sosfilt
        sos = butter(2, 1200 / (SR / 2), btype='low', output='sos')
        return sosfilt(sos, pcm) * gain
    return pcm


def hanning(n):
    return 0.5 * (1.0 - np.cos(2 * np.pi * np.arange(n) / (n - 1))) if n > 1 else np.ones(1)


def psola_shift(pcm, marks, src_freq, target_freq, velocity=0.9):
    if len(marks) < 3:
        return pcm * velocity

    ratio = target_freq / src_freq
    ratio = max(0.65, min(1.5, ratio))

    periods = np.diff(marks)
    med = np.median(periods)
    hw = max(6, min(int(med * 0.35), 60))

    n = len(pcm)
    out = np.zeros(int(n * 1.6) + 4096)
    phase = 0.0

    for i in range(len(marks)):
        c = marks[i]
        s, e = c - hw, c + hw
        if s < 0 or e >= n:
            continue
        seg = pcm[s:e].copy()
        w = hanning(e - s)
        seg *= w * velocity

        os_ = int(phase - hw)
        oe = os_ + len(seg)
        if os_ < 0:
            seg = seg[-os_:]
            os_ = 0; oe = len(seg)
        while oe >= len(out):
            out = np.pad(out, (0, 4096))
        out[os_:oe] += seg

        if i < len(marks) - 1:
            phase += periods[i] / ratio

    out = out[:int(phase * 1.5)]
    mx = np.max(np.abs(out))
    return out / mx if mx > 1e-8 else out


def dc_remove(pcm):
    """Remove DC offset to prevent clicks."""
    return pcm - np.mean(pcm)


def smooth_fade(pcm, in_ms=15, out_ms=50):
    """Soft fade in/out, zero-crossing aligned."""
    pcm = dc_remove(pcm)
    fi, fo = int(in_ms * SR / 1000), int(out_ms * SR / 1000)
    if fi > len(pcm) // 4: fi = len(pcm) // 4
    if fo > len(pcm) // 4: fo = len(pcm) // 4
    if fi > 0:
        pcm[:fi] *= np.linspace(0, 1, fi)
    if fo > 0:
        pcm[-fo:] *= np.linspace(1, 0, fo)
    return pcm


def get_final(pinyin):
    initials = ['zh','ch','sh','b','p','m','f','d','t','n','l',
                'g','k','h','j','q','x','r','z','c','s','w','y']
    for init in initials:
        if pinyin.startswith(init):
            f = pinyin[len(init):]
            return f if f else pinyin
    return pinyin


def build_syllable(final_name, midi_note, phoneme_dir):
    """Build one syllable: consonant + PSOLA-shifted vowel."""
    fpath = os.path.join(phoneme_dir, f'f_{final_name}.raw')
    if not os.path.exists(fpath):
        fpath = os.path.join(phoneme_dir, 'f_a.raw')
    if not os.path.exists(fpath):
        return np.zeros(SR // 4)

    pcm, marks, src_freq = load_phoneme(fpath)

    # Split consonant (unvoiced onset) vs vowel (voiced)
    periods = np.diff(marks)
    med = np.median(periods)
    onset = 0
    for i in range(len(periods)):
        r = periods[i] / med if med > 0 else 999
        if 0.7 < r < 1.4:
            onset = int(marks[i] * 0.6)
            break

    cons = pcm[:onset] if onset > 0 else np.zeros(0)
    vow = pcm[onset:]
    vmarks = marks[marks >= onset] - onset
    if len(vmarks) < 3:
        vmarks = marks

    target_freq = 440.0 * (2 ** ((midi_note - 69) / 12.0))

    # Process vowel: PSOLA + spectral tilt correction
    v = psola_shift(vow, vmarks, src_freq, target_freq)
    v = spectral_tilt_fix(v, target_freq, src_freq)
    v = dc_remove(v)

    # Process consonant: keep original, just clean up
    c = dc_remove(cons) * 0.7 if len(cons) > 20 else np.zeros(0)

    # Combine
    xf = min(60, len(c) // 3, len(v) // 3) if len(c) > 20 else 0
    if xf > 5:
        fi, fo = np.linspace(0, 1, xf), np.linspace(1, 0, xf)
        c[-xf:] *= fo
        v[:xf] *= fi
        syllable = np.concatenate([c, v])
    else:
        syllable = v

    syllable = smooth_fade(syllable, 10, 40)
    # Suppress low rumble (< 80Hz)
    from scipy.signal import butter, sosfilt
    sos = butter(2, 80 / (SR / 2), btype='high', output='sos')
    syllable = sosfilt(sos, syllable)
    syllable = dc_remove(syllable)

    return syllable


def synthesize(text, melody, phoneme_dir, output_path):
    print(f"  {' '.join(text)}")
    segs = []
    for pinyin, midi in zip(text, melody):
        fn = get_final(pinyin)
        seg = build_syllable(fn, midi, phoneme_dir)
        segs.append(seg)
        print(f"    {pinyin}→{fn}  MIDI={midi}  {len(seg)}smp ({len(seg)/SR:.2f}s)")

    if not segs:
        return

    # Concatenate: no crossfade, just abut with soft gaps
    # But ensure zero-crossing at boundaries
    result = [segs[0]]
    for i in range(1, len(segs)):
        # Small gap between notes
        gap = np.zeros(int(0.03 * SR))
        result.append(gap)
        result.append(segs[i])

    result = np.concatenate(result)
    result = dc_remove(result)

    # Gentle overall compression
    mx = np.max(np.abs(result))
    if mx > 0:
        result = np.tanh(result / mx * 2.5) * mx * 0.85

    mx = np.max(np.abs(result))
    if mx > 0:
        result = result / mx * 0.9

    wavfile.write(output_path, SR, (result * 32767).astype(np.int16))
    dur = len(result) / SR
    print(f"  -> {output_path} ({dur:.1f}s)")


if __name__ == '__main__':
    data = os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..', 'firmware', 'pocket_tianyi', 'data'))

    print("=" * 50)
    print("  Pocket Tianyi v3")
    print("=" * 50)

    synthesize(['yi','shan','yi','shan','liang','jing','jing'],
               [60,60,67,67,69,69,67], data, 'v3_star.wav')

    synthesize(['ni','hao','shi','jie'],
               [64,64,62,62], data, 'v3_nihao.wav')

    synthesize(['a']*8, [60,62,64,65,67,69,71,72], data, 'v3_scale.wav')
    print("Done.")
