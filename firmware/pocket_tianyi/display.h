/*
 * Pocket Tianyi - Display Driver (ST7735 1.8" TFT)
 * Draws mode screens, status bar, lyric editor.
 */

#ifndef DISPLAY_H
#define DISPLAY_H

#include <Arduino.h>
#include "config.h"
#include "touch.h"
#include "pinyin_engine.h"

void    displayInit();
void    displayUpdate();
void    displayDrawPlayMode(KeyState keys[KEYS_TOTAL]);
void    displayDrawSettingsMode(int settingIdx, KeyState keys[KEYS_TOTAL]);
void    displayDrawSongMode(KeyState keys[KEYS_TOTAL]);
void    displayDrawWifiMode();
void    displayDrawLyricMode();
void    displayDrawStatusBar(DeviceMode mode, int octave, int bank);

// Direct TFT helpers
void    tftFill(uint16_t color);
void    tftPrint(int x, int y, int size, uint16_t color, const char *text);
void    tftDrawRect(int x, int y, int w, int h, uint16_t color);

#endif
