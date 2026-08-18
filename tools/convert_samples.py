"""
Convert Vocaloid-rendered WAV files → raw PCM for Pocket Tianyi.
Input: WAV files named like "a_60.wav" (final_midi.wav)
Output: /samples/a_60.raw (int16 mono 22050Hz, no header)
"""
import os, sys, struct, wave, argparse
import numpy as np

SR_TARGET = 22050


def convert_file(wav_path, output_dir):
    base = os.path.splitext(os.path.basename(wav_path))[0]
    # Expecting: final_midi  e.g. "a_60"
    parts = base.rsplit('_', 1)
    if len(parts) != 2:
        print(f"  SKIP {base} (not final_midi format)")
        return

    final_name, midi_str = parts
    try:
        midi = int(midi_str)
    except:
        print(f"  SKIP {base} (bad midi)")
        return

    # Read WAV
    try:
        with wave.open(wav_path, 'rb') as wf:
            sr = wf.getframerate()
            nch = wf.getnchannels()
            nf = wf.getnframes()
            raw = wf.readframes(nf)
    except Exception as e:
        print(f"  ERR {base}: {e}")
        return

    # Parse
    fmt = f'<{nf * nch}h'
    data = np.array(struct.unpack(fmt, raw), dtype=np.float64)
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)

    # Resample if needed
    if sr != SR_TARGET:
        from scipy.signal import resample
        new_len = int(len(data) * SR_TARGET / sr)
        data = resample(data, new_len)

    # Normalize
    mx = np.max(np.abs(data))
    if mx > 1e-8:
        data = data / mx * 0.95

    # Trim silence
    abs_data = np.abs(data)
    thresh = mx * 0.02
    nonzero = np.where(abs_data > thresh)[0]
    if len(nonzero) > 100:
        start = max(0, nonzero[0] - 100)
        end = min(len(data), nonzero[-1] + 500)
        data = data[start:end]

    # Make output dir
    samples_dir = os.path.join(output_dir, 'samples')
    os.makedirs(samples_dir, exist_ok=True)

    # Write raw PCM
    int16 = (data * 32767).clip(-32767, 32767).astype(np.int16)
    out_path = os.path.join(samples_dir, f'{final_name}_{midi}.raw')

    with open(out_path, 'wb') as f:
        f.write(int16.tobytes())

    print(f"  {base}.wav -> {final_name}_{midi}.raw ({len(int16)} samples)")


def main():
    parser = argparse.ArgumentParser(description='Convert Vocaloid WAVs to Pocket Tianyi raw samples')
    parser.add_argument('input_dir', help='Directory with final_midi.wav files')
    parser.add_argument('--output', '-o', default='./data', help='Output root directory')
    args = parser.parse_args()

    wavs = sorted([f for f in os.listdir(args.input_dir) if f.endswith('.wav')])
    if not wavs:
        print(f"No .wav files in {args.input_dir}")
        sys.exit(1)

    print(f"Converting {len(wavs)} files → {args.output}/samples/")
    for wav in wavs:
        convert_file(os.path.join(args.input_dir, wav), args.output)

    print(f"\nDone. Copy {args.output}/samples/ to TF card root.")


if __name__ == '__main__':
    main()
