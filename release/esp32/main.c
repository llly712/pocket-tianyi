/**
 * esp32_main.c — ESP32-S3 生日歌示例
 *
 * 硬件需求:
 *   - ESP32-S3 (自带 I2S DAC 或外接 MAX98357)
 *   - 音源文件烧录到 Flash (用 spiffs/littlefs 或直接嵌入)
 *
 * 编译:
 *   idf.py set-target esp32s3
 *   idf.py build flash monitor
 */

#include "td_psola.h"
#include "esp_spiffs.h"
#include "driver/i2s_std.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <string.h>

/* ---- 音源存储 (Flash) ---- */
/* 实际使用时从 SPIFFS 读取; 这里演示用静态数组 */
extern const uint8_t voice_data_start[] asm("_binary_voicebank_bin_start");
extern const uint8_t voice_data_end[]   asm("_binary_voicebank_bin_end");

#define MAX_PHONEME_LEN  24000
#define MAX_OUT_LEN       48000
#define SAMPLE_RATE       44100

/* 声库条目 */
typedef struct {
    char     name[8];
    int      offset;   // 在 voice_data 中的偏移
    int      length;   // 采样数
} phoneme_t;

/* 生日歌词: (音素名, 简谱音高, 目标时长秒数) */
typedef struct {
    const char *phoneme;
    int   note;       // 1~7 简谱
    float duration;
} note_t;

static const note_t birthday_notes[] = {
    {"zhu",   5, 0.375f}, {"ni",    5, 0.375f}, {"sheng", 6, 0.5f},
    {"ri",    5, 0.5f},   {"kuai",  1, 0.5f},   {"le",    7, 0.75f},

    {"zhu",   5, 0.375f}, {"ni",    5, 0.375f}, {"sheng", 6, 0.5f},
    {"ri",    5, 0.5f},   {"kuai",  2, 0.5f},   {"le",    1, 0.75f},

    {"zhu",   5, 0.375f}, {"ni",    5, 0.375f}, {"sheng", 5, 0.5f},
    {"ri",    3, 0.5f},   {"kuai",  1, 0.5f},   {"le",    7, 0.5f},
    {"le",    6, 0.75f},

    {"zhu",   4, 0.375f}, {"ni",    4, 0.375f}, {"sheng", 3, 0.5f},
    {"ri",    1, 0.5f},   {"kuai",  2, 0.5f},   {"le",    1, 1.0f},
};

#define NUM_NOTES (sizeof(birthday_notes) / sizeof(birthday_notes[0]))


/* ---- 从 Flash 读取音素 ---- */

static int load_phoneme(const uint8_t *base, int base_len,
                        const char *name, int16_t *buf, int buf_cap) {
    // 简化: 线性搜索名字 (实际可用哈希表)
    // 存储格式: [4B name_len][name][4B sample_count][int16 samples...]
    int off = 0;
    while (off < base_len) {
        int nl = *(int*)(base + off); off += 4;
        char nm[8] = {0};
        for (int i = 0; i < nl && i < 7; i++) nm[i] = base[off + i];
        off += nl;
        int sl = *(int*)(base + off); off += 4;
        if (strcmp(nm, name) == 0) {
            int copy = sl < buf_cap ? sl : buf_cap;
            memcpy(buf, base + off, copy * 2);
            return copy;
        }
        off += sl * 2;
    }
    return 0;
}


/* ---- I2S 输出 ---- */

static i2s_chan_handle_t tx_handle;

static void i2s_init(void) {
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    i2s_new_channel(&chan_cfg, &tx_handle, NULL);

    i2s_std_config_t std_cfg = {
        .clk_cfg  = I2S_STD_CLK_DEFAULT_CONFIG(SAMPLE_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT,
                                                        I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = GPIO_NUM_4,   // BCK
            .ws   = GPIO_NUM_5,   // LRCK
            .dout = GPIO_NUM_6,   // DIN
            .din  = I2S_GPIO_UNUSED,
        },
    };
    i2s_channel_init_std_mode(tx_handle, &std_cfg);
    i2s_channel_enable(tx_handle);
}

static void i2s_write(const int16_t *data, int len) {
    size_t written;
    i2s_channel_write(tx_handle, data, len * 2, &written, portMAX_DELAY);
}


/* ---- 主任务 ---- */

void app_main(void) {
    i2s_init();

    // 初始化 PSOLA
    psola_t psola;
    psola_init(&psola, SAMPLE_RATE);
    psola_set_source_f0(&psola, 262);  // C4, XStudio 录音音高
    psola_set_denoise(&psola, 0.015f, 0.35f, 5, 30);

    int16_t src_buf[MAX_PHONEME_LEN];
    int16_t out_buf[MAX_OUT_LEN];

    int base_len = voice_data_end - voice_data_start;

    while (1) {
        // 逐音符合成 + 播放
        for (int i = 0; i < NUM_NOTES; i++) {
            int slen = load_phoneme(voice_data_start, base_len,
                                    birthday_notes[i].phoneme,
                                    src_buf, MAX_PHONEME_LEN);
            if (slen <= 0) continue;

            float f0 = psola_note_to_freq(birthday_notes[i].note, 4);
            int out_len = MAX_OUT_LEN;
            psola_synth(&psola, src_buf, slen, f0,
                        birthday_notes[i].duration,
                        out_buf, &out_len);

            psola_denoise(&psola, out_buf, out_len);

            i2s_write(out_buf, out_len);
        }

        // 循环间隔
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
}
