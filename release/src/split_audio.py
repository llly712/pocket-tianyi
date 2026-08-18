"""分析 b-f.wav 文件结构，检测音节边界并裁切保存。"""

import sys
sys.path.insert(0, ".")
import wave
import numpy as np
import os
from phonemes import VALID_SYLLABLES, ZERO_INITIAL_SYLLABLES, INITIALS

SRC = r"D:\Users\li\Desktop\wsola\单音节.wav"
OUT_DIR = r"D:\Users\li\Desktop\wsola\voicebank_audio"

def read_wav(path):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        nf = wf.getnframes()
        raw = wf.readframes(nf)
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    if nch > 1:
        data = data.reshape(-1, nch)
    return data, sr

def find_syllable_boundaries(audio, sr, min_syllable_s=0.3, max_syllable_s=1.5,
                              min_silence_s=0.2, frame_ms=10):
    """基于能量检测音节起止边界。"""
    if audio.ndim > 1:
        sig = np.abs(audio.mean(axis=1))
    else:
        sig = np.abs(audio)

    frame_len = int(frame_ms / 1000 * sr)
    hop = frame_len // 2

    energy = np.array([np.mean(sig[i:i+frame_len]) for i in range(0, len(sig)-frame_len, hop)])
    threshold = np.percentile(energy, 70) * 0.3

    is_active = energy > threshold

    boundaries = []
    in_syllable = False
    start = 0

    for i in range(len(is_active)):
        sample_pos = i * hop
        if is_active[i] and not in_syllable:
            start = sample_pos
            in_syllable = True
        elif not is_active[i] and in_syllable:
            dur = (sample_pos - start) / sr
            boundaries.append((start, sample_pos + frame_len, dur))
            in_syllable = False

    if in_syllable:
        dur = (len(sig) - start) / sr
        boundaries.append((start, len(sig), dur))

    merged = []
    for s, e, d in boundaries:
        if merged and (s - merged[-1][1]) / sr < 0.15:
            merged[-1] = (merged[-1][0], e, (e - merged[-1][0]) / sr)
        elif d >= min_syllable_s * 0.5:
            merged.append((s, e, d))

    valid = [(s, e, d) for s, e, d in merged if d >= 0.15]
    return valid

def main():
    print(f"Loading: {SRC}")
    audio, sr = read_wav(SRC)
    mono = audio.mean(axis=1) if audio.ndim > 1 else audio
    print(f"Shape: {audio.shape}, SR: {sr}, Duration: {len(mono)/sr:.2f}s")

    boundaries = find_syllable_boundaries(audio, sr)
    print(f"Detected {len(boundaries)} syllable boundaries")
    print()

    for i, (s, e, d) in enumerate(boundaries[:5]):
        print(f"  Syllable {i+1}: {s/sr:.2f}s - {e/sr:.2f}s (dur={d:.2f}s)")

    if len(boundaries) > 5:
        print(f"  ... ({len(boundaries)} total)")
        for i, (s, e, d) in enumerate(boundaries[-3:]):
            print(f"  Syllable {len(boundaries)-3+i+1}: {s/sr:.2f}s - {e/sr:.2f}s (dur={d:.2f}s)")

    syllable_list = ZERO_INITIAL_SYLLABLES
    print(f"\nExpected zero-initial syllables: {len(syllable_list)}")

    if abs(len(boundaries) - len(syllable_list)) > 5:
        print(f"\nWARNING: Boundary count ({len(boundaries)}) vs expected ({len(syllable_list)}) mismatch!")
        print("Please check:")
        print("  - Is there intro silence before the first syllable?")
        print("  - Are there gaps between groups (b, p, m, f)?")
        print("  - Is the recording structure: 0.5s speech + 0.5s gap per syllable?\n")

        # Let's also show detailed info
        for i, (s, e, d) in enumerate(boundaries):
            gap = (boundaries[i+1][0] - e) / sr if i < len(boundaries) - 1 else 0
            print(f"  #{i+1:03d}: {s/sr:.2f}s-{e/sr:.2f}s dur={d:.2f}s gap_to_next={gap:.2f}s")

    # Proceed with extraction anyway
    os.makedirs(OUT_DIR, exist_ok=True)

    print(f"\nWriting {min(len(boundaries), len(syllable_list))} files to {OUT_DIR}/")
    count = 0
    for i in range(min(len(boundaries), len(syllable_list))):
        s, e, d = boundaries[i]
        pinyin = syllable_list[i]

        seg = audio[s:e]
        if audio.ndim > 1:
            seg = seg.mean(axis=1)

        peak = np.max(np.abs(seg))
        if peak > 0:
            seg = seg / peak * 0.95
        seg_i16 = (seg * 32767).clip(-32768, 32767).astype(np.int16)

        out_path = os.path.join(OUT_DIR, f"{pinyin}.wav")
        with wave.open(out_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(seg_i16.tobytes())
        count += 1

    print(f"Done! Extracted {count} syllable files.")
    print()
    print("Next: adjust sample rate from 48000 to 44100 if needed.")
    print("Run: python demo.py")

if __name__ == "__main__":
    main()
