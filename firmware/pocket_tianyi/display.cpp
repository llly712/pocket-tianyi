/*
 * Pocket Tianyi - ST7735 Display UI v3
 * Landscape 160×128, Tianyi kaomoji, BMP sprites
 */
#include "display.h"
#include "config.h"
#include "song_player.h"
#include "globals.h"
#include <SPI.h>
#include <LittleFS.h>
#include <SD.h>

#define ST7735_SWRESET 0x01
#define ST7735_SLPOUT  0x11
#define ST7735_NORON   0x13
#define ST7735_INVOFF  0x20
#define ST7735_DISPON  0x29
#define ST7735_CASET   0x2A
#define ST7735_RASET   0x2B
#define ST7735_RAMWR   0x2C
#define ST7735_MADCTL  0x36
#define ST7735_COLMOD  0x3A
#define ST7735_FRMCTR1 0xB1
#define ST7735_INVCTR  0xB4
#define ST7735_PWCTR1  0xC0
#define ST7735_VMCTR1  0xC5
#define ST7735_GMCTRP1 0xE0
#define ST7735_GMCTRN1 0xE1

static SPISettings tftSPI(33000000,MSBFIRST,SPI_MODE0);
#define W 160
#define H 128

// Palette
#define C_BLACK 0x0000
#define C_WHITE 0xFFFF
#define C_BLUE  0x667F   // #66CCFF → RGB565
#define C_DARK  0x02D9
#define C_SKY   0xE6FE
#define C_GREY  0x39E7
#define C_YELLOW 0xFFE0
#define C_RED   0xF800
#define C_GREEN 0x07E0
#define C_ORANGE 0xFD20
#define C_GOLD  0xFE60
#define C_PINK  0xF8BF
#define C_LAVENDER 0xCDD6

// ─── Low-level SPI pin toggles ───
static inline void dcCmd()  { digitalWrite(TFT_DC, LOW); }
static inline void dcData() { digitalWrite(TFT_DC, HIGH); }
static inline void csLow()  { digitalWrite(TFT_CS, LOW); }
static inline void csHigh() { digitalWrite(TFT_CS, HIGH); }

// SPI: transaction managed at top-level draw functions
static void wCmd(uint8_t c)   { csLow();dcCmd();SPI.transfer(c);csHigh(); }
static void wData(uint8_t d)  { csLow();dcData();SPI.transfer(d);csHigh(); }
static void wData16(uint16_t d){csLow();dcData();SPI.transfer16(d);csHigh(); }
static void setWindow(uint16_t x0,uint16_t y0,uint16_t x1,uint16_t y1){
    wCmd(ST7735_CASET);wData16(x0+2);wData16(x1+2);
    wCmd(ST7735_RASET);wData16(y0+1);wData16(y1+1);wCmd(ST7735_RAMWR);
}

// ─── Draw ───
void tftFill(uint16_t c){setWindow(0,0,W-1,H-1);csLow();dcData();for(int i=0;i<W*H;i++)SPI.transfer16(c);csHigh();}
void tftDrawRect(int x,int y,int w,int h,uint16_t c){
    if(x<0||y<0||x+w>W||y+h>H)return;setWindow(x,y,x+w-1,y+h-1);
    csLow();dcData();for(int i=0;i<w*h;i++)SPI.transfer16(c);csHigh();}
void tftDrawHLine(int x,int y,int w,uint16_t c){tftDrawRect(x,y,w,1,c);}
void tftDrawFrame(int x,int y,int w,int h,uint16_t c){tftDrawHLine(x,y,w,c);tftDrawHLine(x,y+h-1,w,c);tftDrawRect(x,y,1,h,c);tftDrawRect(x+w-1,y,1,h,c);}

// ─── 5x7 font ───
static const uint8_t FNT[][5]={
    {0x00,0x00,0x00,0x00,0x00},{0x00,0x00,0x5F,0x00,0x00},{0x00,0x07,0x00,0x07,0x00},
    {0x14,0x7F,0x14,0x7F,0x14},{0x24,0x2A,0x7F,0x2A,0x12},{0x23,0x13,0x08,0x64,0x62},
    {0x36,0x49,0x55,0x22,0x50},{0x00,0x05,0x03,0x00,0x00},{0x00,0x1C,0x22,0x41,0x00},
    {0x00,0x41,0x22,0x1C,0x00},{0x08,0x2A,0x1C,0x2A,0x08},{0x08,0x08,0x3E,0x08,0x08},
    {0x00,0x50,0x30,0x00,0x00},{0x08,0x08,0x08,0x08,0x08},{0x00,0x60,0x60,0x00,0x00},
    {0x20,0x10,0x08,0x04,0x02},{0x3E,0x51,0x49,0x45,0x3E},{0x00,0x42,0x7F,0x40,0x00},
    {0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4B,0x31},{0x18,0x14,0x12,0x7F,0x10},
    {0x27,0x45,0x45,0x45,0x39},{0x3C,0x4A,0x49,0x49,0x30},{0x01,0x71,0x09,0x05,0x03},
    {0x36,0x49,0x49,0x49,0x36},{0x06,0x49,0x49,0x29,0x1E},{0x00,0x36,0x36,0x00,0x00},
    {0x00,0x56,0x36,0x00,0x00},{0x00,0x08,0x14,0x22,0x41},{0x14,0x14,0x14,0x14,0x14},
    {0x41,0x22,0x14,0x08,0x00},{0x02,0x01,0x51,0x09,0x06},{0x32,0x49,0x79,0x41,0x3E},
    {0x7E,0x11,0x11,0x11,0x7E},{0x7F,0x49,0x49,0x49,0x36},{0x3E,0x41,0x41,0x41,0x22},
    {0x7F,0x41,0x41,0x22,0x1C},{0x7F,0x49,0x49,0x49,0x41},{0x7F,0x09,0x09,0x01,0x01},
    {0x3E,0x41,0x41,0x51,0x32},{0x7F,0x08,0x08,0x08,0x7F},{0x00,0x41,0x7F,0x41,0x00},
    {0x20,0x40,0x41,0x3F,0x01},{0x7F,0x08,0x14,0x22,0x41},{0x7F,0x40,0x40,0x40,0x40},
    {0x7F,0x02,0x04,0x02,0x7F},{0x7F,0x04,0x08,0x10,0x7F},{0x3E,0x41,0x41,0x41,0x3E},
    {0x7F,0x09,0x09,0x09,0x06},{0x3E,0x41,0x51,0x21,0x5E},{0x7F,0x09,0x19,0x29,0x46},
    {0x46,0x49,0x49,0x49,0x31},{0x01,0x01,0x7F,0x01,0x01},{0x3F,0x40,0x40,0x40,0x3F},
    {0x1F,0x20,0x40,0x20,0x1F},{0x7F,0x20,0x18,0x20,0x7F},{0x63,0x14,0x08,0x14,0x63},
    {0x03,0x04,0x78,0x04,0x03},{0x61,0x51,0x49,0x45,0x43},{0x00,0x00,0x7F,0x41,0x41},
    {0x02,0x04,0x08,0x10,0x20},{0x41,0x41,0x7F,0x00,0x00},{0x04,0x02,0x01,0x02,0x04},
    {0x40,0x40,0x40,0x40,0x40},{0x00,0x01,0x02,0x04,0x00},{0x20,0x54,0x54,0x54,0x78},
    {0x7F,0x48,0x44,0x44,0x38},{0x38,0x44,0x44,0x44,0x20},{0x38,0x44,0x44,0x48,0x7F},
    {0x38,0x54,0x54,0x54,0x18},{0x08,0x7E,0x09,0x01,0x02},{0x08,0x14,0x54,0x54,0x3C},
    {0x7F,0x08,0x04,0x04,0x78},{0x00,0x44,0x7D,0x40,0x00},{0x20,0x40,0x44,0x3D,0x00},
    {0x00,0x7F,0x10,0x28,0x44},{0x00,0x41,0x7F,0x40,0x00},{0x7C,0x04,0x18,0x04,0x78},
    {0x7C,0x08,0x04,0x04,0x78},{0x38,0x44,0x44,0x44,0x38},{0x7C,0x14,0x14,0x14,0x08},
    {0x08,0x14,0x14,0x18,0x7C},{0x7C,0x08,0x04,0x04,0x08},{0x48,0x54,0x54,0x54,0x20},
    {0x04,0x3F,0x44,0x40,0x20},{0x3C,0x40,0x40,0x20,0x7C},{0x1C,0x20,0x40,0x20,0x1C},
    {0x3C,0x40,0x30,0x40,0x3C},{0x44,0x28,0x10,0x28,0x44},{0x0C,0x50,0x50,0x50,0x3C},
    {0x44,0x64,0x54,0x4C,0x44},
};
void tftPrint(int x,int y,int s,uint16_t c,const char*t){
    if(!t)return;
    while(*t){
        char ch=*t++;
        if(ch<32||ch>127)continue;
        const uint8_t*g=FNT[ch-32];
        for(int cp=0;cp<5;cp++){uint8_t b=g[cp];for(int r=0;r<7;r++)if(b&(1<<r))tftDrawRect(x+cp*s,y+r*s,s,s,c);}
        x+=6*s;
    }
}

// ─── BMP loader ───
static void drawBMP(int x,int y,const uint8_t*bmp,int len){
    if(!bmp||len<54)return;
    int w=*(int*)(bmp+18),h=*(int*)(bmp+22),off=*(int*)(bmp+10);
    if(w<=0||h<=0||w>W||h>H)return;
    int rs=((w*3+3)/4)*4;setWindow(x,y,x+w-1,y+h-1);csLow();dcData();
    for(int py=h-1;py>=0;py--){const uint8_t*r=bmp+off+py*rs;for(int px=0;px<w;px++){uint8_t b=r[px*3],g=r[px*3+1],rr=r[px*3+2];SPI.transfer16(((rr&0xF8)<<8)|((g&0xFC)<<3)|(b>>3));}}csHigh();
}
static bool showBMP(const char*fn,int x,int y){
    uint8_t*b=NULL;size_t sz=0;
    // Try SD card first
    if(SD.cardType()!=CARD_NONE){
        char p[64];snprintf(p,64,"/%s",fn);
        if(SD.exists(p)){
            File f=SD.open(p,"r");if(f){sz=f.size();b=(uint8_t*)malloc(sz);
                if(b){f.read(b,sz);f.close();drawBMP(x,y,b,sz);free(b);return true;}
                f.close();}
        }
    }
    // Fallback: LittleFS flash
    if(LittleFS.exists(fn)){
        File f=LittleFS.open(fn,"r");if(f){sz=f.size();b=(uint8_t*)malloc(sz);
            if(b){f.read(b,sz);f.close();drawBMP(x,y,b,sz);free(b);return true;}
            f.close();}
    }
    return false;
}

// ═══════════════════════════════════════════════════════════
void displayShowSplash(){
    tftFill(C_SKY);
    if(!showBMP("splash.bmp",0,5)){tftPrint(20,30,2,C_BLUE,"Pocket");tftPrint(50,50,2,C_BLUE,"Tianyi");}
    tftPrint(4,95,1,C_GOLD,"8:)  8:)  8:)  8:)  8:)");
    tftPrint(50,115,1,C_DARK,"(> ^ ^)>");
    delay(1500);
}

// ─── Status bar (top 14px) ───
void displayDrawStatusBar(DeviceMode mode,int octave,int bank){
    tftDrawRect(0,0,W,14,C_DARK);
    const char*mn[]={"PLAY","SONG","SET","LYR","WIFI"};
    tftPrint(2,1,1,(mode==MODE_PLAY)?C_BLUE:C_WHITE,mn[mode%5]);
    // Volume bar
    tftDrawFrame(50,2,24,9,C_GREY); tftDrawRect(51,3,(int)(g_volume*22),7,C_BLUE);
    // Battery
    int bp=(int)(g_batteryPct*100);uint16_t bc=(bp<20)?C_RED:(bp<50)?C_ORANGE:C_GREEN;
    tftDrawFrame(100,2,18,9,C_GREY);tftDrawRect(118,4,2,5,C_GREY);
    tftDrawRect(101,3,bp/8*7/10,7,bc);if(g_charging)tftPrint(120,1,1,C_GOLD,"+");
    // Kaomoji
    tftPrint(140,1,1,C_PINK,"8:)");
}

// ─── PLAY mode ───
void displayDrawPlayMode(KeyState keys[KEYS_TOTAL]){
    tftDrawRect(0,14,W,H-14,C_BLACK);
    int pk=-1;float pb=0;
    for(int i=0;i<KEYS_TOTAL;i++){if(keys[i].pressed){pk=keys[i].midiNote;pb=keys[i].pitBend;break;}}
    // Piano keyboard (bottom)
    int ky=H-48,kh=46,kw=W-10;
    tftDrawRect(5,ky,kw,kh,C_GREY);
    for(int o=0;o<2;o++)for(int wk=0;wk<7;wk++){
        int idx=o*12+(wk==0?0:wk==1?2:wk==2?4:wk==3?5:wk==4?7:wk==5?9:11);
        if(idx>=KEYS_TOTAL)continue;
        int wx=7+o*kw/2+wk*kw/14,kwo=kw/14-1;bool p=keys[idx].pressed;
        tftDrawRect(wx,ky+10,kwo,kh-10,p?C_GOLD:C_WHITE);
        if(!p)tftDrawFrame(wx,ky+10,kwo,kh-10,C_BLACK);
    }
    // Note + PIT
    if(pk>=0){
        const char*nn[]={"C","C#","D","D#","E","F","F#","G","G#","A","A#","B"};
        char note[8];snprintf(note,8,"%s%d",nn[pk%12],pk/12-1);
        tftPrint(20,22,2,C_BLUE,note);
        if(pb!=0){char b[12];snprintf(b,12,"%+.0fc 8:)",pb*100);tftPrint(20,50,1,C_PINK,b);}
    }else{
        tftPrint(25,30,1,C_GREY,"Press a key~ 8:)");
    }
}

// ─── SONG mode ───
void displayDrawSongMode(KeyState keys[KEYS_TOTAL]){
    tftDrawRect(0,14,W,H-14,C_BLACK);
    if(g_guide.state==GUIDE_IDLE){
        tftPrint(4,18,1,C_BLUE,"Songs 8:)");
        if(g_songCount==0){tftPrint(8,36,1,C_RED,"No .song files");tftPrint(8,50,1,C_GREY,"WIFI to upload~");}
        else{int s=g_songSel-2;if(s<0)s=0;for(int i=0;i<5&&s+i<g_songCount;i++){uint16_t col=(s+i==g_songSel)?C_BLUE:C_WHITE;tftPrint(4,36+i*16,1,col,g_songList[s+i]);}}
    }else if(g_guide.state==GUIDE_FINISHED){
        showBMP("tianyi_eat.bmp",48,16);
        tftPrint(8,102,1,C_GREEN,"Done! 8:)");
        char buf[32];snprintf(buf,32,"Score %d/%d",g_guide.score,g_guide.totalNotes);
        tftPrint(4,116,1,C_GOLD,buf);
    }else{
        const char*py=songGuideGetPinyin();tftPrint(4,18,2,C_BLUE,strlen(py)?py:"---");
        float prog=songGuideProgress();tftDrawFrame(4,42,W-8,12,C_GREY);tftDrawRect(5,43,(int)(prog*(W-10)),10,C_BLUE);
        char buf[16];snprintf(buf,16,"%d/%d",g_guide.currentNoteIdx,g_guide.totalNotes);tftPrint(4,60,1,C_WHITE,buf);
        tftPrint(120,60,1,C_PINK,"8:)");
    }
}

// ─── SETTINGS ───
void displayDrawSettingsMode(int settingIdx,KeyState keys[KEYS_TOTAL]){
    tftDrawRect(0,14,W,H-14,C_BLACK);
    const char*lb[]={"Vol","Oct","Bank","Bright","Calib"};
    float v[]={g_volume,(float)g_octave,(float)g_bank,g_brightness,0};
    float mn[]={0,-1,0,0,0},mx[]={1,2,15,1,0};
    if(settingIdx==4){
        tftPrint(4,18,1,C_BLUE,"Calibrate LED 8:)");
        if(g_calibStep>=0){char b[16];snprintf(b,16,"Step %d/22",g_calibStep+1);tftPrint(4,38,2,C_BLUE,b);tftPrint(4,70,1,C_WHITE,"Press key under blue");}
        else tftPrint(4,38,1,C_GREEN,"Done! Saved.");
        return;
    }
    for(int i=0;i<4;i++){
        float norm=(v[i]-mn[i])/(mx[i]-mn[i]);uint16_t col=(i==settingIdx)?C_BLUE:C_WHITE;
        tftPrint(4,22+i*24,1,col,lb[i]);
        tftDrawFrame(40,22+i*24+2,90,12,C_GREY);tftDrawRect(41,22+i*24+3,(int)(norm*88),10,col);
        char b[8];if(i==1)snprintf(b,8,"%+d",(int)v[i]);else snprintf(b,8,"%d%%",(int)(v[i]*100));
        tftPrint(134,22+i*24,1,col,b);
    }
}

// ─── WIFI ───
void displayDrawWifiMode(){
    tftDrawRect(0,14,W,H-14,C_BLACK);
    showBMP("tianyi_look.bmp",90,20);
    tftPrint(4,18,1,C_BLUE,"WiFi 8:)");
    tftPrint(4,34,1,C_WHITE,"SSID:");
    tftPrint(4,48,1,C_BLUE,"PocketTianyi");
    tftPrint(4,66,1,C_WHITE,"URL:");
    tftPrint(4,80,1,C_BLUE,"192.168.4.1");
    tftPrint(4,100,1,C_GREEN,"drop .song~");
    tftPrint(4,116,1,C_PINK,"(>^ ^)> 8:)");
}

void displayDrawLyricMode(){
    tftDrawRect(0,14,W,H-14,C_BLACK);
    tftPrint(4,20,1,C_BLUE,"Pinyin 8:)");
    tftPrint(4,50,1,C_GREY,"Keyboard typing");
    tftPrint(4,65,1,C_GREY,"for lyrics~");
}

// ─── Init ───
void displayInit(){
    pinMode(TFT_CS,OUTPUT);digitalWrite(TFT_CS,HIGH);
    pinMode(TFT_DC,OUTPUT);digitalWrite(TFT_DC,HIGH);
    pinMode(TFT_RST,OUTPUT);pinMode(TFT_BL,OUTPUT);
    SPI.begin(SPI_SCLK,SPI_MISO,SPI_MOSI);
    digitalWrite(TFT_RST,HIGH);delay(10);digitalWrite(TFT_RST,LOW);delay(10);digitalWrite(TFT_RST,HIGH);delay(120);
    wCmd(ST7735_SWRESET);delay(150);wCmd(ST7735_SLPOUT);delay(200);
    wCmd(ST7735_FRMCTR1);wData(0x01);wData(0x2C);wData(0x2D);
    wCmd(0xB2);wData(0x01);wData(0x2C);wData(0x2D);
    wCmd(0xB3);wData(0x01);wData(0x2C);wData(0x2D);
    wCmd(ST7735_INVCTR);wData(0x07);
    wCmd(ST7735_PWCTR1);wData(0xA2);wData(0x02);wData(0x84);
    wCmd(0xC1);wData(0xC5);wCmd(0xC2);wData(0x0A);wData(0x00);
    wCmd(0xC3);wData(0x8A);wData(0x2A);wCmd(0xC4);wData(0x8A);wData(0xEE);
    wCmd(ST7735_VMCTR1);wData(0x0E);wCmd(ST7735_INVOFF);
    wCmd(ST7735_MADCTL);wData(0xA8);
    wCmd(ST7735_COLMOD);wData(0x05);
    uint8_t gp[]={0x0F,0x1A,0x0F,0x18,0x2F,0x28,0x20,0x22,0x1F,0x1B,0x23,0x37,0x00,0x07,0x02,0x10};
    uint8_t gn[]={0x0F,0x1B,0x0F,0x17,0x33,0x2C,0x29,0x2E,0x30,0x30,0x39,0x3F,0x00,0x07,0x03,0x10};
    wCmd(ST7735_GMCTRP1);for(int i=0;i<16;i++)wData(gp[i]);
    wCmd(ST7735_GMCTRN1);for(int i=0;i<16;i++)wData(gn[i]);
    wCmd(ST7735_NORON);delay(10);wCmd(ST7735_DISPON);delay(100);
    pinMode(TFT_BL,OUTPUT);digitalWrite(TFT_BL,HIGH);
    displayShowSplash();
}
void displayUpdate(){}
