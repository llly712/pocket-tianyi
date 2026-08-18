/**
 * td_psola.h — TD-PSOLA + 降噪, 适配 ESP32-S3
 *
 * 特性:
 *   - 自相关基频检测 (16位定点, 无浮点单元也可用)
 *   - 峰值对齐 pitch mark
 *   - Hann 窗重叠相加
 *   - 噪声门 + 一阶低通降噪
 *   - 内存: ~4KB 工作缓冲 + 音源 ROM
 *
 * 用法:
 *   psola_init(&psola, 44100);
 *   psola_set_source_f0(&psola, 262); // C4
 *   psola_synth(&psola, src_audio, src_len, target_f0, target_dur,
 *               out_buf, &out_len);
 *   psola_denoise(out_buf, out_len);
 */

#ifndef TD_PSOLA_H
#define TD_PSOLA_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef PSOLA_MAX_SRC_LEN
#define PSOLA_MAX_SRC_LEN   24000   // ~0.5s @48kHz
#endif

#ifndef PSOLA_MAX_OUT_LEN
#define PSOLA_MAX_OUT_LEN   48000   // ~1.0s @48kHz
#endif

#define PSOLA_MAX_MARKS     512
#define PSOLA_MIN_F0        80
#define PSOLA_MAX_F0        600

/* ---- 数据结构 ---- */

typedef struct {
    int     sample_rate;
    int     source_f0_hz;           // 0=自动检测, 否则用指定值(如262=C4)

    /* 内部工作缓冲 */
    int16_t work[PSOLA_MAX_SRC_LEN];
    int     pitch_marks[PSOLA_MAX_MARKS];
    int     num_marks;

    /* 降噪参数 */
    float   gate_threshold;         // 噪声门阈值 (0.01~0.05)
    float   lp_alpha;               // 低通系数 (0.1~0.5)
    int     attack_samples;         // 起音采样数
    int     release_samples;        // 释放采样数
} psola_t;

/* ---- API ---- */

/** 初始化, sample_rate 通常 44100 或 48000 */
void psola_init(psola_t *p, int sample_rate);

/** 设置源音高 (0=自动检测) */
void psola_set_source_f0(psola_t *p, int f0_hz);

/** 设置降噪参数
 *  gate_thr: 噪声门阈值, 0.02 为典型值
 *  lp_alpha: 低通强度, 0.0=最强滤波, 1.0=不过滤, 0.3为典型值
 *  attack_ms / release_ms: 门限的起音/释放时间
 */
void psola_set_denoise(psola_t *p, float gate_thr, float lp_alpha,
                       int attack_ms, int release_ms);

/**
 * 核心合成: 变调 + 变时长
 *
 * @param src    源音频 (int16, 单声道)
 * @param src_len  源采样数
 * @param target_f0  目标基频 (Hz), 如 392=G4
 * @param target_dur_s  目标时长 (秒)
 * @param out    输出缓冲 (int16, 调用者分配)
 * @param out_len  [in] 输出缓冲容量, [out] 实际写入采样数
 * @return 0=成功, -1=参数错误
 */
int psola_synth(psola_t *p,
                const int16_t *src, int src_len,
                float target_f0, float target_dur_s,
                int16_t *out, int *out_len);

/**
 * 降噪后处理 (噪声门 + 低通), 原地操作
 *
 * @param buf   音频数据 (int16, 原地修改)
 * @param len   采样数
 */
void psola_denoise(psola_t *p, int16_t *buf, int len);

/* ---- 辅助 ---- */

/** 自相关法估计基频, 返回 Hz */
int psola_detect_f0(const int16_t *audio, int len, int sample_rate);

/** 简谱音名转频率: 1=C4, 2=D4, ..., 7=B4, 高八度+7 */
float psola_note_to_freq(int note_number, int octave);

#ifdef __cplusplus
}
#endif

#endif /* TD_PSOLA_H */
