"""
Pocket Tianyi - Phoneme WAV -> .raw Converter
Processes Luo Tianyi Vocaloid exports into Pocket Tianyi phoneme format.

Usage:
  python convert_phonemes.py <input_dir> --output <output_dir>
"""

import os, sys, struct, wave, argparse
import numpy as np
from scipy import signal

SAMPLE_RATE = 22050
REF_FREQ = 262.0   # C4 = 262 Hz
PHONEME_MAGIC = 0x50484E4D  # "PHNM"


def read_wav(path):
    with wave.open(path, 'rb') as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        nf = wf.getnframes()
        raw = wf.readframes(nf)
    if sw == 2:
        fmt = f'<{nf * nch}h'
        data = np.array(struct.unpack(fmt, raw), dtype=np.float64)
    else:
        raise ValueError("Only 16-bit WAV supported")
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    if sr != SAMPLE_RATE:
        from scipy.signal import resample
        new_len = int(len(data) * SAMPLE_RATE / sr)
        data = resample(data, new_len)
    data /= np.max(np.abs(data)) + 1e-8
    return data


def find_pitch_marks(wave, min_f0=50, max_f0=500):
    """Autocorrelation-based pitch period detection → pitch mark positions."""
    n = len(wave)
    wave = wave - np.mean(wave)
    max_period = SAMPLE_RATE // min_f0
    min_period = SAMPLE_RATE // max_f0

    marks = []
    pos = min_period // 2

    while pos + max_period < n:
        frame_size = min(max_period * 2, n - pos)
        frame = wave[pos : pos + frame_size]
        frame -= np.mean(frame)

        corr = np.correlate(frame, frame, mode='full')
        corr = corr[len(corr) // 2:]

        if len(corr) <= min_period:
            break

        search = corr[min_period:min(len(corr), max_period)]
        if len(search) < 2:
            break

        peak = np.argmax(search) + min_period

        # Check if the peak is meaningful (at least 30% of zero-lag)
        if corr[peak] < 0.3 * corr[0]:
            pos += min_period
            continue

        marks.append(pos)
        pos += peak

    return np.array(marks, dtype=np.int32)


def split_cv(wave, pitch_marks):
    """
    Split wave into CV transition (initial) and vowel (final) portions.
    
    Algorithm:
    1. Find the first reliable pitch mark (F0 onset = vowel start)
    2. Everything before = consonant/transition (noise/unvoiced)
    3. From vowel start = pure vowel
    """
    if len(pitch_marks) < 3:
        return None, wave, pitch_marks
    
    # Find where periodic signal becomes stable
    # Stable = pitch periods are consistent (±20%)
    periods = np.diff(pitch_marks)
    median_period = np.median(periods)
    
    vowel_start_idx = 0
    for i in range(len(periods)):
        if periods[i] > 0:
            ratio = periods[i] / median_period
            if 0.7 < ratio < 1.3:
                vowel_start_idx = i
                break
    
    vowel_start = pitch_marks[vowel_start_idx]
    
    # Consonant: from start to vowel_start + some overlap
    cons_end = vowel_start + median_period // 2
    if cons_end > len(wave):
        cons_end = len(wave)
    cons = wave[:int(cons_end)]
    
    # Vowel: from vowel_start to end
    vow = wave[int(vowel_start):]
    # Adjust pitch marks for vowel
    vow_marks = pitch_marks[pitch_marks >= vowel_start] - vowel_start
    
    return cons, vow, vow_marks.astype(np.int32)


def write_phoneme(path, data, marks, source_freq=REF_FREQ):
    """Write Pocket Tianyi .raw phoneme file."""
    int16 = (data * 32767).clip(-32767, 32767).astype(np.int16)
    with open(path, 'wb') as f:
        f.write(struct.pack('<I', PHONEME_MAGIC))
        f.write(struct.pack('<I', len(int16)))
        f.write(struct.pack('<I', int(source_freq * 100)))
        f.write(struct.pack('<I', len(marks)))
        for m in marks:
            f.write(struct.pack('<I', int(m)))
        f.write(int16.tobytes())
    return len(int16)


def process_file(wav_path, output_dir, name_hint=None):
    """Convert a single WAV to .raw (final) and optionally .cons.raw (initial)."""
    basename = os.path.splitext(os.path.basename(wav_path))[0]
    print(f"  Processing {basename}.wav...", end=" ")
    
    try:
        data = read_wav(wav_path)
    except Exception as e:
        print(f"ERROR reading: {e}")
        return
    
    # Trim silence from head and tail
    abs_data = np.abs(data)
    threshold = np.max(abs_data) * 0.02
    nonzero = np.where(abs_data > threshold)[0]
    if len(nonzero) < 100:
        print("SKIP (too short or silent)")
        return
    start, end = max(0, nonzero[0]-200), min(len(data), nonzero[-1]+500)
    trimmed = data[start:end]
    
    # Detect pitch marks
    marks = find_pitch_marks(trimmed)
    if len(marks) < 3:
        print(f"WARN: only {len(marks)} pitch marks")
    
    # Write final (vowel) phoneme
    out_path = os.path.join(output_dir, f"f_{basename}.raw")
    nsamples = write_phoneme(out_path, trimmed, marks)
    print(f"-> f_{basename}.raw ({nsamples} samples, {len(marks)} marks)", end="")
    
    # Split CV and write consonant transition if significant
    cons, vow, vow_marks = split_cv(trimmed, marks)
    cons_len = len(cons)
    vow_len = len(vow)
    
    if cons_len > 500 and vow_len > 500:  # both parts meaningful
        cons_path = os.path.join(output_dir, f"c_{basename}.raw")
        # For consonant, use the full pitch marks (consonant may not have stable pitch)
        write_phoneme(cons_path, cons, marks[:min(8, len(marks))])
        print(f" + c_{basename}.raw({cons_len})", end="")
    
    print()


def main():
    parser = argparse.ArgumentParser(description='Convert WAV phonemes to Pocket Tianyi .raw format')
    parser.add_argument('input_dir', help='Directory containing .wav files')
    parser.add_argument('--output', '-o', default='./data',
                        help='Output directory for .raw files')
    parser.add_argument('--only', '-n', help='Process only this file (without .wav extension)')
    args = parser.parse_args()
    
    os.makedirs(args.output, exist_ok=True)
    
    wavs = sorted([f for f in os.listdir(args.input_dir) if f.endswith('.wav')])
    if not wavs:
        print(f"No .wav files found in {args.input_dir}")
        sys.exit(1)
    
    if args.only:
        wavs = [w for w in wavs if os.path.splitext(w)[0] == args.only]
        if not wavs:
            print(f"File '{args.only}.wav' not found")
            sys.exit(1)
    
    print(f"Converting {len(wavs)} WAV files from {args.input_dir} -> {args.output}/")
    print(f"Source reference: C4 ({REF_FREQ} Hz), Output: {SAMPLE_RATE} Hz mono 16-bit")
    print()
    
    for wav in wavs:
        process_file(os.path.join(args.input_dir, wav), args.output)
    
    print(f"\nDone! {len(wavs)} phonemes in {args.output}/")
    print("Copy all .raw files to TF card root, OR use Arduino LittleFS Upload tool")


if __name__ == '__main__':
    main()
