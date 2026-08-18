/*
 * Pocket Tianyi - Touch Driver v3
 * Both GT911 panels on I2C0 (GPIO4/5). 
 * RST sequence controls I2C address: INT=HIGH→0x5D, INT=LOW→0x14
 */
#include "touch.h"
#include <Wire.h>

#define GT911_TOUCH_INFO    0x814E
#define GT911_POINTS        0x814F
#define GT911_REFRESH_RATE  0x8056

static TouchPoint s_points[TOUCH_MAX_POINTS * 2];
static int s_total = 0;
static uint8_t s_addrs[2] = {0x5D, 0x14};

static bool gt911WriteReg(uint8_t addr, uint16_t reg, uint8_t val) {
    Wire.beginTransmission(addr);
    Wire.write(reg >> 8); Wire.write(reg & 0xFF); Wire.write(val);
    return Wire.endTransmission() == 0;
}
static bool gt911ReadReg(uint8_t addr, uint16_t reg, uint8_t *buf, uint8_t len) {
    Wire.beginTransmission(addr);
    Wire.write(reg >> 8); Wire.write(reg & 0xFF);
    if (Wire.endTransmission() != 0) return false;
    if (Wire.requestFrom(addr, len) != len) return false;
    for (int i=0;i<len;i++) buf[i]=Wire.read();
    return true;
}
static void gt911Clear(uint8_t addr) { gt911WriteReg(addr, GT911_TOUCH_INFO, 0x00); }

void touchInit() {
    Wire.begin(I2C0_SDA, I2C0_SCL, 400000);
    memset(s_points, 0, sizeof(s_points));
    s_addrs[0] = 0x5D; s_addrs[1] = 0x14;

    // INT pins as OUTPUT for address control during reset
    int intPins[2] = {TOUCH1_INT, TOUCH2_INT};
    for (int p = 0; p < 2; p++) {
        pinMode(intPins[p], OUTPUT);
        digitalWrite(intPins[p], (p == 0) ? HIGH : LOW);  // P1=HIGH(0x5D) P2=LOW(0x14)
    }

    // Release RST: P1 first, wait, then P2
    int rstPins[2] = {TOUCH1_RST, TOUCH2_RST};
    for (int p = 0; p < 2; p++) {
        pinMode(rstPins[p], OUTPUT);
        digitalWrite(rstPins[p], LOW);
    }
    delay(10);
    // Release panel 1 first (INT=HIGH → addr=0x5D)
    digitalWrite(rstPins[0], HIGH);
    delay(30);
    // Then panel 2 (INT=LOW → addr=0x14)  
    digitalWrite(rstPins[1], HIGH);
    delay(50);

    // Switch INT back to input pullup
    for (int p = 0; p < 2; p++) pinMode(intPins[p], INPUT_PULLUP);

    // Probe
    int found = 0;
    for (int retry = 0; retry < 3; retry++) {
        if (retry > 0) { Wire.setClock(100000); delay(200); }
        for (int p = 0; p < 2; p++) {
            if (gt911WriteReg(s_addrs[p], GT911_REFRESH_RATE, 0x0A)) {
                if (retry == 0) {
                    Serial.printf("GT911[%d] at 0x%02X OK\n", p, s_addrs[p]);
                }
                gt911Clear(s_addrs[p]); found++;
            }
        }
        if (found >= 1) break;
    }
    Wire.setClock(400000);
    if (found == 0) Serial.println("Touch: NO GT911 FOUND");
    else Serial.println("Touch: OK");
}

void touchScan() {
    s_total = 0;
    for (int p = 0; p < 2; p++) {
        uint8_t info = 0;
        if (!gt911ReadReg(s_addrs[p], GT911_TOUCH_INFO, &info, 1)) continue;
        int ptCount = info & 0x0F;
        if (!(info>>7) || ptCount==0 || ptCount>5) continue;

        uint8_t pts[5*8];
        if (!gt911ReadReg(s_addrs[p], GT911_POINTS, pts, ptCount*8)) continue;
        gt911Clear(s_addrs[p]);

        for (int i=0;i<ptCount && s_total<TOUCH_MAX_POINTS*2;i++) {
            uint8_t *t=&pts[i*8];
            s_points[s_total].id=t[0]; s_points[s_total].x=((uint16_t)t[1]<<8)|t[2];
            s_points[s_total].y=((uint16_t)t[3]<<8)|t[4]; s_points[s_total].area=((uint16_t)t[5]<<8)|t[6];
            s_points[s_total].panel=p; s_points[s_total].active=true; s_total++;
        }
    }
}

int touchGetPointCount() { return s_total; }
const TouchPoint* touchGetPoints(int &c) { c=s_total; return s_points; }
bool touchAnyPressed() { return s_total>0; }

// ─── Key mapping (unchanged) ───
static const uint8_t wn[2][7]={{57,59,60,62,64,65,67},{69,71,72,74,76,77,79}};
struct BK{int wa,wb;uint8_t m;};
static const BK bk[2][5]={{{0,1,58},{2,3,61},{3,4,63},{5,6,66},{-1,-1,0}},{{0,1,70},{2,3,73},{3,4,75},{5,6,78},{-1,-1,0}}};
static void mapKey(int p,uint16_t x,uint16_t y,int &mid,float &b){
    mid=-1;b=0;float kw=4096.0f/7.0f;int wk=(int)(x/kw);if(wk<0)wk=0;if(wk>6)wk=6;
    if(y<Y_KEY_TOP+1500)for(int i=0;i<5;i++){if(bk[p][i].wa<0)continue;float c=kw*(bk[p][i].wa+bk[p][i].wb)/2.0f;if(fabsf((float)x-c)<kw*0.25f){mid=bk[p][i].m;break;}}
    if(mid<0)mid=wn[p][wk];
    float yf=(float)(y-Y_KEY_TOP)/(Y_KEY_BOT-Y_KEY_TOP);if(yf<0)yf=0;if(yf>1)yf=1;b=(1.0f-yf)*2.0f-1.0f;
}
void touchMapKeys(KeyState keys[KEYS_TOTAL]) {
    for(int i=0;i<KEYS_TOTAL;i++){keys[i].pressed=false;keys[i].midiNote=i+MIDI_BASE;keys[i].pitBend=0;keys[i].inRibbon=false;keys[i].ribbonVal=0;}
    for(int i=0;i<s_total;i++){if(!s_points[i].active)continue;int mid;float pit;mapKey(s_points[i].panel,s_points[i].x,s_points[i].y,mid,pit);int k=mid-MIDI_BASE;if(k>=0&&k<KEYS_TOTAL&&!keys[k].pressed){keys[k].pressed=true;keys[k].pitBend=pit;keys[k].midiNote=mid;}}
}
