/*
 * Pocket Tianyi - Main Sketch
 * ESP32-S3 Dual-Core: Core0=Audio, Core1=UI+Touch
 * Arduino IDE
 */

#include <Arduino.h>
#include <driver/i2s.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <WiFi.h>
#include <math.h>
#include <SPI.h>
#include <SD.h>
#include <driver/gpio.h>

#include "config.h"
#include "globals.h"
#include "audio_engine.h"
#include "phoneme_db.h"
#include "touch.h"
#include "pinyin_engine.h"
#include "display.h"
#include "led.h"
#include "song_player.h"
#include "wifi_upload.h"

// ── Global State ──
DeviceMode g_mode = MODE_PLAY;
int g_octave = 0;
int g_bank = 0;
float g_volume = 0.5f;
float g_brightness = 0.7f;
float g_batteryPct = 1.0f;
bool  g_charging = false;
int g_settingIdx = 0;
int g_calibStep = -1;
SongFile g_song;
char g_songList[SONG_MAX_FILES][64];
int g_songCount = 0;
int g_songSel = 0;
static KeyState g_keys[KEYS_TOTAL];
static KeyState g_prevKeys[KEYS_TOTAL]; // Removed: nullptr (Arduino compatibility)

// ── I2S Init ──
static void i2sInit() {
    i2s_config_t cfg = {};
    cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
    cfg.sample_rate = SAMPLE_RATE;
    cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
    cfg.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;
    cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
    cfg.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
    cfg.dma_desc_num = AUDIO_DMA_COUNT;
    cfg.dma_frame_num = AUDIO_DMA_SIZE;
    cfg.use_apll = false;
    cfg.tx_desc_auto_clear = true;

    i2s_pin_config_t pins = {};
    pins.bck_io_num   = I2S_BCLK;
    pins.ws_io_num    = I2S_LRCLK;
    pins.data_out_num = I2S_DOUT;
    pins.data_in_num  = I2S_PIN_NO_CHANGE;

    i2s_driver_install(I2S_NUM_0, &cfg, 0, NULL);
    i2s_set_pin(I2S_NUM_0, &pins);
    i2s_zero_dma_buffer(I2S_NUM_0);

    pinMode(I2S_SD, OUTPUT);
    digitalWrite(I2S_SD, HIGH);  // MAX98357A SD = active
}

// ── Button Init ──
static void btnInit() {
    pinMode(BTN_OCT_UP,   INPUT_PULLUP);
    pinMode(BTN_OCT_DOWN, INPUT_PULLUP);
    pinMode(BTN_MODE,     INPUT_PULLUP);
}

// ── Audio Task (Core 0) ──
static void audioTask(void *param) {
    int16_t *buf = (int16_t*)malloc(AUDIO_BUF_SAMPLES * sizeof(int16_t));
    if (!buf) { vTaskDelete(NULL); return; }

    while (true) {
        int filled = 0;
        if (audioActive()) {
            filled = audioFillBuffer(buf, AUDIO_BUF_SAMPLES);
        }

        if (filled > 0) {
            size_t written;
            i2s_write(I2S_NUM_0, buf, filled * sizeof(int16_t), &written, portMAX_DELAY);
        } else {
            memset(buf, 0, AUDIO_BUF_SAMPLES * sizeof(int16_t));
            size_t written;
            i2s_write(I2S_NUM_0, buf, AUDIO_BUF_SAMPLES * sizeof(int16_t), &written, portMAX_DELAY);
        }
    }
}

// ── Process audio keys (PLAY + SONG mode) ──
static void processAudioKeys() {
    for (int i = 0; i < KEYS_TOTAL; i++) {
        if (g_keys[i].justPressed && !g_prevKeys[i].pressed) {
            int midi = g_keys[i].midiNote + g_octave * 12;

            if (g_mode == MODE_SONG && g_guide.state != GUIDE_IDLE) {
                // Get current note info BEFORE guide advances
                const char *py = songGuideGetPinyin();
                int durMs = songGuideGetDuration();
                songGuideKeyPress(midi);
                if (py && strlen(py) > 0) {
                    audioNoteOnPinyin(py, midi, 0.8f * g_volume, durMs / 1000.0f);
                }
            }

            // SONG mode with active guide: playback handled by songGuideKeyPress above
            // PLAY mode: use pre-rendered multi-sample "la" for best quality
            if (g_mode == MODE_PLAY) {
                audioNoteOnMulti(midi, 0.8f * g_volume);
            }
        } else if (g_keys[i].justReleased && g_prevKeys[i].pressed) {
            if (g_mode == MODE_PLAY) {
                audioNoteOff();
            }
        } else if (g_keys[i].pressed && g_prevKeys[i].pressed) {
            // Key held: update PIT bend via resampling
            audioSetBend(g_keys[i].pitBend * 100.0f);
        }
    }
}

// ── Process touch + LED bar in SETTINGS mode ──
static void processSettingsKeys() {
    int litIdx = -1;
    float curVal = 0;

    // Detect touch and adjust value (or calibrate)
    for (int i = 0; i < KEYS_TOTAL; i++) {
        if (!g_keys[i].justPressed) continue;
        float xNorm = (float)(g_keys[i].midiNote - MIDI_BASE) / (KEYS_TOTAL - 1);
        if (xNorm < 0) xNorm = 0; if (xNorm > 1) xNorm = 1;

        // Calibrate mode (settingIdx=4): map key press to lit LED
        if (g_settingIdx == 4) {
            if (g_calibStep >= 0 && g_calibStep < LED_COUNT) {
                int keyIdx = g_keys[i].midiNote - MIDI_BASE;
                ledSetCalibration(keyIdx, g_calibStep);
                g_calibStep++;
                if (g_calibStep >= LED_COUNT) {
                    ledSaveCalibration();
                    ledClear(); ledShow();
                    g_calibStep = -1;
                    Serial.println("Calibration saved!");
                } else {
                    ledCalibrateStep(g_calibStep);
                }
            }
            continue;  // don't process as normal slider
        }
        litIdx = i; curVal = xNorm;

        switch (g_settingIdx) {
            case 0: g_volume     = xNorm; break;
            case 1: g_octave     = (int)(xNorm * 3.99f) - 1; break;
            case 2: g_bank       = (int)(xNorm * 15.99f); break;
            case 3: g_brightness = xNorm;
                if (xNorm >= 0.95f) digitalWrite(TFT_BL, HIGH);
                else analogWrite(TFT_BL, (int)(xNorm * 255));
                break;
        }
    }

    // If no touch (calibrate mode shows LED directly, slider shows bar)
    if (g_settingIdx == 4) {
        if (g_calibStep < 0) g_calibStep = 0;
        ledCalibrateStep(g_calibStep);
        return;  // calibration handled in key press above
    }

    if (litIdx < 0) {
        switch (g_settingIdx) {
            case 0: curVal = g_volume;     break;
            case 1: curVal = (g_octave + 1) / 3.0f; break;
            case 2: curVal = g_bank / 15.0f;        break;
            case 3: curVal = g_brightness; break;
        }
    }

    // Draw LED bar
    ledClear();
    int barLen = (int)(curVal * (KEYS_TOTAL - 1));
    for (int i = 0; i <= barLen && i < KEYS_TOTAL; i++) {
        ledSetKey(i, 102, 204, 255);  // Tianyi blue #66CCFF
    }
    if (litIdx >= 0 && litIdx < KEYS_TOTAL) {
        ledSetKey(litIdx, 255, 255, 255);  // Touch point bright white
    }
    ledShow();
}

// ── Process touch keys for UI (non-audio modes) ──
static void processUIKeys() {
    for (int i = 0; i < KEYS_TOTAL; i++) {
        if (!g_keys[i].justPressed) continue;
        int keyIdx = g_keys[i].midiNote - MIDI_BASE;
        if (keyIdx < 0 || keyIdx >= KEYS_TOTAL) continue;

        if (g_mode == MODE_SETTINGS) {
            break;  // handled by processSettingsKeys
        }

        if (g_mode == MODE_LYRIC) {
            int semitone = keyIdx % 12;
            int oct = keyIdx / 12;
            // white key map
            int whiteMap[12] = {0, -1, 1, -1, 2, 3, -1, 4, -1, 5, -1, 6};
            int wk = whiteMap[semitone];
            if (wk >= 0) {
                pinyinTap(oct * 7 + wk);
            } else if (oct == 0) {
                if (semitone == 1) pinyinPrevStage();
                else if (semitone == 3) pinyinNextStage();
                else if (semitone == 6) pinyinConfirmSyllable();
                else if (semitone == 8) pinyinPlayRequest();
                else if (semitone == 10) pinyinBackspace();
            }
        }
    }
}

// ── Arduino Setup ──
void setup() {
    Serial.begin(115200);
    delay(500);
    Serial.println("Pocket Tianyi starting...");

    // Hardware init
    btnInit();      Serial.println("1/8 btn");
    touchInit();    Serial.println("2/8 touch");
    displayInit();  Serial.println("3/8 display");
    ledInit();      Serial.println("4/8 led");
    i2sInit();      Serial.println("5/8 i2s");
    phonemeInit();  Serial.println("6/8 sd");
    audioInit();    Serial.println("7/8 audio");
    pinyinInit();   Serial.println("8/8 pinyin");

    xTaskCreatePinnedToCore(audioTask,"audio",16384,NULL,10,NULL,0);
    memset(g_keys,0,sizeof(g_keys));
    memset(g_prevKeys,0,sizeof(g_prevKeys));
    Serial.println("Ready.");
}

// ── Arduino Loop (Core 1) ──
void loop() {
    uint32_t now = millis();

    // Touch scan (~200Hz)
    touchScan();
    touchMapKeys(g_keys);

    // Update justPressed/justReleased
    for (int i = 0; i < KEYS_TOTAL; i++) {
        g_keys[i].justPressed  = g_keys[i].pressed && !g_prevKeys[i].pressed;
        g_keys[i].justReleased = !g_keys[i].pressed && g_prevKeys[i].pressed;
    }

    // Process inputs
    processAudioKeys();
    processUIKeys();
    if (g_mode == MODE_SETTINGS) processSettingsKeys();

    // Physical buttons
    static uint32_t lastBtn = 0;
    static uint32_t btnDown[3] = {0};
    if (now - lastBtn > 100) {
        // OCT+ button
        if (digitalRead(BTN_OCT_UP) == LOW) {
            if (btnDown[0] == 0) btnDown[0] = now;
        } else if (btnDown[0] != 0) {
            if (g_mode == MODE_SETTINGS) {
                g_settingIdx = (g_settingIdx + 1) % 5;
            } else if (g_mode == MODE_SONG) {
                if (g_songCount > 0) g_songSel = (g_songSel + 1) % g_songCount;
            } else {
                g_octave++; if (g_octave > 2) g_octave = 2;
            }
            btnDown[0] = 0; lastBtn = now;
        }

        // OCT- button
        if (digitalRead(BTN_OCT_DOWN) == LOW) {
            if (btnDown[1] == 0) btnDown[1] = now;
        } else if (btnDown[1] != 0) {
            if (g_mode == MODE_SETTINGS) {
                g_settingIdx = (g_settingIdx + 4) % 5;
            } else if (g_mode == MODE_SONG) {
                if (g_songCount > 0) g_songSel = (g_songSel + g_songCount - 1) % g_songCount;
            } else {
                g_octave--; if (g_octave < -1) g_octave = -1;
            }
            btnDown[1] = 0; lastBtn = now;
        }

        // MODE button: cycle modes
        if (digitalRead(BTN_MODE) == LOW) {
            if (btnDown[2] == 0) btnDown[2] = now;
        } else if (btnDown[2] != 0) {
            uint32_t held = now - btnDown[2];
            if (held < 2000) {  // short press = mode cycle
                int next = (g_mode + 1) % MODE_COUNT;
                if (next == MODE_LYRIC) next = (next + 1) % MODE_COUNT;  // skip LYRIC
                if (next == MODE_WIFI) {
                    g_mode = MODE_WIFI;
                    songGuideStop();
                    wifiUploadStart();
                } else {
                    if (g_mode == MODE_WIFI) wifiUploadStop();
                    if (g_mode == MODE_SONG) songGuideStop();
                    if (g_mode == MODE_SETTINGS) { ledClear(); ledShow(); }
                    g_mode = (DeviceMode)next;
                    if (g_mode == MODE_SONG) {
                        g_songCount = songListFiles(g_songList, SONG_MAX_FILES);
                        g_songSel = 0;
                    }
                }
            }  // end short press
            btnDown[2] = 0; lastBtn = now;
        }
    }

    // Check if pinyin engine requested PLAY mode
    if (pinyinShouldPlay()) {
        pinyinAckPlay();
        g_mode = MODE_PLAY;
    }

    // Battery monitoring (every 2 seconds)
    static uint32_t lastBatt = 0;
    if (now - lastBatt > 2000) {
        // Read battery voltage via voltage divider (IO3)
        // 100k + 100k divider: ADC reads half of battery voltage
        int raw = analogRead(BAT_ADC_PIN);
        float batV = (float)raw / 4095.0f * 3.3f * 2.0f;  // *2 for divider
        // Map 3.3V(empty) ~ 4.2V(full) to 0~100%
        g_batteryPct = (batV - 3.3f) / 0.9f;
        if (g_batteryPct < 0) g_batteryPct = 0;
        if (g_batteryPct > 1) g_batteryPct = 1;

        // USB detection: IO38 reads VBUS through resistor
        pinMode(CHRG_STAT_PIN, INPUT_PULLDOWN);
        g_charging = (digitalRead(CHRG_STAT_PIN) == HIGH);
        lastBatt = now;
    }
    // Song guide tick + touch select
    if (g_mode == MODE_SONG) {
        if (g_guide.state == GUIDE_IDLE) {
            for (int i = 0; i < KEYS_TOTAL; i++) {
                if (g_keys[i].justPressed && g_songCount > 0) {
                    int sel = (g_keys[i].midiNote - MIDI_BASE) * g_songCount / KEYS_TOTAL;
                    if (sel >= 0 && sel < g_songCount) {
                        g_songSel = sel;
                        if (songLoad(g_songList[g_songSel], g_song)) {
                            songGuideStart(g_song);
                        }
                    }
                }
            }
        } else {
            songGuideTick();
        }
    }

    // WiFi mode
    if (g_mode == MODE_WIFI) {
        wifiUploadLoop();
    }

    // Display (only redraw on mode change to prevent flicker)
    static DeviceMode lastMode = (DeviceMode)(-1);
    static int lastOctave = -99, lastBank = -99, lastSetting = -99;
    static bool lastCharging = false;
    static float lastVol = -1, lastBat = -1;

    bool needsRedraw = (g_mode != lastMode || g_octave != lastOctave ||
                        g_bank != lastBank || g_settingIdx != lastSetting ||
                        fabsf(g_volume - lastVol) > 0.02f ||
                        fabsf(g_batteryPct - lastBat) > 0.05f);

    if (needsRedraw || touchAnyPressed() || g_guide.state != GUIDE_IDLE) {
        if (g_mode == MODE_PLAY) displayDrawPlayMode(g_keys);
        else if (g_mode == MODE_SONG) displayDrawSongMode(g_keys);
        else if (g_mode == MODE_SETTINGS) displayDrawSettingsMode(g_settingIdx, g_keys);
        else if (g_mode == MODE_WIFI) displayDrawWifiMode();
        else if (g_mode == MODE_LYRIC) displayDrawLyricMode();
        displayDrawStatusBar(g_mode, g_octave, g_bank);

        lastMode = g_mode; lastOctave = g_octave; lastBank = g_bank;
        lastSetting = g_settingIdx; lastVol = g_volume; lastBat = g_batteryPct;
    }

    // Save prev state
    memcpy(g_prevKeys, g_keys, sizeof(g_keys));

    delay(4);  // ~200Hz
}
