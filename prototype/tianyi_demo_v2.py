"""
Pocket Tianyi - 洛天依歌声合成 v2
修复: 声母段原速 + 韵母段PSOLA变调 + 高通去闷
"""
import struct, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

SAMPLE_RATE = 22050
PHONEME_MAGIC = 0x50484E4D


def load_phoneme(path):
    with open(path, 'rb') as f:
        hdr = struct.unpack('<IIII', f.read(16))
        magic, n_samples, src_freq, n_marks = hdr
        if magic != PHONEME_MAGIC:
            raise ValueError(f"Bad magic {path}")
        marks = struct.unpack(f'<{n_marks}I', f.read(n_marks * 4))
        pcm = np.frombuffer(f.read(n_samples * 2), dtype=np.int16).astype(np.float64)
        marks = np.array(marks, dtype=np.int32)
    return pcm / 32768.0, marks, src_freq / 100.0


def highpass_filter(pcm, cutoff=80):
    """Remove sub-bass to brighten the sound."""
    nyquist = SAMPLE_RATE / 2
    b, a = butter(2, cutoff / nyquist, btype='high')
    return filtfilt(b, a, pcm)


def preemphasis(pcm, alpha=0.95):
    """Boost high frequencies for voice clarity."""
    out = np.zeros_like(pcm)
    out[0] = pcm[0]
    for i in range(1, len(pcm)):
        out[i] = pcm[i] - alpha * pcm[i-1]
    return out


def hanning(n):
    return 0.5 * (1.0 - np.cos(2 * np.pi * np.arange(n) / (n - 1))) if n > 1 else np.ones(1)


def psola_shift(pcm, marks, src_freq, target_freq, velocity=0.9):
    """
    PSOLA pitch shift with tighter windows for cleaner sound.
    Limits pitch ratio to 0.65-1.5 to avoid extreme artifacts.
    """
    if len(marks) < 3:
        return pcm * velocity

    ratio = target_freq / src_freq
    if ratio > 1.5: ratio = 1.5
    if ratio < 0.65: ratio = 0.65

    periods = np.diff(marks)
    med_period = np.median(periods)
    half_win = int(med_period * 0.4)
    half_win = max(6, min(half_win, 80))  # tight window

    n = len(pcm)
    output = np.zeros(int(n * 1.5) + 8192)
    out_phase = 0.0

    for i in range(len(marks)):
        center = marks[i]
        start, end = center - half_win, center + half_win
        if start < 0 or end >= n:
            continue

        seg = pcm[start:end].copy()
        w = hanning(end - start)
        seg *= w * velocity

        out_s = int(out_phase - half_win)
        out_e = out_s + len(seg)

        if out_s < 0:
            seg = seg[-out_s:]
            out_s = 0
            out_e = len(seg)
        while out_e >= len(output):
            output = np.pad(output, (0, 8192))

        output[out_s:out_e] += seg

        if i < len(marks) - 1:
            out_phase += periods[i] / ratio

    output = output[:int(out_phase) * 2]
    mx = np.max(np.abs(output))
    return output / mx if mx > 1e-8 else output


def synthesize(text, melody_notes, phoneme_dir, output_path='output.wav'):
    """
    Synthesize with consonant+vowel separation.
    Consonant portion: play at original speed (no pitch shift).
    Vowel portion: PSOLA-shift to target pitch.
    """
    def get_final(pinyin):
        initials = ['zh','ch','sh','b','p','m','f','d','t','n','l',
                    'g','k','h','j','q','x','r','z','c','s','w','y']
        for init in initials:
            if pinyin.startswith(init):
                f = pinyin[len(init):]
                return f if f else pinyin
        return pinyin

    def load_syllable(final_name):
        """Load full phoneme + split into consonant (unvoiced) and vowel (voiced)."""
        fpath = os.path.join(phoneme_dir, f'f_{final_name}.raw')
        if not os.path.exists(fpath):
            fpath = os.path.join(phoneme_dir, 'f_a.raw')
        if not os.path.exists(fpath):
            return None

        pcm, marks_p, sf = load_phoneme(fpath)
        marks = marks_p.copy()
        if len(marks) < 3:
            return pcm, marks, sf, pcm[:0]  # no consonant

        # Find vowel onset = where pitch periods stabilize
        periods = np.diff(marks)
        med = np.median(periods)
        onset_idx = 0
        for i in range(len(periods)):
            r = periods[i] / med if med > 0 else 999
            if 0.65 < r < 1.5:
                onset_idx = i
                break
        onset_sample = int(marks[onset_idx] * 0.7)

        cons = pcm[:onset_sample]
        vow = pcm[onset_sample:]
        vow_marks = marks[marks >= onset_sample] - onset_sample

        if len(vow_marks) < 3:
            vow_marks = marks_p

        return cons, vow, vow_marks, sf

    print(f"  Lyrics: {' '.join(text)}")
    print(f"  Melody: {melody_notes}")

    all_segments = []
    for i, (pinyin, midi) in enumerate(zip(text, melody_notes)):
        fn = get_final(pinyin)
        result = load_syllable(fn)
        if result is None:
            continue
        cons, vow, vow_marks, src_freq = result

        target_freq = 440.0 * (2 ** ((midi - 69) / 12.0))

        # Process consonant: keep original, just apply velocity
        cons_clean = preemphasis(cons) * 0.7 if len(cons) > 10 else cons[:0]

        # Process vowel: PSOLA shift + highpass + preemphasis
        vow_shifted = psola_shift(vow, vow_marks, src_freq, target_freq)
        vow_clean = preemphasis(vow_shifted)

        # Remove sub-100Hz rumble
        if len(vow_clean) > 50:
            vow_clean = highpass_filter(vow_clean, cutoff=100)

        # Combine consonant + vowel with small crossfade
        if len(cons_clean) > 10 and len(vow_clean) > 50:
            xfade = min(80, len(cons_clean) // 4, len(vow_clean) // 4)
            fi = np.linspace(0, 1, xfade)
            fo = np.linspace(1, 0, xfade)
            cons_clean[-xfade:] *= fo
            vow_clean[:xfade] *= fi
            syllable = np.concatenate([cons_clean, vow_clean])
        elif len(cons_clean) > 10:
            syllable = cons_clean
        else:
            syllable = vow_clean

        # Quick fade in/out
        fl = min(150, len(syllable) // 4)
        if fl > 0:
            syllable[:fl] *= np.linspace(0.3, 1, fl)
            syllable[-fl:] *= np.linspace(1, 0.3, fl)

        all_segments.append(syllable)
        print(f"    {pinyin}→{fn}  C:{len(cons_clean)} V:{len(vow_clean)}→{len(syllable)}")

    if not all_segments:
        print("  ERR: No segments")
        return

    # Concatenate
    total = sum(len(s) for s in all_segments) - 200 * (len(all_segments) - 1)
    result = np.zeros(int(total) + 500)
    pos = 0
    for i, seg in enumerate(all_segments):
        slen = len(seg)
        if i > 0:
            ov = min(200, slen, len(result) - pos)
            fi = np.linspace(0, 1, ov)
            fo = np.linspace(1, 0, ov)
            result[pos:pos+ov] *= fo
            result[pos:pos+ov] += seg[:ov] * fi
            pos += slen - ov
        else:
            result[pos:pos+min(slen, len(result)-pos)] = seg[:min(slen, len(result)-pos)]
            pos += slen
    result = result[:pos]

    # Final normalization
    mx = np.max(np.abs(result))
    if mx > 0:
        result = result / mx * 0.9

    wavfile.write(output_path, SAMPLE_RATE, (result * 32767).astype(np.int16))
    print(f"  -> {output_path} ({len(result)/SAMPLE_RATE:.1f}s)\n")


if __name__ == '__main__':
    data = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     '..', 'firmware', 'pocket_tianyi', 'data'))

    print("=" * 50)
    print("  Pocket Tianyi v2 - 洛天依合成")
    print("=" * 50)

    print("\n[1] 小星星")
    synthesize(['yi','shan','yi','shan','liang','jing','jing'],
               [60,60,67,67,69,69,67], data, 'v2_star.wav')

    print("[2] 你好世界 ~")
    synthesize(['ni','hao','shi','jie'],
               [64,64,62,62], data, 'v2_nihao.wav')

    print("[3] 音阶")
    synthesize(['a']*8, [60,62,64,65,67,69,71,72], data, 'v2_scale.wav')

    print("Done. Listen to v2_*.wav")
