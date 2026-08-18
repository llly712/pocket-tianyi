"""
Pocket Tianyi - PSOLA Pitch Shifting Engine (Python Prototype)

PSOLA = Pitch-Synchronous Overlap and Add
Reference: Moulines & Charpentier 1990

Core algorithm:
1. Find pitch periods (epoch markers) in source audio using autocorrelation
2. To raise pitch: compress periods (overlap more aggressively)
3. To lower pitch: stretch periods (insert copies)
4. Apply Hanning window at each epoch, overlap-add to output buffer
"""

import numpy as np
from scipy.signal import correlate, windows


def find_pitch_marks(wave, sample_rate, min_f0=60, max_f0=800):
    """
    Detect pitch epochs (glottal closure instants) via autocorrelation.
    Returns array of sample indices where each pitch period begins.
    """
    wave = wave.astype(np.float64)
    n = len(wave)

    max_period = sample_rate // min_f0
    min_period = sample_rate // max_f0

    marks = []
    pos = 0

    while pos + max_period < n:
        frame_size = min(max_period * 2, n - pos)
        frame = wave[pos : pos + frame_size]
        frame -= np.mean(frame)

        corr = correlate(frame, frame, mode='full')
        corr = corr[len(corr) // 2 :]

        if len(corr) <= min_period:
            break

        search_start = min_period
        search_end = min(max_period, len(corr) - 1)
        if search_end <= search_start:
            break

        corr_segment = corr[search_start:search_end]
        if len(corr_segment) == 0:
            break

        peak_idx = np.argmax(corr_segment)
        period = search_start + peak_idx

        if corr_segment[peak_idx] < 0.3 * corr[0]:
            period = int(sample_rate / 200)

        marks.append(pos)
        pos += period

    return np.array(marks, dtype=np.int32)


def _hanning_window(length):
    """Symmetric Hanning window."""
    n = np.arange(length)
    return 0.5 * (1 - np.cos(2 * np.pi * n / (length - 1))) if length > 1 else np.ones(1)


def psola_shift(wave, sample_rate, target_f0, source_f0=None, pitch_marks=None):
    """
    PSOLA pitch shifting.

    Args:
        wave: 1D float64 array, source audio
        sample_rate: int
        target_f0: target pitch in Hz
        source_f0: source pitch in Hz (auto-detect if None)
        pitch_marks: pre-computed pitch mark array (auto-detect if None)

    Returns:
        1D float64 array of pitch-shifted audio
    """
    wave = wave.astype(np.float64)
    n = len(wave)

    if pitch_marks is None:
        pitch_marks = find_pitch_marks(wave, sample_rate)

    if len(pitch_marks) < 3:
        return wave.copy()

    periods = np.diff(pitch_marks)
    if source_f0 is None:
        source_f0 = sample_rate / np.median(periods)

    pitch_ratio = target_f0 / source_f0

    half_win = int(np.median(periods) * 0.6)
    if half_win < 8:
        half_win = 8

    output = np.zeros(int(n * 1.5) + sample_rate)
    output_pos = 0

    for i in range(len(pitch_marks)):
        center = pitch_marks[i]
        start = center - half_win
        end = center + half_win

        if start < 0 or end >= n:
            continue

        extract_len = end - start
        segment = wave[start:end].copy()
        window = _hanning_window(extract_len)
        segment *= window

        out_start = int(output_pos - half_win)
        out_end = out_start + extract_len

        if out_start < 0:
            segment = segment[-out_start:]
            out_start = 0
            extract_len = len(segment)
            out_end = out_start + extract_len

        while out_end >= len(output):
            output = np.pad(output, (0, sample_rate))

        output[out_start:out_end] += segment

        if i < len(pitch_marks) - 1:
            output_pos += periods[i] / pitch_ratio

    output_pos = int(output_pos)
    output = output[:output_pos]
    output /= np.max(np.abs(output)) + 1e-8

    return output


def psola_time_stretch(wave, sample_rate, factor, pitch_marks=None):
    """
    PSOLA time stretching (duration modification) without pitch change.

    factor > 1.0 = slower/longer
    factor < 1.0 = faster/shorter
    """
    wave = wave.astype(np.float64)
    if pitch_marks is None:
        pitch_marks = find_pitch_marks(wave, sample_rate)

    if len(pitch_marks) < 3:
        return wave.copy()

    periods = np.diff(pitch_marks)
    half_win = int(np.median(periods) * 0.6)
    if half_win < 8:
        half_win = 8

    output = np.zeros(int(len(wave) * factor * 1.2) + 1024)
    output_pos = 0
    n = len(wave)

    for i in range(len(pitch_marks)):
        center = pitch_marks[i]
        start = center - half_win
        end = center + half_win

        if start < 0 or end >= n:
            continue

        segment = wave[start:end].copy()
        window = _hanning_window(end - start)
        segment *= window

        out_start = int(output_pos) - half_win
        out_end = out_start + len(segment)

        if out_start < 0:
            offset = -out_start
            segment = segment[offset:]
            out_start = 0
            out_end = out_start + len(segment)

        while out_end >= len(output):
            output = np.pad(output, (0, 1024))

        output[out_start:out_end] += segment

        if i < len(pitch_marks) - 1:
            output_pos += periods[i] * factor
        else:
            output_pos += periods[i - 1] * factor if i > 0 else periods[0] * factor

    output = output[: int(output_pos)]
    output /= np.max(np.abs(output)) + 1e-8
    return output


def concatenate_phonemes(phonemes, sample_rate, crossfade_ms=15):
    """
    Concatenate multiple phoneme audio arrays with crossfade.

    Args:
        phonemes: list of 1D float64 arrays
        sample_rate: int
        crossfade_ms: overlap in milliseconds for smooth transition

    Returns:
        concatenated 1D float64 array
    """
    if not phonemes:
        return np.zeros(0)

    crossfade_samples = int(crossfade_ms * sample_rate / 1000)
    total_len = sum(len(p) for p in phonemes) - crossfade_samples * (len(phonemes) - 1)
    result = np.zeros(total_len + crossfade_samples)

    write_pos = 0
    for i, phoneme in enumerate(phonemes):
        phoneme = phoneme.astype(np.float64)
        plen = len(phoneme)

        if i > 0 and crossfade_samples > 0:
            overlap = min(crossfade_samples, plen, len(result) - write_pos)
            if overlap < 8:
                overlap = 0
            if overlap > 0:
                fade_in = np.linspace(0, 1, overlap)
                fade_out = np.linspace(1, 0, overlap)

                region_end = write_pos + overlap
                if region_end <= len(result):
                    result[write_pos : write_pos + overlap] *= fade_out
                    result[write_pos : write_pos + overlap] += phoneme[:overlap] * fade_in
                write_pos += plen - overlap
                remain = plen - overlap
                if remain > 0 and write_pos + remain <= len(result):
                    result[write_pos : write_pos + remain] = phoneme[overlap:overlap+remain]
            else:
                # No overlap, just append
                while write_pos + plen > len(result):
                    result = np.pad(result, (0, plen))
                result[write_pos : write_pos + plen] = phoneme
                write_pos += plen
        else:
            end_pos = write_pos + plen
            if end_pos > len(result):
                result = np.pad(result, (0, end_pos - len(result)))
            result[write_pos:end_pos] = phoneme
            write_pos = end_pos

    result = result[:write_pos]
    result /= np.max(np.abs(result)) + 1e-8
    return result


def midi_to_freq(midi_note):
    """Convert MIDI note number to frequency in Hz."""
    return 440.0 * (2 ** ((midi_note - 69) / 12))


def generate_sine_vowel(freq, duration_ms, sample_rate, vowel='a'):
    """
    Generate a synthetic vowel sound for testing.
    Formant frequencies (F1, F2) approximate Chinese vowels.
    """
    t = np.linspace(0, duration_ms / 1000, int(sample_rate * duration_ms / 1000), endpoint=False)

    if vowel == 'a':
        f1, f2 = 700, 1200
    elif vowel == 'o':
        f1, f2 = 500, 850
    elif vowel == 'e':
        f1, f2 = 550, 1100
    elif vowel == 'i':
        f1, f2 = 300, 2300
    elif vowel == 'u':
        f1, f2 = 350, 750
    else:
        f1, f2 = 600, 1000

    wave = (0.5 * np.sin(2 * np.pi * freq * t) +
            0.2 * np.sin(2 * np.pi * freq * 2 * t) +
            0.1 * np.sin(2 * np.pi * freq * 3 * t) +
            0.3 * np.sin(2 * np.pi * f1 * t) +
            0.15 * np.sin(2 * np.pi * f2 * t))

    env = np.ones_like(t)
    attack = int(0.01 * sample_rate)
    release = int(0.05 * sample_rate)
    if attack > 0:
        env[:attack] = np.linspace(0, 1, attack)
    if release > 0 and release < len(env):
        env[-release:] = np.linspace(1, 0, release)
    wave *= env
    wave /= np.max(np.abs(wave)) + 1e-8
    return wave
