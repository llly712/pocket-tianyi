/*
 * WS2812B driver via bit-banging on ESP32-S3 @ 240MHz.
 * No external library required.
 *
 * WS2812B timing:
 *   T0H=0.35us, T0L=0.8us  (code=0)
 *   T1H=0.70us, T1L=0.6us  (code=1)
 *   RESET >50us
 *
 * Uses inline assembly NOPs for precision timing.
 */

#include "led.h"
#include <Preferences.h>

static uint8_t s_leds[LED_COUNT * 3];   // GRB per LED
static int8_t  s_keyToLed[LED_COUNT];   // key index → LED index (-1=uncalibrated)

void ledInit() {
    memset(s_leds, 0, sizeof(s_leds));
    for (int i = 0; i < LED_COUNT; i++) s_keyToLed[i] = i;  // default identity
    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, LOW);
    ledLoadCalibration();
    ledShow();
}

void ledSet(int idx, uint8_t r, uint8_t g, uint8_t b) {
    if (idx < 0 || idx >= LED_COUNT) return;
    s_leds[idx * 3]     = g;    // WS2812B is GRB order
    s_leds[idx * 3 + 1] = r;
    s_leds[idx * 3 + 2] = b;
}

void ledSetAll(uint8_t r, uint8_t g, uint8_t b) {
    for (int i = 0; i < LED_COUNT; i++) ledSet(i, r, g, b);
}

void ledClear() {
    memset(s_leds, 0, sizeof(s_leds));
}

void ledSetKey(int keyIdx, uint8_t r, uint8_t g, uint8_t b) {
    if (keyIdx < 0 || keyIdx >= LED_COUNT) return;
    int ledIdx = s_keyToLed[keyIdx];
    if (ledIdx < 0 || ledIdx >= LED_COUNT) return;
    ledSet(ledIdx, r, g, b);
}

void ledBlinkKey(int keyIdx, int times, int onMs, int offMs) {
    if (keyIdx < 0 || keyIdx >= LED_COUNT) return;
    int ledIdx = s_keyToLed[keyIdx];
    if (ledIdx < 0 || ledIdx >= LED_COUNT) return;
    for (int t = 0; t < times; t++) {
        ledSet(ledIdx, 255, 255, 255); ledShow(); delay(onMs);
        ledSet(ledIdx, 0, 0, 0); ledShow(); delay(offMs);
    }
}

// ── Calibration stored in NVS ──
void ledLoadCalibration() {
    Preferences pref;
    if (pref.begin("tianyi_led", true)) {
        for (int i = 0; i < LED_COUNT; i++) {
            char key[8]; snprintf(key, 8, "k%d", i);
            s_keyToLed[i] = pref.getChar(key, (int8_t)i);
        }
        pref.end();
    }
}

void ledSaveCalibration() {
    Preferences pref;
    pref.begin("tianyi_led", false);
    for (int i = 0; i < LED_COUNT; i++) {
        char key[8]; snprintf(key, 8, "k%d", i);
        pref.putChar(key, (int8_t)s_keyToLed[i]);
    }
    pref.end();
}

void ledSetCalibration(int keyIdx, int ledIdx) {
    if (keyIdx < 0 || keyIdx >= LED_COUNT) return;
    s_keyToLed[keyIdx] = ledIdx;
}

void ledResetCalibration() {
    for (int i = 0; i < LED_COUNT; i++) s_keyToLed[i] = i;
}

int ledCalibrateStep(int step) {
    if (step < 0 || step >= LED_COUNT) return -1;
    ledClear();
    ledSet(step, 102, 204, 255);
    ledShow();
    return step;
}
void ledShow() {
    noInterrupts();
    uint8_t *p = s_leds;
    volatile uint32_t *set = (volatile uint32_t*)GPIO_OUT_W1TS_REG;
    volatile uint32_t *clr = (volatile uint32_t*)GPIO_OUT_W1TC_REG;
    uint32_t mask = 1 << LED_PIN;

    for (int i = 0; i < LED_COUNT * 3; i++) {
        uint8_t byte = *p++;
        for (int b = 7; b >= 0; b--) {
            if (byte & (1 << b)) {
                // Send 1: T1H ~700ns, T1L ~600ns
                *set = mask;
                asm volatile("nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;"
                             "nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;"
                             "nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;");
                *clr = mask;
                asm volatile("nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;"
                             "nop; nop;");
            } else {
                // Send 0: T0H ~350ns, T0L ~800ns
                *set = mask;
                asm volatile("nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;"
                             "nop;");
                *clr = mask;
                asm volatile("nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;"
                             "nop; nop; nop; nop; nop; nop; nop; nop; nop; nop;"
                             "nop; nop; nop; nop; nop; nop;");
            }
        }
    }
    interrupts();
    delayMicroseconds(60);
}

// ledSetKey, ledBlinkKey etc. defined above in calibration section
