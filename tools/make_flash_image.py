"""
Flash Image Generator for Pocket Tianyi

Converts extracted .raw phoneme files into a single binary image
suitable for flashing to ESP32-S3 SPI Flash (W25Q128).

Usage:
  python make_flash_image.py --phoneme-dir ./phonemes_out/ --output flash_image.bin
"""

import os
import sys
import struct
import argparse


FLASH_SIZE = 16 * 1024 * 1024  # 16MB
PHONEME_START = 0x000000
MAX_PHONEMES = 256


def pack_phoneme_index(phoneme_files, output_path):
    """Pack phoneme files into a flat binary image."""
    image = bytearray(FLASH_SIZE)

    # Index table at beginning (256 entries × 8 bytes = 2048 bytes)
    # Each entry: [4B offset] [4B phoneme_id]
    INDEX_OFFSET = 0
    DATA_OFFSET = 256 * 8  # Start data after index

    write_pos = DATA_OFFSET
    entry_count = 0

    for fname in sorted(phoneme_files):
        fpath = os.path.join(phoneme_files, fname) if isinstance(phoneme_files, str) else fname
        if not fname.endswith('.raw'):
            continue

        with open(fpath, 'rb') as f:
            data = f.read()

        if write_pos + len(data) >= FLASH_SIZE:
            print(f"WARNING: Flash overflow at {fname}, stopping")
            break
        if entry_count >= MAX_PHONEMES:
            print(f"WARNING: Max {MAX_PHONEMES} phonemes reached")
            break

        # Write phoneme data
        image[write_pos : write_pos + len(data)] = data

        # Write index entry
        idx_pos = INDEX_OFFSET + entry_count * 8
        struct.pack_into('<II', image, idx_pos, write_pos, entry_count)

        base = os.path.splitext(fname)[0]
        print(f"  [{entry_count:3d}] offset=0x{write_pos:06X}  size={len(data):6d}  {base}")
        write_pos += len(data)
        entry_count += 1

    with open(output_path, 'wb') as f:
        f.write(image)

    used_kb = write_pos / 1024
    print(f"\nFlash image: {output_path}")
    print(f"  Entries: {entry_count}")
    print(f"  Used: {used_kb:.1f} KB / {FLASH_SIZE / 1024:.0f} KB ({used_kb * 100 / (FLASH_SIZE / 1024):.1f}%)")


def main():
    parser = argparse.ArgumentParser(description='Pocket Tianyi Flash Image Generator')
    parser.add_argument('--phoneme-dir', required=True, help='Directory containing .raw phoneme files')
    parser.add_argument('--output', default='flash_image.bin', help='Output binary file')
    args = parser.parse_args()

    if not os.path.isdir(args.phoneme_dir):
        print(f"ERROR: Phoneme directory not found: {args.phoneme_dir}")
        sys.exit(1)

    raw_files = sorted([f for f in os.listdir(args.phoneme_dir) if f.endswith('.raw')])
    if not raw_files:
        print(f"ERROR: No .raw files found in {args.phoneme_dir}")
        sys.exit(1)

    print(f"Packing {len(raw_files)} phoneme files...")
    pack_phoneme_index(args.phoneme_dir, args.output)


if __name__ == '__main__':
    main()
