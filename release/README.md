# WSOLA 中文声库 - 歌声合成系统

基于 TD-PSOLA 算法的轻量级中文歌唱合成引擎。录了 405 个中文音节后，输入拼音+简谱+时值即可合成唱歌音频。适合 ESP32-S3 等单片机实时运行。

## 项目结构

```
wsola/
├── src/
│   ├── synthesize_final.py   ★ 主引擎: PSOLA变调 + WSOLA调时长 + 交叉混音
│   ├── wsola.py               WSOLA 时间伸缩算法 (变时长不变调)
│   ├── voicebank.py           声库管理器 (加载/保存 WAV)
│   ├── phonemes.py            中文音素定义 + 录音指南 (405音节)
│   ├── ornaments.py           滑音/颤音/转音 示例
│   ├── record.py              录音辅助工具
│   ├── denoise.py             轻量降噪 (噪声门+低通)
│   ├── split_audio.py         裁切整段录音为单音节WAV
│   ├── demo.py                基础演示
│   ├── hou_lai.py             歌曲示例《后来》
│   └── recording_script.txt   录音文字脚本
│
├── esp32/
│   ├── td_psola.h             C 头文件
│   ├── td_psola.c             C 实现 (TD-PSOLA+降噪)
│   └── main.c                 ESP32-S3 I2S 播放示例
│
├── voicebank_audio/           405 个录音 WAV 文件 (拼音.wav)
├── output/                    合成输出
│   ├── happy_final_c4.wav     生日歌 C4
│   ├── happy_final_c5.wav     生日歌 C5 (升八度)
│   ├── ornaments.wav          滑音/颤音 演示
│   └── hou_lai.wav            刘若英《后来》
│
└── README.md
```

## 快速开始

### 1. 安装依赖
```bash
pip install numpy scipy
```

### 2. 录音
录音要求:
- 采样率: 44100 Hz (或 48000 Hz)
- 位深: 16-bit, 单声道
- 语调: 全部第一声 (高平调 55)
- 音高: C4 (261.6 Hz)
- 文件命名: 拼音.wav (如 `ba.wav`, `zhong.wav`)

查看完整清单:
```bash
python src/record.py --list
```

如果录成整段文件 (每 1.7s 一个音节), 用 `split_audio.py` 裁切:
```bash
# 修改 split_audio.py 中的 SRC 和 init_names
python src/split_audio.py
```

录音放入 `voicebank_audio/` 目录。

### 3. 合成生日歌
```bash
python src/synthesize_final.py
```

### 4. 合成自己的歌

格式: 每行 `(拼音, 简谱数字, 时值比例)`

```python
from synthesize_final import psola_one, concat_crossfade, save
from voicebank import VoiceBank

SR = 44100
NOTE = {1:261.63, 2:293.66, 3:329.63, 4:349.23, 5:392, 6:440, 7:493.88}

vbank = VoiceBank("voicebank_audio", SR)
vbank.load_directory("voicebank_audio")

# 《茉莉花》第一句: 3 3 5 6 1 1 6
song = [
    ("hao", 3, 0.5), ("yi", 3, 0.5), ("duo", 5, 0.5),
    ("mo", 6, 0.5), ("li", 1, 0.5), ("hua", 1, 1.0),
]

segs = [psola_one(vbank.get(py), NOTE.get(nn, 392), dur)
        for py, nn, dur in song]
out = concat_crossfade(segs)
save("output/my_song.wav", out)
```

## 核心算法

### WSOLA (Waveform Similarity Overlap-Add)
用于改变音频**时长**而不改变音高。在源音频中搜索与已输出信号最相似的帧进行叠加。

### TD-PSOLA (Time-Domain Pitch Synchronous Overlap-Add)
用于改变音频**音高**而不改变音色 (共振峰)。核心步骤:
1. 检测源音频基频 → 得到基音周期 T
2. 在每个周期的正峰值处设 pitch mark
3. 以 2T 长的 Hann 窗提取帧
4. 以目标周期间距放置帧, 重叠相加
5. 除以权重和消除振幅波动

### 持续音高变化 (psola_continuous)
在**一次** PSOLA 处理过程中, 每帧取不同目标周期, 实现滑音/颤音等效果。比多次调用 `psola_one` 拼接断点少、无杂音。

## API 参考

### psola_one(audio, target_f0, target_dur, sr=44100, src_f0=261.63)
单个音素的 PSOLA 变调+变时长。
- `audio`: 源音频 (numpy array)
- `target_f0`: 目标基频 (Hz)
- `target_dur`: 目标时长 (秒)
- `src_f0`: 源录音基频, 默认 C4=261.63

### psola_continuous(audio, target_dur, pitch_func, sr=44100, src_f0=261.63)
一次 PSOLA 合成, 音高连续变化。
- `pitch_func(t)`: 返回 t 秒处的目标基频, t ∈ [0, target_dur]

**示例**:
```python
# 滑音: C4 → G4
def glide(t):
    return 261.63 + (392 - 261.63) * min(t/1.5, 1.0)
audio = psola_continuous(src, 1.5, glide)

# 颤音: G4 以 5.5Hz 正弦抖动 ±0.9%
def vibrato(t):
    return 392 * (1 + 0.009 * np.sin(2*np.pi*5.5*t))
audio = psola_continuous(src, 2.0, vibrato)

# 滑音 + 尾颤
def combo(t):
    base = 262 + 130 * min(t/1.0, 1.0)
    if t > 1.0:
        base *= 1 + 0.01 * np.sin(2*np.pi*5.5*(t-1.0))
    return base
audio = psola_continuous(src, 2.0, combo)
```

### concat_crossfade(segments, sr=44100, cf_ms=10)
多段音频交叉淡入淡出拼接, 消除段间爆音。

### trim_silence(audio, threshold_db=-40)
掐掉音频首尾低于阈值的静音。

## 滑音/颤音制作要点

```
滑音:   pitch_func 用线性/曲线渐变
颤音:   pitch_func 用正弦调制, 典型参数:
        频率: 5~6 Hz (太快像拖拉机, 太慢没效果)
        深度: ±10~20 音分 (0.6%~1.2% 频率变化)
        过大会像警报器, 过小听不出

颤音步进: 不要拆成 N 次独立 PSOLA 调用拼在一起
         → 用 psola_continuous 一次性连续合成
         → 原因: 每次独立调用 PSOLA 都在处理整段音频,
           拼接处有硬切痕, N 次调用 = N-1 个爆音点
```

## ESP32-S3 移植

见 `esp32/` 目录。C 实现使用定点运算 (int16), 无浮点单元也可运行。

核心函数:
```c
psola_init(&psola, 44100);
psola_set_source_f0(&psola, 262); // C4
psola_synth(&psola, src, src_len, 392, 0.5, out, &out_len);
psola_denoise(&psola, out, out_len); // 噪声门 + 低通
```

I2S 输出和声库加载见 `esp32/main.c`。

## 依赖

- Python 3.7+
- numpy
- scipy

## 许可

MIT
