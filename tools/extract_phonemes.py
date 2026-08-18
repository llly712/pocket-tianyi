"""
Phoneme Extraction Tool for Pocket Tianyi

Extracts clean CVVC phoneme segments from:
  - Vocaloid editor: render each syllable as WAV, then trim
  - UTAU voicebank: read oto.ini + WAV files

Usage:
  python extract_phonemes.py --source utau --voicebank ./夏语遥/ --output ./phonemes/
  python extract_phonemes.py --source vocaloid --wav-dir ./exports/ --output ./phonemes/
"""

import os
import sys
import argparse
import re
import struct
import wave
import numpy as np
from collections import defaultdict


# List of required Chinese CVVC phonemes
CVVC_INITIALS = [
    "b", "p", "m", "f", "d", "t", "n", "l",
    "g", "k", "h", "j", "q", "x",
    "zh", "ch", "sh", "r", "z", "c", "s",
    "w", "y"
]

CVVC_FINALS = [
    "a", "o", "e", "i", "u", "v",  # ü = v
    "ai", "ei", "ao", "ou",
    "an", "en", "ang", "eng", "ong", "er",
    "ia", "ie", "iao", "iu",
    "ian", "in", "iang", "ing", "iong",
    "ua", "uo", "uai", "ui",
    "uan", "un", "uang",
    "ue", "vn"  # üe, ün
]

CVVC_CODAS = ["n", "ng"]


def parse_oto_ini(oto_path):
    """Parse UTAU oto.ini to get segment boundaries per WAV file."""
    segments = {}
    with open(oto_path, 'r', encoding='utf-8-sig', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            match = re.match(r'(.+\.wav)=(.*)', line)
            if not match:
                continue
            wav_name = match.group(1)
            params = match.group(2).split(',')
            if len(params) >= 5:
                try:
                    offset = float(params[0])      # offset
                    consonant = float(params[1])    # consonant area
                    blank = float(params[2])        # blank before vowel
                    preutt = float(params[3])       # preutterance
                    overlap = float(params[4])      # overlap area
                    segments[wav_name] = {
                        'offset': offset,
                        'consonant': consonant,
                        'blank': blank,
                        'preutt': preutt,
                        'overlap': overlap,
                    }
                except (ValueError, IndexError):
                    pass
    return segments


def extract_utau_phonemes(voicebank_dir, output_dir):
    """Extract from UTAU CVVC voicebank."""
    oto_path = os.path.join(voicebank_dir, "oto.ini")
    if not os.path.exists(oto_path):
        print(f"ERROR: oto.ini not found in {voicebank_dir}")
        return

    segments = parse_oto_ini(oto_path)
    print(f"Found {len(segments)} entries in oto.ini")

    os.makedirs(output_dir, exist_ok=True)

    for wav_name, seg in segments.items():
        wav_path = os.path.join(voicebank_dir, wav_name)
        if not os.path.exists(wav_path):
            continue

        try:
            with wave.open(wav_path, 'rb') as wf:
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()

                raw = wf.readframes(n_frames)

            if sampwidth == 2:
                fmt = f'<{n_frames * n_channels}h'
                data = np.array(struct.unpack(fmt, raw), dtype=np.float64)
            else:
                continue

            if n_channels > 1:
                data = data.reshape(-1, n_channels).mean(axis=1)

            # Extract vowel portion using oto.ini boundaries
            offset_ms = seg['offset']
            preutt_ms = seg['preutt']
            overlap_ms = seg['overlap']
            blank_ms = seg['blank']

            # Vowel starts after: offset + consonant + blank
            vowel_start_ms = offset_ms + seg['consonant'] + blank_ms
            vowel_start = int(vowel_start_ms * sample_rate / 1000)

            # Take ~400ms of vowel
            vowel_len = int(400 * sample_rate / 1000)
            vowel_end = min(vowel_start + vowel_len, len(data))

            if vowel_end <= vowel_start:
                continue

            vowel_data = data[vowel_start:vowel_end]

            # Save as 22050Hz mono 16-bit
            base_name = os.path.splitext(wav_name)[0]
            out_path = os.path.join(output_dir, f"{base_name}.raw")

            # Write in our phoneme format (header + pcm)
            source_freq = 26200  # assume C4 reference
            # Detect pitch marks (simplified: peak detection)
            pitch_marks = find_pitch_marks_simple(vowel_data, sample_rate)

            write_phoneme_file(out_path, vowel_data, sample_rate, source_freq, pitch_marks)
            print(f"  {wav_name} -> {base_name}.raw ({len(vowel_data)} samples)")

        except Exception as e:
            print(f"  ERROR {wav_name}: {e}")


def extract_vocaloid_phonemes(wav_dir, output_dir):
    """Extract from Vocaloid-exported WAV files (one note per file)."""
    os.makedirs(output_dir, exist_ok=True)

    for fname in sorted(os.listdir(wav_dir)):
        if not fname.endswith('.wav'):
            continue

        fpath = os.path.join(wav_dir, fname)
        try:
            with wave.open(fpath, 'rb') as wf:
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                raw = wf.readframes(n_frames)

            fmt = f'<{n_frames}h'
            data = np.array(struct.unpack(fmt, raw), dtype=np.float64)

            # Trim silence from ends
            trimmed = trim_silence(data, threshold=0.01)

            source_freq = 26200
            pitch_marks = find_pitch_marks_simple(trimmed, sample_rate)

            base_name = os.path.splitext(fname)[0]
            out_path = os.path.join(output_dir, f"{base_name}.raw")
            write_phoneme_file(out_path, trimmed, sample_rate, source_freq, pitch_marks)
            print(f"  {fname} -> {base_name}.raw ({len(trimmed)} samples)")

        except Exception as e:
            print(f"  ERROR {fname}: {e}")


def find_pitch_marks_simple(wave, sample_rate, min_f0=60, max_f0=800):
    """Simple peak-based pitch mark detection."""
    wave = wave.copy()
    wave -= np.mean(wave)

    max_period = sample_rate // min_f0
    marks = []
    pos = max_period // 2

    while pos + max_period < len(wave):
        window = wave[pos - max_period // 4 : pos + max_period // 4]
        if len(window) < 2:
            break
        peak = np.argmax(np.abs(window))
        mark = pos - max_period // 4 + peak
        marks.append(int(mark))
        pos += max_period // 2

    return marks


def trim_silence(wave, threshold=0.02):
    """Trim leading and trailing silence."""
    abs_wave = np.abs(wave)
    max_val = np.max(abs_wave)
    thresh = max_val * threshold
    nonzero = np.where(abs_wave > thresh)[0]
    if len(nonzero) == 0:
        return wave
    start, end = nonzero[0], nonzero[-1] + 1
    # Add small padding
    start = max(0, start - 200)
    end = min(len(wave), end + 500)
    return wave[start:end]


def write_phoneme_file(path, data, sample_rate, source_freq, marks):
    """
    Write phoneme in Pocket Tianyi binary format.
    Format: magic(4B) + sample_count(4B) + source_freq(4B) + mark_count(4B)
            + marks(N*4B) + pcm_data(M*2B)
    """
    # Down-sample to 22050 if needed
    if sample_rate != 22050:
        from scipy.signal import resample
        new_len = int(len(data) * 22050 / sample_rate)
        data = resample(data, new_len)

    # Convert to int16
    int16_data = (data / np.max(np.abs(data) + 1e-8) * 32767).astype(np.int16)

    with open(path, 'wb') as f:
        f.write(struct.pack('<I', 0x50484E4D))   # magic "PHNM"
        f.write(struct.pack('<I', len(int16_data)))  # sample count
        f.write(struct.pack('<I', source_freq))      # source freq * 100
        f.write(struct.pack('<I', len(marks)))        # mark count
        for m in marks:
            f.write(struct.pack('<I', m))
        f.write(int16_data.tobytes())

    print(f"    Wrote {path}: {len(int16_data)} samples, {len(marks)} marks")


def main():
    parser = argparse.ArgumentParser(description='Pocket Tianyi Phoneme Extractor')
    parser.add_argument('--source', choices=['utau', 'vocaloid'], default='utau')
    parser.add_argument('--voicebank', help='Path to UTAU voicebank directory')
    parser.add_argument('--wav-dir', help='Path to Vocaloid exported WAV directory')
    parser.add_argument('--output', default='./phonemes_out', help='Output directory')
    args = parser.parse_args()

    if args.source == 'utau':
        if not args.voicebank:
            print("ERROR: --voicebank required for UTAU source")
            sys.exit(1)
        extract_utau_phonemes(args.voicebank, args.output)
    elif args.source == 'vocaloid':
        if not args.wav_dir:
            print("ERROR: --wav-dir required for Vocaloid source")
            sys.exit(1)
        extract_vocaloid_phonemes(args.wav_dir, args.output)

    print(f"\nDone! Phonemes saved to {args.output}/")


if __name__ == '__main__':
    main()
