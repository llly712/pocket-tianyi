"""WSOLA (Waveform Similarity Overlap-Add) algorithm for time-scale modification.

基于波形相似叠加的时间伸缩算法，用于改变音频时长而不改变音高。
"""

import numpy as np
from scipy import signal
from typing import Tuple


class WSOLA:
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate

    def time_stretch(
        self,
        audio: np.ndarray,
        target_duration: float,
        frame_ms: float = 20.0,
        tolerance_ms: float = 10.0,
    ) -> np.ndarray:
        """对音频进行时间伸缩处理。

        Args:
            audio: 输入音频 (1D numpy array)
            target_duration: 目标时长（秒）
            frame_ms: 分析帧长度（毫秒），默认20ms（对于44.1kHz为882采样点）
            tolerance_ms: 搜索容差（毫秒），默认10ms

        Returns:
            伸缩后的音频 (1D numpy array)
        """
        audio = audio.astype(np.float32)
        if audio.ndim == 2:
            audio = audio.mean(axis=1)

        N = len(audio)
        frame_len = int(frame_ms / 1000 * self.sample_rate)
        tolerance = int(tolerance_ms / 1000 * self.sample_rate)

        target_len = int(target_duration * self.sample_rate)
        if target_len <= frame_len:
            return audio[:target_len]

        audio_padded = np.pad(audio, (0, tolerance + frame_len), mode="reflect")

        scale = target_len / N
        hop_analysis = int(frame_len * 0.25)
        hop_synthesis = max(1, int(hop_analysis * scale))

        output = np.zeros(target_len + frame_len, dtype=np.float32)
        fade_in = np.linspace(0, 1, frame_len, dtype=np.float32)
        fade_out = np.linspace(1, 0, frame_len, dtype=np.float32)
        window = np.hanning(frame_len).astype(np.float32)

        pos_synth = 0
        pos_anal = 0
        max_shift = tolerance

        while pos_synth + frame_len < target_len:
            ideal_anal = int(pos_synth / scale)

            search_start = max(0, ideal_anal - max_shift)
            search_end = min(N - frame_len, ideal_anal + max_shift)

            if search_end <= search_start:
                break

            best_offset = self._find_best_match(
                audio_padded, output, pos_synth, search_start, search_end, frame_len, window
            )

            pos_anal = best_offset

            out_frame = audio_padded[pos_anal : pos_anal + frame_len]
            length = min(frame_len, target_len + frame_len - pos_synth)
            if length < frame_len:
                out_frame = out_frame[:length]
                w = window[:length]
                output[pos_synth : pos_synth + length] += out_frame * w
            else:
                output[pos_synth : pos_synth + frame_len] += out_frame * window

            pos_synth += hop_synthesis

        output = output[:target_len]
        output = output / (np.max(np.abs(output)) + 1e-10)
        return output.astype(np.float32)

    def _find_best_match(
        self,
        audio: np.ndarray,
        output: np.ndarray,
        pos_synth: int,
        search_start: int,
        search_end: int,
        frame_len: int,
        window: np.ndarray,
    ) -> int:
        """在搜索范围内找到与输出上下文最匹配的分析帧位置。"""
        if pos_synth >= frame_len:
            ctx = output[pos_synth - frame_len : pos_synth]
            ref = np.flip(np.convolve(ctx, np.flip(audio[search_start:search_end + frame_len - 1]), mode="valid"))
            best_offset = search_start + np.argmax(ref)
        else:
            best_offset = search_start

        return best_offset

    def resample_to_duration(self, audio: np.ndarray, target_duration: float) -> np.ndarray:
        """便捷方法：将音频伸缩到指定时长。"""
        return self.time_stretch(audio, target_duration)


def wsola_stretch(
    audio: np.ndarray,
    target_duration: float,
    sample_rate: int = 44100,
) -> np.ndarray:
    """快捷函数：使用 WSOLA 伸缩音频。"""
    w = WSOLA(sample_rate)
    return w.time_stretch(audio, target_duration)
