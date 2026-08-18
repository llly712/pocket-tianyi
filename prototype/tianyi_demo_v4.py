"""
Pocket Tianyi Tianyi Demo v4
Phase vocoder approach:
- Keeps spectral envelope (formants) while shifting pitch
- Preserves natural attack (first ~150ms unchanged)
- Shifts only the sustained vowel portion
"""
import struct, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import get_window
from scipy.fft import rfft, irfft

SR = 22050
MAGIC = 0x50484E4D
FFT_N = 1024
HOP = FFT_N // 4  # 256 samples = 11.6ms


def load_phoneme(path):
    with open(path, 'rb') as f:
        hdr = struct.unpack('<IIII', f.read(16))
        _, ns, sf, nm = hdr
        _ = f.read(nm * 4)  # skip marks
        pcm = np.frombuffer(f.read(ns * 2), dtype=np.int16).astype(np.float64)
    return pcm / 32768.0, sf / 100.0


def phase_vocoder_shift(pcm, ratio):
    """
    Phase vocoder: shift pitch by `ratio` while preserving spectral envelope.
    ratio > 1.0 = higher pitch (faster), ratio < 1.0 = lower pitch (slower).
    """
    if not 0.5 <= ratio <= 2.0:
        return pcm

    n = len(pcm)
    window = get_window('hann', FFT_N)
    # Pad to handle boundaries
    padded = np.pad(pcm, (FFT_N, FFT_N), mode='reflect')

    num_frames = (len(padded) - FFT_N) // HOP + 1
    if num_frames <= 0:
        return pcm

    # Analysis: STFT
    frames = np.zeros((num_frames, FFT_N // 2 + 1), dtype=np.complex128)
    for i in range(num_frames):
        start = i * HOP
        frame = padded[start:start + FFT_N] * window
        frames[i] = rfft(frame)

    # Adjustment for phase consistency
    phase = np.angle(frames)
    mag = np.abs(frames)

    # Synthesis: overlap-add at new positions
    new_hop = HOP / ratio
    num_out = int(num_frames * new_hop) + FFT_N
    out = np.zeros(num_out)
    win_sum = np.zeros(num_out)

    for i in range(num_frames):
        out_pos = int(i * new_hop)
        if out_pos + FFT_N > num_out:
            break

        frame = irfft(mag[i] * np.exp(1j * phase[i]))

        # Window for synthesis
        syn_win = get_window('hann', FFT_N)
        out[out_pos:out_pos + FFT_N] += frame * syn_win
        win_sum[out_pos:out_pos + FFT_N] += syn_win

    # Normalize by window overlap
    mask = win_sum > 1e-8
    out[mask] /= win_sum[mask]

    # Trim to original approximate length
    target_len = int(len(pcm) / ratio)
    return out[:target_len]


def build_syllable(final_name, midi_note, phoneme_dir, keep_attack_ms=150):
    """Build syllable: keep natural attack, vocode sustained vowel."""
    fpath = os.path.join(phoneme_dir, f'f_{final_name}.raw')
    if not os.path.exists(fpath):
        fpath = os.path.join(phoneme_dir, 'f_a.raw')
    if not os.path.exists(fpath):
        return np.zeros(SR // 4)

    pcm, src_freq = load_phoneme(fpath)
    target_freq = 440.0 * (2 ** ((midi_note - 69) / 12.0))
    ratio = target_freq / src_freq

    # Split: attack (unchanged) + sustain (pitch-shifted)
    attack_len = int(keep_attack_ms * SR / 1000)
    if attack_len > len(pcm) // 3:
        attack_len = len(pcm) // 3

    attack = pcm[:attack_len].copy()
    sustain = pcm[attack_len:].copy()

    # Remove DC offset
    attack -= np.mean(attack)
    sustain -= np.mean(sustain)

    # Phase vocoder on sustain only
    if abs(ratio - 1.0) > 0.02 and len(sustain) > FFT_N:
        sustain = phase_vocoder_shift(sustain, ratio)

    # Crossfade attack → sustain
    xf_len = min(200, len(attack) // 2, len(sustain) // 2)
    if xf_len > 0 and len(attack) > xf_len and len(sustain) > xf_len:
        fade_out = np.linspace(1, 0, xf_len)
        fade_in = np.linspace(0, 1, xf_len)
        attack[-xf_len:] *= fade_out
        sustain[:xf_len] *= fade_in
        result = np.concatenate([attack, sustain])
    else:
        result = np.concatenate([attack, sustain])

    # Gentle fade in/out (shorter)
    fade = min(80, len(result) // 6)
    if fade > 5:
        result[:fade] *= np.linspace(0.1, 1, fade)
        result[-fade:] *= np.linspace(1, 0.3, fade)

    # Normalize
    mx = np.max(np.abs(result))
    if mx > 0:
        result = result / mx * 0.85

    return result


def get_final(pinyin):
    initials = ['zh','ch','sh','b','p','m','f','d','t','n','l',
                'g','k','h','j','q','x','r','z','c','s','w','y']
    for init in initials:
        if pinyin.startswith(init):
            f = pinyin[len(init):]
            return f if f else pinyin
    return pinyin


def synthesize(text, melody, phoneme_dir, output_path):
    print(f"  {' '.join(text)}")
    segs = []
    for pinyin, midi in zip(text, melody):
        fn = get_final(pinyin)
        seg = build_syllable(fn, midi, phoneme_dir)
        segs.append(seg)
        print(f"    {pinyin}→{fn}  MIDI={midi}  {len(seg)}smp")

    if not segs:
        return

    # Abut syllables with ~5ms gap
    gap = np.zeros(int(0.005 * SR))  # 5ms only
    pieces = [segs[0]]
    for s in segs[1:]:
        pieces.append(gap)
        pieces.append(s)

    result = np.concatenate(pieces)

    # Light limiting
    result = np.tanh(result * 2.0) * 0.9

    wavfile.write(output_path, SR, (result * 32767).astype(np.int16))
    print(f"  -> {output_path} ({len(result)/SR:.1f}s)")


if __name__ == '__main__':
    data = os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..', 'firmware', 'pocket_tianyi', 'data'))

    print("=" * 50)
    print("  Pocket Tianyi v4 - Phase Vocoder")
    print("=" * 50)

    synthesize(['yi','shan','yi','shan','liang','jing','jing'],
               [60,60,67,67,69,69,67], data, 'v4_star.wav')

    synthesize(['ni','hao','shi','jie'],
               [64,64,62,62], data, 'v4_nihao.wav')

    synthesize(['a']*8, [60,62,64,65,67,69,71,72], data, 'v4_scale.wav')
    print("Done.")
