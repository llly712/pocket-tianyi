"""
Pocket Tianyi — Vocaloid Sample Demo
Renders a song by concatenating pre-rendered syllable WAVs from Vocaloid.

What you do in Vocaloid:
  1. Type these lyrics at these pitches, export as WAV:

     yi  @ C4 → save as samples/yi_60.wav
     yi  @ G4 → save as samples/yi_67.wav
     shan@ C4 → save as samples/shan_60.wav
     shan@ G4 → save as samples/shan_67.wav
     liang@A4 → save as samples/liang_69.wav
     jing@ A4 → save as samples/jing_69.wav
     jing@ G4 → save as samples/jing_67.wav

  2. Put all .wav in prototype/samples/
  3. Run this script
"""
import os, struct, wave
import numpy as np
from scipy.io import wavfile

SR = 22050
SAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'samples')


def load_wav(path):
    """Load WAV, convert to mono 22050Hz, return float64 array."""
    with wave.open(path, 'rb') as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        nf = wf.getnframes()
        raw = wf.readframes(nf)

    fmt = f'<{nf * nch}h'
    data = np.array(struct.unpack(fmt, raw), dtype=np.float64)
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    if sr != SR:
        from scipy.signal import resample
        data = resample(data, int(len(data) * SR / sr))
    return data / 32768.0


def sing_song(syllables, output_path):
    """
    syllables: list of (pinyin, midi_note)
    output_path: where to save WAV
    """
    print(f"Song: {' '.join(s for s,_ in syllables)}")
    print(f"Melody: {[m for _,m in syllables]}")

    segs = []
    for pinyin, midi in syllables:
        fname = f"{pinyin}_{midi}.wav"
        path = os.path.join(SAMPLES_DIR, fname)

        if not os.path.exists(path):
            print(f"  MISSING: {fname} — render in Vocaloid first!")
            print(f"    Vocaloid: type '{pinyin}' at MIDI {midi} → export WAV")
            continue

        data = load_wav(path)

        # Gentle fade in/out
        fade = min(100, len(data) // 4)
        if fade > 5:
            data[:fade] *= np.linspace(0.1, 1, fade)
            data[-fade:] *= np.linspace(1, 0.3, fade)

        segs.append(data)
        print(f"  {pinyin}_{midi}: {len(data)} samples ({len(data)/SR:.2f}s)")

    if not segs:
        print("\n  No samples found. Render them in Vocaloid first!")
        return

    # Abut with 8ms gaps
    gap = np.zeros(int(0.008 * SR))
    pieces = [segs[0]]
    for s in segs[1:]:
        pieces.append(gap)
        pieces.append(s)

    result = np.concatenate(pieces)
    wavfile.write(output_path, SR, (result * 32767).astype(np.int16))
    print(f"\n  → {output_path} ({len(result)/SR:.1f}s)")
    print("  这是 Vocaloid 原生音质 — 字清、声亮、洛天依本人")


if __name__ == '__main__':
    os.makedirs(SAMPLES_DIR, exist_ok=True)

    print("=" * 55)
    print("  Pocket Tianyi — Vocaloid 预渲染Demo")
    print("=" * 55)
    print(f"  Samples dir: {SAMPLES_DIR}")
    print(f"  Render these in Vocaloid first, then run:")
    print()
    print("    yi   @ C4=60  → samples/yi_60.wav")
    print("    yi   @ G4=67  → samples/yi_67.wav")
    print("    shan @ C4=60  → samples/shan_60.wav")
    print("    shan @ G4=67  → samples/shan_67.wav")
    print("    liang@ A4=69  → samples/liang_69.wav")
    print("    jing @ A4=69  → samples/jing_69.wav")
    print("    jing @ G4=67  → samples/jing_67.wav")
    print("=" * 55)

    # 小星星
    print("\n[1] 小星星")
    xiao_xing = [
        ('yi', 60), ('shan', 60), ('yi', 67), ('shan', 67),
        ('liang', 69), ('jing', 69), ('jing', 67),
    ]
    sing_song(xiao_xing, 'vocaloid_star.wav')

    # 你好世界
    print("\n[2] 你好世界")
    ni_hao = [
        ('ni', 64), ('hao', 64), ('shi', 62), ('jie', 62),
    ]
    sing_song(ni_hao, 'vocaloid_nihao.wav')

    print("\nDone! Open vocaloid_*.wav")
