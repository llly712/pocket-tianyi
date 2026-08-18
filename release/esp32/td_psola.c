/**
 * td_psola.c — 轻量 TD-PSOLA 实现, 针对 ESP32-S3 优化
 *
 * 算法要点:
 *   1. 自相关 → 源基频周期
 *   2. 逐周期找正峰 → pitch marks
 *   3. 取 2*周期 Hann 窗帧
 *   4. 按目标周期间距叠加输出
 *   5. 噪声门 + 1极低通后处理
 */

#include "td_psola.h"
#include <string.h>
#include <stdlib.h>
#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846f
#endif

/* ---- 内部用 ---- */

static inline float f32_abs(float x) { return x < 0 ? -x : x; }
static inline int   i32_min(int a, int b) { return a < b ? a : b; }
static inline int   i32_max(int a, int b) { return a > b ? a : b; }
static inline int   i32_clamp(int x, int lo, int hi) { return x < lo ? lo : (x > hi ? hi : x); }
static inline float f32_clamp(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

/* 预计算的 Hann 窗表 (512 点, int16 定点 Q15) */
#define HANN_TABLE_SIZE 512
static int16_t g_hann_table[HANN_TABLE_SIZE];
static int g_hann_inited = 0;

static void hann_init(void) {
    if (g_hann_inited) return;
    for (int i = 0; i < HANN_TABLE_SIZE; i++) {
        float v = 0.5f - 0.5f * cosf(2.0f * M_PI * i / (HANN_TABLE_SIZE - 1));
        g_hann_table[i] = (int16_t)(v * 32767.0f);
    }
    g_hann_inited = 1;
}

/* 从表中查 Hann 窗值 [0, len) */
static inline int16_t hann_val(int idx, int len) {
    if (len <= 1) return 32767;
    int ti = idx * (HANN_TABLE_SIZE - 1) / (len - 1);
    if (ti < 0) ti = 0;
    if (ti >= HANN_TABLE_SIZE) ti = HANN_TABLE_SIZE - 1;
    return g_hann_table[ti];
}

/* ---- 基频检测 ---- */

int psola_detect_f0(const int16_t *audio, int len, int sample_rate) {
    if (len < 64) return 200;

    int min_lag = sample_rate / PSOLA_MAX_F0;
    int max_lag = sample_rate / PSOLA_MIN_F0;
    if (max_lag <= min_lag) return 200;

    // 只用前 20ms 做自相关
    int chunk_len = i32_min(len, sample_rate / 20);

    // 去均值
    int64_t sum = 0;
    for (int i = 0; i < chunk_len; i++) sum += audio[i];
    int16_t mean = (int16_t)(sum / chunk_len);

    // 计算自相关 (简化: 隔4个采样点, 定点累加)
    int best_lag = min_lag;
    int64_t best_corr = 0;

    int step = i32_max(1, (max_lag - min_lag) / 80);
    for (int lag = min_lag; lag <= max_lag; lag += step) {
        int64_t corr = 0;
        int limit = chunk_len - lag;
        if (limit <= 0) continue;
        for (int i = 0; i < limit; i += 4) {
            corr += (int32_t)(audio[i] - mean) * (int32_t)(audio[i + lag] - mean);
        }
        if (corr > best_corr) {
            best_corr = corr;
            best_lag = lag;
        }
    }

    return sample_rate / best_lag;
}

/* ---- 初始化 ---- */

void psola_init(psola_t *p, int sample_rate) {
    hann_init();
    memset(p, 0, sizeof(*p));
    p->sample_rate = sample_rate;
    p->source_f0_hz = 0;
    p->gate_threshold = 0.02f;
    p->lp_alpha = 0.3f;
    p->attack_samples = sample_rate * 5 / 1000;   // 5ms
    p->release_samples = sample_rate * 30 / 1000;  // 30ms
}

void psola_set_source_f0(psola_t *p, int f0_hz) {
    p->source_f0_hz = f0_hz;
}

void psola_set_denoise(psola_t *p, float gate_thr, float lp_alpha,
                       int attack_ms, int release_ms) {
    p->gate_threshold = gate_thr;
    p->lp_alpha = lp_alpha;
    p->attack_samples = p->sample_rate * attack_ms / 1000;
    p->release_samples = p->sample_rate * release_ms / 1000;
}

/* ---- 找 pitch marks ---- */

static int find_marks(psola_t *p, const int16_t *src, int src_len, int period) {
    int num = 0;
    p->pitch_marks[num++] = 0;
    int pos = period / 2;

    while (pos < src_len - period && num < PSOLA_MAX_MARKS - 2) {
        int left = i32_max(0, pos - period / 3);
        int right = i32_min(src_len, pos + period / 3);
        if (right <= left + 1) { pos += period; continue; }

        // 找正的最大值
        int16_t max_val = 0;
        int max_idx = left;
        for (int i = left; i < right; i++) {
            if (src[i] > max_val) {
                max_val = src[i];
                max_idx = i;
            }
        }
        if (max_val <= 0) {
            // 全负，找最小值（最深谷）
            int16_t min_val = 32767;
            int min_idx = left;
            for (int i = left; i < right; i++) {
                if (src[i] < min_val) { min_val = src[i]; min_idx = i; }
            }
            max_idx = min_idx;
        }

        p->pitch_marks[num++] = max_idx;
        pos = max_idx + period;
    }

    p->pitch_marks[num++] = src_len - 1;
    p->num_marks = num;
    return num;
}

/* ---- 核心合成 ---- */

int psola_synth(psola_t *p,
                const int16_t *src, int src_len,
                float target_f0, float target_dur_s,
                int16_t *out, int *out_len) {
    if (!p || !src || !out || !out_len || src_len < 16 || target_f0 < PSOLA_MIN_F0) {
        return -1;
    }

    int sr = p->sample_rate;
    int src_f0 = (p->source_f0_hz > 0) ? p->source_f0_hz
                                       : psola_detect_f0(src, src_len, sr);

    int src_period = i32_max(4, sr / src_f0);
    int tgt_period = i32_max(4, (int)(sr / target_f0));
    int tgt_len = i32_min(*out_len, (int)(target_dur_s * sr));

    find_marks(p, src, src_len, src_period);
    int n_marks = p->num_marks;

    if (n_marks < 4 || tgt_len < tgt_period * 2) {
        // 退化: 线性插值拉伸
        int copy_len = i32_min(tgt_len, src_len);
        float step = (float)src_len / i32_max(1, tgt_len);
        for (int i = 0; i < copy_len; i++) {
            out[i] = src[(int)(i * step)];
        }
        for (int i = copy_len; i < tgt_len; i++) out[i] = 0;
        *out_len = tgt_len;
        return 0;
    }

    // 清空输出缓冲
    memset(out, 0, tgt_len * sizeof(int16_t));

    int win_half = src_period;
    int win_len = win_half * 2;
    int n_out = tgt_len / tgt_period;

    for (int oi = 0; oi < n_out; oi++) {
        int si = (n_marks > 1) ? (oi * (n_marks - 1) / (n_out - 1)) : 0;
        if (si >= n_marks) si = n_marks - 1;

        int center = p->pitch_marks[si];
        int start = i32_max(0, center - win_half);
        int end = i32_min(src_len, center + win_half);
        int seg_len = end - start;
        if (seg_len < 8) continue;

        // RMS
        int64_t sq = 0;
        for (int j = 0; j < seg_len; j++) sq += (int32_t)src[start + j] * src[start + j];
        float rms = sqrtf((float)sq / seg_len);
        float scale = (rms > 100.0f) ? 0.5f / rms : 1.0f;

        int out_center = oi * tgt_period + tgt_period / 2;
        int out_start = i32_max(0, out_center - win_half);
        int put_len = i32_min(seg_len, tgt_len - out_start);
        if (put_len <= 0) continue;

        for (int j = 0; j < put_len; j++) {
            float sv = src[start + j] * scale;
            float w = hann_val(j, seg_len) / 32767.0f;
            float ov = out[out_start + j];
            out[out_start + j] = (int16_t)i32_clamp((int)(ov + sv * w), -32768, 32767);
        }
    }

    // 全局归一化
    int16_t peak = 0;
    for (int i = 0; i < tgt_len; i++) {
        int16_t absv = out[i] < 0 ? (int16_t)(-out[i]) : out[i];
        if (absv > peak) peak = absv;
    }
    if (peak > 0) {
        float pg = 31100.0f / peak; // ~0.95 * 32767
        for (int i = 0; i < tgt_len; i++) {
            out[i] = (int16_t)(out[i] * pg);
        }
    }

    *out_len = tgt_len;
    return 0;
}

/* ---- 降噪 ---- */

void psola_denoise(psola_t *p, int16_t *buf, int len) {
    if (!p || !buf || len < 1) return;

    float lp_state = 0.0f;
    float env = 0.0f;
    float gate = p->gate_threshold;
    float alpha = p->lp_alpha;
    float att_coeff = 1.0f - expf(-1.0f / i32_max(1, p->attack_samples));
    float rel_coeff = 1.0f - expf(-1.0f / i32_max(1, p->release_samples));

    for (int i = 0; i < len; i++) {
        float x = buf[i] / 32768.0f;

        // 1极低通
        float lpf = alpha * x + (1.0f - alpha) * lp_state;
        lp_state = lpf;

        // 噪声门包络
        float absv = f32_abs(lpf);
        if (absv > env) {
            env = att_coeff * env + (1.0f - att_coeff) * absv;
        } else {
            env = rel_coeff * env + (1.0f - rel_coeff) * absv;
        }

        // 软膝增益
        float gain;
        if (env < gate * 0.5f) {
            gain = 0.0f;
        } else if (env < gate) {
            gain = (env - gate * 0.5f) / (gate * 0.5f);
        } else {
            gain = 1.0f;
        }

        float y = lpf * gain;
        buf[i] = (int16_t)i32_clamp((int)(y * 32767.0f), -32768, 32767);
    }
}

/* ---- 音高工具 ---- */

float psola_note_to_freq(int note_number, int octave) {
    // A4 = 440Hz = note 9 (1-indexed 简谱)
    // 1=C, 2=D, 3=E, 4=F, 5=G, 6=A, 7=B
    static const float base[7] = {
        261.63f, 293.66f, 329.63f, 349.23f, 392.00f, 440.00f, 493.88f
    };
    if (note_number < 1 || note_number > 7) return 440.0f;
    return base[note_number - 1] * (1 << (octave - 4));
}
