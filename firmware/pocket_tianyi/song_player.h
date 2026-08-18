#ifndef SONG_PLAYER_H
#define SONG_PLAYER_H
#include <Arduino.h>
#include <FS.h>
#include <SD.h>
#define SONG_MAX_NOTES 1024
#define SONG_MAX_PINYIN 16
#define SONG_MAX_FILES 64
#define SONG_MAX_FNAME 48

struct SongNote { char pinyin[SONG_MAX_PINYIN]; int midiNote; int durationMs; };
struct SongFile { char filename[64]; int bpm; SongNote notes[SONG_MAX_NOTES]; int noteCount; };
enum SongGuideState { GUIDE_IDLE=0, GUIDE_WAITING, GUIDE_PLAYING, GUIDE_FINISHED };
struct SongGuide { SongGuideState state; int currentNoteIdx, score, totalNotes; uint32_t noteStartTime, waitStartTime; bool wrongPressed; int wrongKey; uint32_t wrongTime; };
extern SongGuide g_guide;

int  songListFiles(char names[SONG_MAX_FILES][64], int maxFiles);
bool songLoad(const char *filename, SongFile &out);
void songFree(SongFile &sf);
void songGuideStart(SongFile &sf);
void songGuideStop();
void songGuideTick();
void songGuideKeyPress(int midiNote);
int  songGuideGetNoteMidi();
const char* songGuideGetPinyin();
float songGuideProgress();
int  songGuideGetDuration();
#endif
