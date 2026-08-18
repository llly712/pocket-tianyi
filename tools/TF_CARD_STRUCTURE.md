# Pocket Tianyi TF 卡文件结构

TF 卡根目录:

```
G:/
├── voicebank/          ← 405 个音素文件 (TD-PSOLA 引擎加载)
│   ├── a.wav
│   ├── ai.wav
│   ├── an.wav
│   ├── ...
│   └── zuo.wav
│
├── songs/              ← 歌谱文件 (引导演奏模式)
│   ├── 小星星.song
│   ├── 生日歌.song
│   ├── 后来.song
│   └── ...
│
└── samples/            ← (可选) 预渲染样本 / 自由演奏 wav
    ├── yi_60.wav
    ├── shan_60.wav
    └── ...
```

## voicebank/ — 音素文件

- 格式: `.wav` (标准 WAV, 16-bit mono) 或 `.raw` (纯 PCM int16, 无头)
- 采样率: **48000 Hz**
- 源音高: **C4** (XStudio 录制)
- 数量: 405 个音节
- 文件名: 拼音.wav (全小写)

生成方法:
```bash
# 从原始 WAV 转 raw (去头, 省 44 字节/文件)
python tools/convert_voicebank.py "release/voicebank_audio/" -o firmware/pocket_tianyi/data/

# 把 data/ 下所有文件拷进 TF 卡 /voicebank/ 目录
```

## songs/ — 歌谱文件

格式 (每音符: 拼音,简谱号,时值比例):
```
# 歌名
t=120                 速度 BPM
n=zhu,5,0.75  ni,5,0.75  sheng,6,1.0  ri,5,1.0
n=kuai,1,1.0  le,7,1.5
```

简谱号对应音高:
| 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|----|----|----|----|----|----|
| C4 | D4 | E4 | F4 | G4 | A4 | B4 |

高八度: 8=C5, 9=D5, ... 14=B5

## 灯阵引导模式

- LED 亮起 → 按对应琴键 → 播放当前字
- 按对 → 得分 +1, 下一灯亮
- 按错 → 红灯闪一下
- 歌曲播完 → 显示得分

## 自由演奏模式

- 按键 → 用拼音缓冲区里的字 + 当前音高 → 加载声库 → PSOLA 合成 → 播
- 松手 → 停
- 滑动 → 弯音
