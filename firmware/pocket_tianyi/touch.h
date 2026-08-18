/*
 * Pocket Tianyi - GT911 Touch Driver (Dual Panel)
 * Two 4.3" GT911 panels, each on separate I2C bus.
 * Reads touch points, maps to piano keys + PIT bend.
 */

#ifndef TOUCH_H
#define TOUCH_H

#include <Arduino.h>
#include "config.h"

#define TOUCH_MAX_POINTS     5

struct TouchPoint {
    uint8_t  id;
    uint16_t x;
    uint16_t y;
    uint16_t area;
    uint8_t  panel;     // 0 or 1
    bool     active;
};

struct KeyState {
    bool     pressed;
    bool     justPressed;
    bool     justReleased;
    int      midiNote;       // -1 if none
    float    pitBend;        // -1.0 to +1.0 (maps to cents)
    bool     inRibbon;       // touching ribbon slider
    float    ribbonVal;      // 0.0 - 1.0 ribbon position
};

void    touchInit();
void    touchScan();
int     touchGetPointCount();
const TouchPoint* touchGetPoints(int &count);
void    touchMapKeys(KeyState keys[KEYS_TOTAL]);
bool    touchAnyPressed();

#endif
