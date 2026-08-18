/*
 * Pocket Tianyi - WS2812B LED Array Driver
 * 24 LEDs (one per key), single GPIO8 data line.
 */

#ifndef LED_H
#define LED_H

#include <Arduino.h>
#include "config.h"

#define LED_PIN        40
#define LED_COUNT      22

void ledInit();
void ledSet(int idx, uint8_t r, uint8_t g, uint8_t b);
void ledSetAll(uint8_t r, uint8_t g, uint8_t b);
void ledClear();
void ledShow();
void ledSetKey(int keyIdx, uint8_t r, uint8_t g, uint8_t b);
void ledBlinkKey(int keyIdx, int times, int onMs, int offMs);

// Calibration: map key index → LED index
void ledLoadCalibration();
void ledSaveCalibration();
void ledSetCalibration(int keyIdx, int ledIdx);  // -1 = clear
int  ledCalibrateStep(int step);  // returns LED idx for this step, -1=done
void ledResetCalibration();

#endif
