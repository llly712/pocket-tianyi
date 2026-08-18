# Pocket Tianyi — Vocaloid 预渲染指南

## 为什么

ESP32-S3 不跑实时合成。所有唱歌在 PC 上用 Vocaloid + 洛天依 V3 渲染好，TF 卡插上直接播。音质 = Vocaloid 原生。

## 你需要渲染什么

每个韵母 × 每个音高 = 独立文件。

键盘范围: A3(57) ~ G5(79)，共 23 个音高

韵母清单 (39个):
a, o, e, i, u, v, ai, ei, ao, ou, an, en, ang, eng, ong, er,
ia, ie, iao, iu, ian, in, iang, ing, iong,
ua, uo, uai, ui, uan, un, uang, ue, vn, van, ueng,
n, ng

总计: 39 × 23 = 897 个文件

## 做法 (Vocaloid 编辑器)

1. 新建工程
2. 放一个音符 C4(60)，时长 1 秒，歌词填 "a"
3. 导出 WAV → a_60.wav
4. 改歌词为 "a"，移调 → 导出 a_61.wav (C#4)
5. 重复直到 a_79.wav (G5)
6. 换歌词 "i" → 从 MIDI 57 导出到 79
7. 重复所有韵母...

如果 Vocaloid 支持批量导出：
  - 写一个 VSQX 包含所有音高，每个音高一行歌词
  - 一键导出所有文件

## 文件命名

```
/samples/{final}_{midi}.raw

例如:
  /samples/a_57.raw    A3
  /samples/a_60.raw    C4
  /samples/i_60.raw    C4, 韵母 "i"
  /samples/an_60.raw   C4, 韵母 "an"
  ...
```

## 转换脚本

把 Vocaloid 导出的 WAV 转成 .raw（无头 PCM）:

```bash
python tools/convert_samples.py <wav_directory> --output <tianyi_project>/firmware/pocket_tianyi/data/samples/
```

然后把 data/samples/ 整个文件夹拷进 TF 卡即可。
