/*
 * Song Player v3 — .song format: pinyin,note_number,duration
 *   n=zhu,5,0.75  ni,5,0.75  sheng,6,1.0
 *   pinyin=拼音  note=简谱号(1=C4)  dur=时值比例
 */
#include "song_player.h"
#include "led.h"
#include <string.h>

SongGuide g_guide;

// 简谱→MIDI: 1=C4=60, 2=D4=62, ... 7=B4=71, 8=C5=72
static int jianpu_to_midi(int jp) {
    if (jp < 1) jp = 1;
    return 60 + jp - 1;
}

int songListFiles(char names[SONG_MAX_FILES][64], int maxFiles) {
    if (!SD.cardType()) return 0;
    File root = SD.open("/songs");
    if (!root) root = SD.open("/");
    if (!root) return 0;
    int count = 0;
    File entry = root.openNextFile();
    while (entry && count < maxFiles) {
        const char *fn = entry.name();
        int len = strlen(fn);
        if (len > 5 && strcasecmp(fn + len - 5, ".song") == 0) {
            strncpy(names[count], fn, 63); names[count][63] = '\0'; count++;
        }
        entry.close(); entry = root.openNextFile();
    }
    root.close(); return count;
}

bool songLoad(const char *filename, SongFile &out) {
    memset(&out, 0, sizeof(out));
    strncpy(out.filename, filename, 63); out.bpm = 120;
    File f = SD.open(filename, "r");
    if (!f) {
        char alt[64]; snprintf(alt, 64, "/songs/%s", filename);
        f = SD.open(alt, "r");
    }
    if (!f) return false;

    char line[256];
    while (f.available() && out.noteCount < SONG_MAX_NOTES) {
        int len = f.readBytesUntil('\n', line, sizeof(line)-1);
        if (len <= 0 && !f.available()) break;
        line[len] = '\0'; char *p = line;
        while (*p == ' ' || *p == '\r') p++;
        if (*p == '#' || *p == '\0') continue;
        if (strncmp(p, "t=", 2) == 0) { out.bpm = atoi(p+2); if (out.bpm<30) out.bpm=30; if (out.bpm>300) out.bpm=300; }
        else if (strncmp(p, "n=", 2) == 0) {
            char *tok = strtok(p+2, " \t");
            while (tok && out.noteCount < SONG_MAX_NOTES) {
                char *c1 = strchr(tok, ',');
                if (!c1) { tok = strtok(NULL, " \t"); continue; }
                *c1 = '\0'; char *c2 = strchr(c1+1, ',');
                const char *py = tok;
                int jp = atoi(c1+1); if (jp < 1) jp = 1;
                float durRatio = c2 ? atof(c2+1) : 0.75f; if (durRatio < 0.1f) durRatio = 0.5f;

                SongNote &n = out.notes[out.noteCount];
                strncpy(n.pinyin, py, SONG_MAX_PINYIN-1); n.pinyin[SONG_MAX_PINYIN-1] = '\0';
                n.midiNote = jianpu_to_midi(jp);
                n.durationMs = (int)(60000.0f * durRatio / out.bpm);
                out.noteCount++;
                tok = strtok(NULL, " \t");
            }
        }
    }
    f.close();
    return out.noteCount > 0;
}

void songFree(SongFile &sf) { memset(&sf, 0, sizeof(sf)); }

static SongFile *s_active = NULL;

// Tianyi blue #66CCFF → 102,204,255
#define LED_GUIDE_R 102
#define LED_GUIDE_G 204
#define LED_GUIDE_B 255
#define LED_WRONG_R 255
#define LED_WRONG_G 80
#define LED_WRONG_B 80

void songGuideStart(SongFile &sf) {
    memset(&g_guide, 0, sizeof(g_guide));
    s_active = &sf; g_guide.totalNotes = sf.noteCount;
    g_guide.state = GUIDE_WAITING; g_guide.waitStartTime = millis();
    ledClear();
    if (sf.noteCount > 0) {
        int keyIdx = sf.notes[0].midiNote - MIDI_BASE;
        if (keyIdx >= 0 && keyIdx < KEYS_TOTAL) {
            ledSetKey(keyIdx, LED_GUIDE_R, LED_GUIDE_G, LED_GUIDE_B);
            ledShow();
        }
    }
}

void songGuideStop() { g_guide.state = GUIDE_IDLE; s_active=NULL; ledClear(); ledShow(); }

void songGuideTick() {
    if (g_guide.state==GUIDE_IDLE || g_guide.state==GUIDE_FINISHED) return;
    uint32_t now=millis();
    if (g_guide.wrongPressed && now-g_guide.wrongTime>400) {
        g_guide.wrongPressed=false; ledClear();
        int midi=songGuideGetNoteMidi(); int k=midi-MIDI_BASE;
        if (k>=0 && k<KEYS_TOTAL) { ledSetKey(k,LED_GUIDE_R,LED_GUIDE_G,LED_GUIDE_B); ledShow(); }
    }
    if (g_guide.state==GUIDE_WAITING && now-g_guide.waitStartTime>5000) {
        g_guide.currentNoteIdx++;
        if (g_guide.currentNoteIdx>=g_guide.totalNotes) { g_guide.state=GUIDE_FINISHED; ledClear(); ledShow(); return; }
        g_guide.waitStartTime=now; ledClear();
        int midi=songGuideGetNoteMidi(); int k=midi-MIDI_BASE;
        if (k>=0 && k<KEYS_TOTAL) { ledSetKey(k,LED_GUIDE_R,LED_GUIDE_G,LED_GUIDE_B); ledShow(); }
    }
}

void songGuideKeyPress(int midiNote) {
    if (g_guide.state!=GUIDE_WAITING) return;
    if (!s_active || g_guide.currentNoteIdx>=s_active->noteCount) return;
    int expected=s_active->notes[g_guide.currentNoteIdx].midiNote;
    if (midiNote==expected) {
        g_guide.score++; g_guide.currentNoteIdx++;
        ledClear(); ledShow();
        if (g_guide.currentNoteIdx>=g_guide.totalNotes) { g_guide.state=GUIDE_FINISHED; return; }
        g_guide.state=GUIDE_WAITING; g_guide.waitStartTime=millis();
        int nk=s_active->notes[g_guide.currentNoteIdx].midiNote-MIDI_BASE;
        if (nk>=0 && nk<KEYS_TOTAL) { ledSetKey(nk,LED_GUIDE_R,LED_GUIDE_G,LED_GUIDE_B); ledShow(); }
    } else {
        g_guide.wrongPressed=true; g_guide.wrongKey=midiNote; g_guide.wrongTime=millis();
    }
}

int songGuideGetNoteMidi() {
    if (!s_active || g_guide.currentNoteIdx>=s_active->noteCount) return -1;
    return s_active->notes[g_guide.currentNoteIdx].midiNote;
}

const char* songGuideGetPinyin() {
    if (!s_active || g_guide.currentNoteIdx>=s_active->noteCount) return "";
    return s_active->notes[g_guide.currentNoteIdx].pinyin;
}

float songGuideProgress() {
    if (g_guide.totalNotes==0) return 0;
    return (float)g_guide.currentNoteIdx/(float)g_guide.totalNotes;
}

int songGuideGetDuration() {
    if (!s_active || g_guide.currentNoteIdx>=s_active->noteCount) return 500;
    return s_active->notes[g_guide.currentNoteIdx].durationMs;
}
