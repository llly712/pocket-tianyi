/*
 * Pocket Tianyi - Hardware Configuration
 * Arduino IDE Version
 * Target: ESP32-S3-WROOM-1
 */

#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// --- Audio ---
#define SAMPLE_RATE          48000
#define AUDIO_BUF_SAMPLES    1024
#define AUDIO_DMA_COUNT      4
#define AUDIO_DMA_SIZE       512

// --- I2S (MAX98357A) ---
#define I2S_BCLK             15
#define I2S_LRCLK            16
#define I2S_DOUT             17
#define I2S_SD               18

// --- SPI (shared: TFT + Flash + TF) ---
#define SPI_SCLK             12
#define SPI_MISO             13
#define SPI_MOSI             11
#define TFT_CS               10
#define TFT_DC               14
#define TFT_RST              21
#define TFT_BL               47
#define FLASH_CS             9
#define SD_CS                20
#define SD_CD                3     // card detect (optional)

// --- I2C (dual GT911 touch panels) ---
#define I2C0_SDA             4
#define I2C0_SCL             5
#define I2C1_SDA             6
#define I2C1_SCL             7
#define TOUCH1_INT           8
#define TOUCH1_RST           36
#define TOUCH2_INT           19
#define TOUCH2_RST           37
#define GT911_ADDR1          0x5D
#define GT911_ADDR2          0x14

// --- GPIO buttons ---
#define BTN_OCT_UP           35   // NOT IO0! IO0 is BOOT (download mode)
#define BTN_OCT_DOWN         1
#define BTN_MODE             2

// --- Battery & Charge ---
#define BAT_ADC_PIN          3      // IO3: 100k+100k voltage divider → battery+
#define CHRG_STAT_PIN        38     // IO38: VBUS detect via resistor (HIGH = USB plugged)

// --- Keyboard ---
#define MIDI_BASE            57       // A3 (lowest note: panel 0, key 0)
#define OCTAVES              2
#define KEYS_TOTAL           24       // enough for 22 physical keys (A3-G5)

// Touch zone thresholds (GT911 raw: 0-4095)
// Y regions per panel:
#define Y_RIBBON_TOP         0
#define Y_RIBBON_BOT         800      // ribbon controller zone
#define Y_KEY_TOP            800      // key area top (PIT max +bend)
#define Y_KEY_BOT            3800     // key area bottom (PIT max -bend)

// --- Pinyin input ---
#define LYRIC_BUF_MAX        256
#define TAP_TIMEOUT_MS       600

// --- Modes ---
enum DeviceMode {
    MODE_PLAY = 0,
    MODE_SONG,          // guided song playback with LED
    MODE_SETTINGS,
    MODE_LYRIC,
    MODE_WIFI,          // WiFi upload mode
    MODE_COUNT
};

#endif
