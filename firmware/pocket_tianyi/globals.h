/*
 * globals.h — shared global variables
 * Defined in pocket_tianyi.ino, externed here for .cpp files
 */
#ifndef GLOBALS_H
#define GLOBALS_H

#include <Arduino.h>
#include "config.h"
#include "song_player.h"

extern float g_volume, g_brightness, g_batteryPct;
extern int   g_octave, g_bank, g_settingIdx, g_songCount, g_songSel, g_calibStep;
extern bool  g_charging;
extern DeviceMode g_mode;
extern char  g_songList[SONG_MAX_FILES][64];
extern SongFile g_song;
extern SongGuide g_guide;

#endif
