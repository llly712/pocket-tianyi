"""声库管理器：存储、加载和管理录音音素文件。"""

import os
import json
import struct
import wave
from typing import Dict, Optional, List, Tuple
import numpy as np


class VoiceBank:
    """中文音节声库。

    每个音节存储为:
    - 音频数据 (numpy array)
    - 原始时长 (秒)
    - 元信息 (拼音、声母、韵母、例字等)
    """

    def __init__(self, bank_dir: str, sample_rate: int = 44100):
        self.bank_dir = bank_dir
        self.sample_rate = sample_rate
        self.entries: Dict[str, dict] = {}  # pinyin -> {audio, duration, metadata}

    def add_wav(self, pinyin: str, wav_path: str) -> None:
        """添加一个 WAV 文件到声库。"""
        audio, sr = self._read_wav(wav_path)
        if sr != self.sample_rate:
            import scipy.signal as signal
            audio = signal.resample(audio, int(len(audio) * self.sample_rate / sr))
            audio = audio.astype(np.float32)

        duration = len(audio) / self.sample_rate
        self.entries[pinyin] = {
            "audio": audio,
            "duration": duration,
            "wav_path": wav_path,
        }

    def add_audio(self, pinyin: str, audio: np.ndarray) -> None:
        """直接添加音频数组到声库。"""
        audio = audio.astype(np.float32)
        duration = len(audio) / self.sample_rate
        self.entries[pinyin] = {
            "audio": audio,
            "duration": duration,
            "wav_path": None,
        }

    def get(self, pinyin: str) -> Optional[np.ndarray]:
        """获取指定拼音的音频数据。"""
        entry = self.entries.get(pinyin)
        return entry["audio"] if entry else None

    def get_duration(self, pinyin: str) -> float:
        """获取指定拼音的原始时长（秒）。"""
        entry = self.entries.get(pinyin)
        return entry["duration"] if entry else 0.0

    def has(self, pinyin: str) -> bool:
        """检查声库中是否存在指定拼音。"""
        return pinyin in self.entries

    def load_directory(self, wav_dir: str) -> int:
        """从目录批量加载 WAV 文件，文件名作为拼音。"""
        count = 0
        for fname in os.listdir(wav_dir):
            if fname.lower().endswith(".wav"):
                pinyin = os.path.splitext(fname)[0].lower()
                self.add_wav(pinyin, os.path.join(wav_dir, fname))
                count += 1
        return count

    def save(self, meta_path: Optional[str] = None) -> None:
        """保存声库到磁盘（音频为 WAV，元信息为 JSON）。"""
        os.makedirs(self.bank_dir, exist_ok=True)
        if meta_path is None:
            meta_path = os.path.join(self.bank_dir, "voicebank.json")

        os.makedirs(os.path.join(self.bank_dir, "audio"), exist_ok=True)

        meta = {}
        for pinyin, entry in self.entries.items():
            wav_filename = f"{pinyin}.wav"
            wav_path = os.path.join(self.bank_dir, "audio", wav_filename)
            self._write_wav(wav_path, entry["audio"])
            meta[pinyin] = {
                "duration": entry["duration"],
                "wav_path": wav_filename,
            }

        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, bank_dir: str, meta_path: Optional[str] = None,
             sample_rate: int = 44100) -> "VoiceBank":
        """从磁盘加载声库。"""
        if meta_path is None:
            meta_path = os.path.join(bank_dir, "voicebank.json")

        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)

        vbank = cls(bank_dir, sample_rate)
        for pinyin, info in meta.items():
            wav_path = os.path.join(bank_dir, "audio", info["wav_path"])
            if os.path.exists(wav_path):
                vbank.add_wav(pinyin, wav_path)
        return vbank

    def list_pinyin(self) -> List[str]:
        """列出声库中所有拼音。"""
        return sorted(self.entries.keys())

    def stats(self) -> dict:
        """返回声库统计信息。"""
        total = len(self.entries)
        total_dur = sum(e["duration"] for e in self.entries.values())
        return {
            "count": total,
            "total_duration": total_dur,
            "avg_duration": total_dur / total if total > 0 else 0,
        }

    def _read_wav(self, path: str) -> Tuple[np.ndarray, int]:
        with wave.open(path, "rb") as wf:
            nchannels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            nframes = wf.getnframes()
            raw = wf.readframes(nframes)

        if sampwidth == 2:
            dtype = np.int16
        elif sampwidth == 4:
            dtype = np.int32
        else:
            dtype = np.int16

        data = np.frombuffer(raw, dtype=dtype).astype(np.float32)
        if nchannels > 1:
            data = data.reshape(-1, nchannels).mean(axis=1)

        peak = np.max(np.abs(data))
        if peak > 0:
            data = data / (2 ** (8 * sampwidth - 1))

        return data, framerate

    def _write_wav(self, path: str, audio: np.ndarray) -> None:
        audio = audio.astype(np.float32)
        peak = np.max(np.abs(audio))
        if peak > 0:
            audio = audio / peak

        audio_i16 = (audio * 32767).clip(-32768, 32767).astype(np.int16)
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_i16.tobytes())
