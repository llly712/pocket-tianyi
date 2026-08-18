# Pocket Tianyi (口袋洛天依)

一个口袋大小的洛天依歌声合成器。受 Pocket Miku (NSX-39) 启发，用 ESP32-S3 实现了硬件实时歌唱合成、电容触摸钢琴键盘、LED 引导演奏、WiFi 曲库上传等功能。

贡献者: llly712

## 项目结构

```
pocket_tianyi/
├── firmware/               # ESP32-S3 固件 (Arduino IDE)
│   └── pocket_tianyi/
│       ├── pocket_tianyi.ino     # 主程序 (setup + loop, 双核任务)
│       ├── config.h              # 引脚定义 + 常量
│       ├── globals.h             # 跨文件全局变量
│       ├── audio_engine.cpp/h    # 音频引擎包装层 (TD-PSOLA + 样本播放)
│       ├── td_psola.c/h          # TD-PSOLA C 引擎 (变调 + 降噪)
│       ├── touch.cpp/h           # GT911 x2 触摸驱动 + 键位映射
│       ├── song_player.cpp/h     # .song 曲库解析 + LED 引导
│       ├── display.cpp/h         # ST7735 TFT 驱动 (零依赖)
│       ├── led.cpp/h             # WS2812B 灯阵驱动 (裸时序)
│       ├── wifi_upload.cpp/h     # WiFi AP + HTTP 曲库上传
│       ├── phoneme_db.cpp/h      # 音素库管理 (SD + Flash 双存储)
│       ├── pinyin_engine.cpp/h   # 拼音输入引擎
│       └── data/                 # LittleFS 上传内容 (图片/音素)
├── hardware/                # 硬件设计
│   ├── schematic.md         # 原理图 + 完整接线表 + 最终引脚分配
│   └── BOM.md               # 物料清单
├── prototype/               # Python 合成原型验证
├── tools/                   # PC 工具
│   ├── composer/            # 天依编曲器 GUI (PySide6)
│   ├── convert_phonemes.py  # WAV -> .raw 音素转换
│   ├── convert_voicebank.py # 声库批量转换
│   ├── make_flash_image.py  # SPI Flash 镜像打包
│   ├── phoneme_recording_guide.md  # 音素录音指南
│   ├── TF_CARD_STRUCTURE.md # TF 卡文件结构
│   └── VOCALOID_RENDER_GUIDE.md   # Vocaloid 预渲染指南
├── release/                 # WSOLA 中文声库工程 (PC 端合成)
│   ├── src/                 # Python 合成引擎 (PSOLA/WSOLA)
│   ├── esp32/               # ESP32 C 移植
│   └── voicebank_audio/     # 405 音节录音
└── voicebank_multi/         # 23 个音高"啦"样本 (自由演奏用)
```

## 功能

- 自由演奏模式: 23 个原生音高"啦"样本, 按键即播, 滑音/弯音/颤音
- 引导演奏模式: 加载 .song 曲库, LED 亮键引导, 按键判定得分
- 拼音歌词输入: 触摸键盘 T9 多击输入
- WiFi 曲库上传: AP 模式 + HTTP 网页拖拽上传
- TD-PSOLA 实时变调: 405 音节声库, 唱歌词
- 深度休眠: 长按 MODE 键, 18650 电池待机数月
- LED 灯阵校准: 触摸面板逐键校准映射

## 固件烧录

需要 Arduino IDE + ESP32-S3 板卡支持。

1. 安装 ESP32-S3 板卡: 附加开发板管理器网址填
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
2. 打开 `firmware/pocket_tianyi/pocket_tianyi.ino`
3. 工具 -> 开发板 -> ESP32S3 Dev Module
4. 上传

依赖库: 无外部库依赖 (显示/灯阵/音频均为裸驱动)。

## TF 卡文件结构

```
G:/
├── voicebank/           # 405 音素 WAV (SONG 模式 PSOLA 用)
├── voicebank_multi/     # 23 个"啦" WAV (PLAY 模式自由演奏用)
├── songs/               # .song 歌谱文件
├── splash.bmp           # 开屏 Logo
├── tianyi_look.bmp      # WiFi 界面图片
└── tianyi_eat.bmp       # 完成界面图片
```

## .song 曲库格式

```
# 歌名
t=120
n=zhu,5,0.75  ni,5,0.75  sheng,6,1.0  ri,5,1.0
n=kuai,1,1.0  le,7,1.5
```

- `t=` 速度 BPM
- `n=拼音,简谱号,时值比例`
- 简谱号: 1=C4, 2=D4 ... 7=B4, 8=C5 ... 14=B5

用 `tools/composer/tianyi_composer.py` (PySide6 GUI) 可视化编辑并上传。

## 硬件

- 主控: ESP32-S3 (双核 240MHz)
- 键盘: 2x 4.3 寸 GT911 电容触摸面板 (A3-G5, 22 键)
- 显示: HS180S10B 1.8 寸 ST7735 TFT
- 音频: MAX98357A I2S 功放
- 灯阵: 22x WS2812B
- 存储: TF 卡 + W25Q128 外置 Flash
- 电源: 18650 电池 + TP4056 充电 + DW01 保护

完整接线和引脚分配见 `hardware/schematic.md`。

## 音素录制

声库用 XStudio 录制, 统一 C4 (261.63Hz) 平调, 48000Hz 采样率。
录音清单见 `tools/phoneme_recording_guide.md`。

405 音节 CVVC 拆分, 由 `tools/convert_phonemes.py` 自动处理。

## 许可

MIT License。详见 LICENSE。
