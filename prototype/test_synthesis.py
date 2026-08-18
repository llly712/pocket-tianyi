"""
Test script: verify PSOLA engine + concatenation with synthetic vowels.
Run: python test_synthesis.py
Outputs: output.wav - a simple synthesized melody.
"""

import numpy as np
from scipy.io import wavfile
from psola_engine import (
    generate_sine_vowel,
    psola_shift,
    concatenate_phonemes,
    midi_to_freq,
    find_pitch_marks,
)

SAMPLE_RATE = 22050


def test_single_note():
    """Test: generate a vowel, shift to a different pitch."""
    print("[1/4] Generating synthetic vowel 'a' at C4 (262 Hz)...")
    src = generate_sine_vowel(262, 600, SAMPLE_RATE, vowel='a')

    print("      Pitch-shifting to G4 (392 Hz)...")
    marks = find_pitch_marks(src, SAMPLE_RATE)
    shifted = psola_shift(src, SAMPLE_RATE, target_f0=392, pitch_marks=marks)

    wavfile.write("output_single.wav", SAMPLE_RATE, (shifted * 32767).astype(np.int16))
    print("      -> output_single.wav")


def test_melody():
    """Test: a simple melody using PSOLA pitch shifting."""
    print("[2/4] Generating melody 'Do Re Mi Fa So' ...")
    src = generate_sine_vowel(262, 400, SAMPLE_RATE, vowel='a')
    marks = find_pitch_marks(src, SAMPLE_RATE)
    melody_notes = [60, 62, 64, 65, 67, 69, 71, 72]  # C D E F G A B C

    segments = []
    for note in melody_notes:
        freq = midi_to_freq(note)
        shifted = psola_shift(src, SAMPLE_RATE, target_f0=freq, pitch_marks=marks)
        segments.append(shifted)

    result = concatenate_phonemes(segments, SAMPLE_RATE, crossfade_ms=20)
    wavfile.write("output_melody.wav", SAMPLE_RATE, (result * 32767).astype(np.int16))
    print("      -> output_melody.wav")


def test_chinese_syllables():
    """Test: synthesize Chinese-like syllables with different vowels."""
    print("[3/4] Synthesizing Chinese syllables 'ni hao shi jie' ...")

    initials = {
        'n': (generate_sine_vowel, 150, 80, 'i'),
        'h': (generate_sine_vowel, 200, 80, 'e'),
        'sh': (generate_sine_vowel, 180, 100, 'i'),
        'j': (generate_sine_vowel, 220, 80, 'i'),
    }

    finals = {
        'i': ('i', 300),
        'ao': ('a', 400),
        'ie': ('i', 400),
    }

    vowels_map = {'i': 'i', 'ao': 'a', 'ie': 'i'}
    dummy_wave = generate_sine_vowel(262, 100, SAMPLE_RATE, 'a')
    dummy_marks = find_pitch_marks(dummy_wave, SAMPLE_RATE)

    melody_notes = [64, 64, 62, 62]  # E E D D

    segments = []
    syllables = [
        ('ni', 3, 64),
        ('hao', 3, 64),
        ('shi', 4, 62),
        ('jie', 4, 62),
    ]

    for pinyin, tone, note in syllables:
        vowel = vowels_map.get(pinyin, 'a')
        duration = 350

        src = generate_sine_vowel(262, duration, SAMPLE_RATE, vowel=vowel)
        marks = find_pitch_marks(src, SAMPLE_RATE)

        target_pitches = [midi_to_freq(note)]
        if tone == 3:
            target_pitches = [midi_to_freq(note - 1), midi_to_freq(note)]

        syll_segments = []
        dur_per_seg = duration // len(target_pitches)
        for tp in target_pitches:
            sub_src = generate_sine_vowel(262, dur_per_seg, SAMPLE_RATE, vowel=vowel)
            sub_marks = find_pitch_marks(sub_src, SAMPLE_RATE)
            shifted = psola_shift(sub_src, SAMPLE_RATE, target_f0=tp, pitch_marks=sub_marks)
            syll_segments.append(shifted)

        syll = concatenate_phonemes(syll_segments, SAMPLE_RATE, crossfade_ms=5)
        segments.append(syll)

    result = concatenate_phonemes(segments, SAMPLE_RATE, crossfade_ms=15)
    wavfile.write("output_chinese.wav", SAMPLE_RATE, (result * 32767).astype(np.int16))
    print("      -> output_chinese.wav")


def test_pitch_bend():
    """Test: simulate finger sliding on key (PIT line effect)."""
    print("[4/4] Simulating PIT line: slide up then down on a single note...")
    src = generate_sine_vowel(262, 1500, SAMPLE_RATE, vowel='a')
    marks = find_pitch_marks(src, SAMPLE_RATE)

    base_freq = 330  # E4
    bend_curve = np.concatenate([
        np.linspace(-50, 80, 300),    # slide up 80 cents
        np.linspace(80, -30, 200),    # slide down
        np.linspace(-30, 0, 200),     # return to center
    ])

    segments = []
    window_ms = 50
    window_samples = int(window_ms * SAMPLE_RATE / 1000)
    total_samples = len(bend_curve) * window_samples

    for i, bend in enumerate(bend_curve):
        freq = base_freq * (2 ** (bend / 1200))
        chunk_len = min(window_samples, len(src) - i * 100)
        if chunk_len < 100:
            continue
        chunk = src[i*100 : i*100 + chunk_len]
        if len(chunk) < 50:
            continue
        chunk_marks = find_pitch_marks(chunk, SAMPLE_RATE)
        shifted = psola_shift(chunk, SAMPLE_RATE, target_f0=freq, pitch_marks=chunk_marks)
        segments.append(shifted)

    result = concatenate_phonemes(segments, SAMPLE_RATE, crossfade_ms=10)
    wavfile.write("output_pitchbend.wav", SAMPLE_RATE, (result * 32767).astype(np.int16))
    print("      -> output_pitchbend.wav")


if __name__ == '__main__':
    print("=" * 50)
    print("  Pocket Tianyi - PSOLA Engine Verification")
    print("=" * 50)
    test_single_note()
    test_melody()
    test_chinese_syllables()
    test_pitch_bend()
    print("=" * 50)
    print("  Done! Check output_*.wav files.")
