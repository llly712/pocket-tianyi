"""
Convert voicebank WAVs to raw PCM for Flash storage.
Strips 44-byte WAV header, keeps int16 mono PCM.

Output goes to: firmware/pocket_tianyi/data/
(Then upload via Arduino LittleFS Data Upload tool)
"""
import os, struct, wave, sys, argparse
import numpy as np

SR_TARGET = 48000


def convert_file(wav_path, output_dir):
    base = os.path.splitext(os.path.basename(wav_path))[0]

    with wave.open(wav_path, 'rb') as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        nf = wf.getnframes()
        raw = wf.readframes(nf)

    fmt = f'<{nf * nch}h'
    data = np.array(struct.unpack(fmt, raw), dtype=np.float64)
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)

    # Resample if needed
    if sr != SR_TARGET:
        from scipy.signal import resample
        new_len = int(len(data) * SR_TARGET / sr)
        data = resample(data, new_len)

    # Trim silence
    abs_data = np.abs(data)
    mx = np.max(abs_data)
    if mx > 1e-8:
        thresh = mx * 0.02
        nonzero = np.where(abs_data > thresh)[0]
        if len(nonzero) > 100:
            start = max(0, nonzero[0] - 200)
            end = min(len(data), nonzero[-1] + 500)
            data = data[start:end]

    # Normalize
    mx = np.max(np.abs(data))
    if mx > 1e-8:
        data = data / mx * 0.95

    # Write raw int16 PCM
    int16 = (data * 32767).clip(-32767, 32767).astype(np.int16)
    out_path = os.path.join(output_dir, f'{base}.wav')  # keep .wav ext, store as raw
    with open(out_path, 'wb') as f:
        f.write(int16.tobytes())

    kb = len(int16) * 2 / 1024
    print(f"  {base}.wav → {len(int16)} samples ({kb:.1f} KB)")


def main():
    parser = argparse.ArgumentParser(description='Convert voicebank WAVs to raw PCM')
    parser.add_argument('voicebank_dir', help='Directory with .wav voicebank files')
    parser.add_argument('--output', '-o', default='../data', help='Output directory for LittleFS upload')
    args = parser.parse_args()

    wavs = sorted([f for f in os.listdir(args.voicebank_dir) if f.endswith('.wav')])
    if not wavs:
        print(f"No .wav files in {args.voicebank_dir}")
        return

    os.makedirs(args.output, exist_ok=True)
    print(f"Converting {len(wavs)} files @ {SR_TARGET}Hz → {args.output}/")
    for wav in wavs:
        convert_file(os.path.join(args.voicebank_dir, wav), args.output)

    total_kb = sum(os.path.getsize(os.path.join(args.output, f))
                   for f in os.listdir(args.output)) / 1024
    print(f"\nTotal: {total_kb:.0f} KB ({total_kb/1024:.1f} MB)")
    print(f"Use Arduino IDE → Tools → ESP32 Sketch Data Upload")
    print(f"Or: python tools/make_flash_image.py for SPI flash image")


if __name__ == '__main__':
    main()
