"""轻量降噪: 噪声门 + 1极低通，无FFT，适合PSOLA输出后处理。"""

import numpy as np


class NoiseReducer:
    """极简降噪器: 噪声门 + 一阶IIR低通，适合单片机。

    噪声门: 信号幅值低于阈值的部分静音
    低通:   滤除高频杂讯（PSOLA拼接产生的咔嗒声）
    """

    def __init__(self, sample_rate: int = 44100):
        self.sr = sample_rate
        self.gate_threshold = 0.02    # 噪声门阈值 (0~1)
        self.lp_alpha = 0.3           # 低通系数 (0=最强滤波, 1=不过滤)
        self.attack_ms = 5            # 噪声门起音时间
        self.release_ms = 30          # 噪声门释放时间

    def process(self, audio: np.ndarray) -> np.ndarray:
        """降噪处理。"""
        audio = audio.astype(np.float32).ravel()

        # 1. 低通滤波 (1极 IIR: y[n] = a*x[n] + (1-a)*y[n-1])
        filtered = self._lowpass(audio)

        # 2. 噪声门 (软膝型, 避免硬切导致的咔嗒声)
        gated = self._noise_gate(filtered)

        # 3. 削顶保护
        gated = np.clip(gated, -1.0, 1.0)

        return gated.astype(np.float32)

    def _lowpass(self, x: np.ndarray) -> np.ndarray:
        if self.lp_alpha >= 0.99:
            return x
        y = np.zeros_like(x)
        y[0] = x[0]
        for i in range(1, len(x)):
            y[i] = self.lp_alpha * x[i] + (1.0 - self.lp_alpha) * y[i - 1]
        return y

    def _noise_gate(self, x: np.ndarray) -> np.ndarray:
        """带起音/释放时间的软膝噪声门。"""
        N = len(x)
        y = np.zeros(N, dtype=np.float32)

        attack_coeff = np.exp(-1.0 / (self.attack_ms / 1000 * self.sr)) if self.attack_ms > 0 else 0.0
        release_coeff = np.exp(-1.0 / (self.release_ms / 1000 * self.sr)) if self.release_ms > 0 else 0.0

        envelope = 0.0
        for i in range(N):
            # 平滑能量包络
            abs_val = abs(x[i])
            if abs_val > envelope:
                envelope = attack_coeff * envelope + (1.0 - attack_coeff) * abs_val
            else:
                envelope = release_coeff * envelope + (1.0 - release_coeff) * abs_val

            # 软膝增益
            if envelope < self.gate_threshold * 0.5:
                gain = 0.0
            elif envelope < self.gate_threshold:
                # 平滑过渡
                t = (envelope - self.gate_threshold * 0.5) / (self.gate_threshold * 0.5)
                gain = t
            else:
                gain = 1.0

            y[i] = x[i] * gain

        return y
