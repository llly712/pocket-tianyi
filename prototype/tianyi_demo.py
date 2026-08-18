"""
Pocket Tianyi - 洛天依歌声合成验证
直接读你录好的 .raw 音素，合成为真实 WAV。
"""
import struct, os, sys
import numpy as np
from scipy.io import wavfile

SAMPLE_RATE = 22050
PHONEME_MAGIC = 0x50484E4D


def load_phoneme(path):
    """Read .raw phoneme file. Returns (pcm_data, pitch_marks, source_freq)."""
    with open(path, 'rb') as f:
        hdr = struct.unpack('<IIII', f.read(16))
        magic, n_samples, src_freq, n_marks = hdr
        if magic != PHONEME_MAGIC:
            raise ValueError(f"Bad magic in {path}")
        marks = struct.unpack(f'<{n_marks}I', f.read(n_marks * 4))
        pcm = np.frombuffer(f.read(n_samples * 2), dtype=np.int16).astype(np.float64)
        marks = np.array(marks, dtype=np.int32)
    return pcm / 32768.0, marks, src_freq / 100.0


def find_pitch_marks(pcm, min_f0=60, max_f0=500):
    """Autocorrelation pitch mark detection (fallback if loaded marks invalid)."""
    n = len(pcm)
    pcm = pcm - np.mean(pcm)
    max_p = SAMPLE_RATE // min_f0
    min_p = SAMPLE_RATE // max_f0
    marks = []
    pos = min_p // 2
    while pos + max_p < n:
        frame = pcm[pos:pos + min(max_p * 2, n - pos)]
        frame -= np.mean(frame)
        corr = np.correlate(frame, frame, mode='full')
        corr = corr[len(corr) // 2:]
        seg = corr[min_p:min(len(corr), max_p)]
        if len(seg) < 2:
            break
        peak = np.argmax(seg) + min_p
        if corr[peak] < 0.3 * corr[0]:
            pos += min_p
            continue
        marks.append(pos)
        pos += peak
    return np.array(marks, dtype=np.int32)


def hanning(n):
    return 0.5 * (1.0 - np.cos(2 * np.pi * np.arange(n) / (n - 1))) if n > 1 else np.ones(1)


def psola_shift(pcm, marks, src_freq, target_freq, velocity=1.0):
    """PSOLA pitch shift. Returns new PCM array."""
    if len(marks) < 3:
        return pcm * velocity

    periods = np.diff(marks)
    ratio = target_freq / src_freq
    output = np.zeros(int(len(pcm) * 1.5) + 8192)
    out_pos = 0
    n = len(pcm)

    for i in range(len(marks)):
        center = marks[i]
        half = min(int(periods[i - 1] * 0.6) if i > 0 else 64, 128)
        half = max(8, half)

        start, end = center - half, center + half
        if start < 0 or end >= n:
            continue

        seg = pcm[start:end].copy()
        window = hanning(end - start)
        seg *= window * velocity

        out_s = int(out_pos - half)
        out_e = out_s + len(seg)

        if out_s < 0:
            seg = seg[-out_s:]
            out_s = 0
            out_e = len(seg)

        while out_e >= len(output):
            output = np.pad(output, (0, 8192))

        output[out_s:out_e] += seg

        if i < len(marks) - 1:
            out_pos += periods[i] / ratio
        else:
            out_pos += periods[i - 1] / ratio if i > 0 else 840

    output = output[:int(out_pos)]
    mx = np.max(np.abs(output))
    return output / (mx + 1e-8) if mx > 0 else output


def synthesize(text, melody_notes, phoneme_dir='data', output_path='tianyi_demo.wav'):
    """
    Synthesize singing from lyrics + melody.

    text: list of pinyin, e.g. ['zhu','ni','sheng','ri','kuai','le']
    melody_notes: list of MIDI note numbers, e.g. [60,62,64,65,67,69]
    """
    # Pinyin → final mapping (simplified: extract final from pinyin)
    def get_final(pinyin):
        """Extract the final (vowel part) from a pinyin string."""
        if not pinyin:
            return 'a'
        # Strip initial consonant to get final
        initials = ['zh', 'ch', 'sh', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l',
                    'g', 'k', 'h', 'j', 'q', 'x', 'r', 'z', 'c', 's', 'w', 'y']
        for init in initials:
            if pinyin.startswith(init):
                final = pinyin[len(init):]
                if final:
                    return final
        return pinyin  # zero-initial: whole thing is final

    print(f"  Lyrics: {' '.join(text)}")
    print(f"  Melody: {melody_notes}")

    # Load all phonemes into a cache
    finals = set()
    for t in text:
        finals.add(get_final(t))

    cache = {}  # {final: (pcm, marks, src_freq)}
    for fn in finals:
        # Try f_<final>.raw, fallback to f_a.raw
        path = os.path.join(phoneme_dir, f'f_{fn}.raw')
        if not os.path.exists(path):
            print(f"  WARN: No phoneme for '{fn}', falling back to 'a'")
            path = os.path.join(phoneme_dir, 'f_a.raw')
        if os.path.exists(path):
            pcm, marks, sf = load_phoneme(path)
            if len(marks) < 3:
                marks = find_pitch_marks(pcm)
            cache[fn] = (pcm, marks, sf)
        else:
            print(f"  WARN: No phoneme file at all for '{fn}'")

    if not cache:
        print("  ERROR: No phonemes loaded!")
        return

    segments = []
    for i, (pinyin, midi) in enumerate(zip(text, melody_notes)):
        fn = get_final(pinyin)
        if fn not in cache:
            fn = 'a'
        if fn not in cache:
            continue

        pcm, marks, src_freq = cache[fn]
        target_freq = 440.0 * (2 ** ((midi - 69) / 12.0))
        shifted = psola_shift(pcm, marks, src_freq, target_freq)

        # Add fade in/out
        fade_len = min(200, len(shifted) // 8)
        if fade_len > 0:
            shifted[:fade_len] *= np.linspace(0.3, 1, fade_len)
            shifted[-fade_len:] *= np.linspace(1, 0.3, fade_len)

        segments.append(shifted)
        print(f"    {pinyin}({fn}) MIDI={midi} {target_freq:.0f}Hz → {len(shifted)} samples")

    # Concatenate with crossfade
    if not segments:
        print("  No segments to concatenate!")
        return

    total = sum(len(s) for s in segments) - 300 * (len(segments) - 1)
    result = np.zeros(int(total) + 600)
    pos = 0

    for i, seg in enumerate(segments):
        slen = len(seg)
        if i > 0:
            overlap = min(300, slen, len(result) - pos)
            if overlap > 10:
                fi = np.linspace(0, 1, overlap)
                fo = np.linspace(1, 0, overlap)
                end = min(pos + overlap, len(result))
                result[pos:end] *= fo[:end - pos]
                result[pos:end] += seg[:end - pos] * fi[:end - pos]
            pos += slen - overlap
        else:
            end = min(pos + slen, len(result))
            result[pos:end] = seg[:end - pos]
            pos = end

    result = result[:pos]
    mx = np.max(np.abs(result))
    if mx > 0:
        result /= mx

    wavfile.write(output_path, SAMPLE_RATE, (result * 32767 * 0.9).astype(np.int16))
    print(f"\n  -> {output_path} ({len(result) / SAMPLE_RATE:.1f}s)")


def tianyi_demo():
    """快速验证：一段简单的旋律"""
    import os
    # Data dir relative to this script: ../firmware/pocket_tianyi/data/
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            '..', 'firmware', 'pocket_tianyi', 'data')
    data_dir = os.path.normpath(data_dir)
    print("=" * 50)
    print("  Pocket Tianyi - 洛天依 歌声合成验证")
    print(f"  Phoneme dir: {data_dir}")
    print("=" * 50)

    # Example 1: Simple scale with vowel 'a'
    print("\n[Test 1] 音阶上行 (a-母音)")
    synthesize(['a'] * 8, [60, 62, 64, 65, 67, 69, 71, 72],
               phoneme_dir=data_dir, output_path='tianyi_scale.wav')

    # Example 2: Xiao Xing Xing with lyrics
    print("\n[Test 2] 小星星 (带歌词)")
    lyrics = ['yi','shan','yi','shan', 'liang','jing','jing']
    notes  = [60, 60, 67, 67, 69, 69, 67]
    synthesize(lyrics, notes, phoneme_dir=data_dir, output_path='tianyi_xiaoxingxing.wav')

    # Example 3: Pitch bend test
    print("\n[Test 3] PIT弯音模拟 (A4 上滑→下滑)")
    pcm, marks, sf = load_phoneme(os.path.join(data_dir, 'f_a.raw'))
    if len(marks) < 3:
        marks = find_pitch_marks(pcm)
    base_freq = 440
    bend = np.concatenate([
        np.linspace(0, 80, 200),
        np.linspace(80, -40, 300),
        np.linspace(-40, 0, 200),
    ])
    segs = []
    chunk = 4000
    for i, b in enumerate(bend):
        if i * 50 + chunk >= len(pcm):
            break
        chunk_data = pcm[i * 50 : i * 50 + chunk]
        chunk_marks = find_pitch_marks(chunk_data)
        freq = base_freq * (2 ** (b / 1200))
        segs.append(psola_shift(chunk_data, chunk_marks, sf, freq, 0.8))
    result = np.concatenate(segs)
    result /= np.max(np.abs(result)) + 1e-8
    wavfile.write('tianyi_pitchbend.wav', SAMPLE_RATE, (result * 32767).astype(np.int16))
    print("  -> tianyi_pitchbend.wav")

    print("\n  Done! 打开 tianyi_*.wav 听效果")


if __name__ == '__main__':
    tianyi_demo()
