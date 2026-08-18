# Pocket Tianyi - 音素录音清单 (CVVC)
#
# 录音方法：
#   1. Vocaloid 编辑器里选洛天依声库
#   2. 打一个 C4 音符 (MIDI 60, 262Hz)，时长 1-1.5 秒
#   3. 画平调 PIT 线 (全部 0 偏移)
#   4. 输入的歌词见下方
#   5. 导出 WAV → 用 tools/extract_phonemes.py 裁剪 → .raw
#   6. .raw 文件拷进 TF 卡根目录
#
# 文件命名：f_<韵母>.raw   例如 f_a.raw / f_i.raw
# 如果带了声调变体：f_<韵母><声调>.raw  例如 f_a1.raw
#
# 总共约 56 段，每段 ~0.8-1.2 秒 @ 22050Hz = ~40KB
# 56 × 40KB ≈ 2.3MB，TF 卡绰绰有余

────────────────────────────────────────────────────────
一、韵母 (Finals) — 39 段，录 C4 平调
────────────────────────────────────────────────────────

简单韵母 (6):
  a      → Vocaloid 歌词: a  (啊)
  o      → Vocaloid 歌词: o  (哦)
  e      → Vocaloid 歌词: e  (鹅)
  i      → Vocaloid 歌词: yi (衣)
  u      → Vocaloid 歌词: wu (乌)
  v (ü)  → Vocaloid 歌词: yu (鱼)

复合韵母 (7):
  ai     → Vocaloid 歌词: ai  (挨)
  ei     → Vocaloid 歌词: ei  (欸)
  ao     → Vocaloid 歌词: ao  (凹)
  ou     → Vocaloid 歌词: ou  (欧)
  an     → Vocaloid 歌词: an  (安)
  en     → Vocaloid 歌词: en  (恩)
  er     → Vocaloid 歌词: er  (儿)

鼻韵母 (5):
  ang    → Vocaloid 歌词: ang
  eng    → Vocaloid 歌词: eng
  ong    → Vocaloid 歌词: weng (翁的韵腹) 或 hong->ong 裁剪
  ing    → Vocaloid 歌词: ying
  iang   → Vocaloid 歌词: yang

i 介音系列 (7):
  ia     → Vocaloid 歌词: ya   (呀)
  ie     → Vocaloid 歌词: ye   (耶)
  iao    → Vocaloid 歌词: yao  (腰)
  iu     → Vocaloid 歌词: you  (优)
  ian    → Vocaloid 歌词: yan  (烟)
  in     → Vocaloid 歌词: yin  (音)
  iong   → Vocaloid 歌词: yong (用)

u 介音系列 (8):
  ua     → Vocaloid 歌词: wa   (蛙)
  uo     → Vocaloid 歌词: wo   (窝)
  uai    → Vocaloid 歌词: wai  (歪)
  ui     → Vocaloid 歌词: wei  (威)
  uan    → Vocaloid 歌词: wan  (弯)
  un     → Vocaloid 歌词: wen  (温)
  uang   → Vocaloid 歌词: wang (汪)
  ueng   → Vocaloid 歌词: weng (翁)

ü 系列 (3):
  ue     → Vocaloid 歌词: yue  (约)
  vn     → Vocaloid 歌词: yun  (云)
  van    → Vocaloid 歌词: yuan (渊)

────────────────────────────────────────────────────────
二、鼻韵尾 (Codas) — 2 段
────────────────────────────────────────────────────────

  n      → Vocaloid 歌词: en  再裁出尾部 n 段
  ng     → Vocaloid 歌词: eng 再裁出尾部 ng 段

────────────────────────────────────────────────────────
三、声母过渡段 (CV Transitions) — 可选，提升自然度
────────────────────────────────────────────────────────

如果只录韵母，合成出来的音头会很生硬 (突然跳到元音)。
录 CV 过渡段可以让起音自然：

每段用辅助元音+声母+主韵母的方式录：
  b_a.raw   → Vocaloid 歌词: ba  裁出 b→a 过渡段
  p_a.raw   → Vocaloid 歌词: pa
  m_a.raw   → Vocaloid 歌词: ma
  f_a.raw   → Vocaloid 歌词: fa
  d_a.raw   → Vocaloid 歌词: da
  t_a.raw   → Vocaloid 歌词: ta
  n_a.raw   → Vocaloid 歌词: na
  l_a.raw   → Vocaloid 歌词: la
  g_a.raw   → Vocaloid 歌词: ga
  k_a.raw   → Vocaloid 歌词: ka
  h_a.raw   → Vocaloid 歌词: ha
  j_i.raw   → Vocaloid 歌词: ji  (j只和i/ü拼)
  q_i.raw   → Vocaloid 歌词: qi
  x_i.raw   → Vocaloid 歌词: xi
  zh_a.raw  → Vocaloid 歌词: zha
  ch_a.raw  → Vocaloid 歌词: cha
  sh_a.raw  → Vocaloid 歌词: sha
  r_e.raw   → Vocaloid 歌词: re
  z_a.raw   → Vocaloid 歌词: za
  c_a.raw   → Vocaloid 歌词: ca
  s_a.raw   → Vocaloid 歌词: sa
  w_a.raw   → Vocaloid 歌词: wa
  y_i.raw   → Vocaloid 歌词: yi

共 23 段，如果偷懒可以先不录，韵母够跑起来。

────────────────────────────────────────────────────────
完工检查清单
────────────────────────────────────────────────────────

[ ] 韵母 39 段  → f_a.raw ~ f_vn.raw
[ ] 鼻韵尾 2 段 → f_coda_n.raw, f_coda_ng.raw
[ ] (可选) 声母 23 段
[ ] 全部 .raw 文件拷进 TF 卡根目录
[ ] 插卡开机 → 串口打印 "Phoneme DB: TF card (SD)"
[ ] 测试: PLAY 模式按键盘 → 能唱出声音
