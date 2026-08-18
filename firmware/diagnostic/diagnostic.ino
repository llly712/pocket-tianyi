// Pocket Tianyi - Hardware Diagnostic
// Minimal sketch to test I2C (GT911) and SPI (SD card)

#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <SD.h>

#define I2C0_SDA 4
#define I2C0_SCL 5
#define I2C1_SDA 6
#define I2C1_SCL 7
#define SD_CS    20
#define TFT_RST  21
#define TFT_BL   47
#define LED_PIN  40

void setup() {
    Serial.begin(115200);
    delay(500);
    Serial.println("=== HARDWARE DIAGNOSTIC ===");

    // ── Test I2C buses ──
    Serial.println("\n--- I2C Scan ---");
    Wire.begin(I2C0_SDA, I2C0_SCL, 100000);
    Wire1.begin(I2C1_SDA, I2C1_SCL, 100000);

    uint8_t addrs[] = {0x5D, 0x14};
    TwoWire *wires[2] = {&Wire, &Wire1};

    for (int b = 0; b < 2; b++) {
        Serial.printf("I2C%d (SDA=%d SCL=%d):\n", b,
                      b==0?I2C0_SDA:I2C1_SDA, b==0?I2C0_SCL:I2C1_SCL);
        for (int a = 0; a < 2; a++) {
            wires[b]->beginTransmission(addrs[a]);
            int r = wires[b]->endTransmission();
            Serial.printf("  0x%02X -> %s\n", addrs[a], r==0?"OK":"FAIL");
        }
    }

    // ── Test GPIOs ──
    Serial.println("\n--- GPIO Test ---");
    int testPins[] = {8,19,36,37,40,0,1,2,35,3,38};
    for (int p : testPins) {
        pinMode(p, INPUT_PULLUP);
        delay(1);
        int v = digitalRead(p);
        Serial.printf("  IO%d = %d (pullup)\n", p, v);
    }

    // ── Test SD card ──
    Serial.println("\n--- SD Card Test ---");
    pinMode(SD_CS, OUTPUT);
    digitalWrite(SD_CS, HIGH);
    delay(50);

    // Try multiple speeds
    uint32_t speeds[] = {400000, 1000000, 4000000, 20000000};
    for (uint32_t sp : speeds) {
        digitalWrite(SD_CS, HIGH);
        delay(10);
        Serial.printf("  SD.begin(CS=%d, speed=%d)... ", SD_CS, sp);
        if (SD.begin(SD_CS, SPI, sp)) {
            Serial.printf("OK! card=%d size=%llu\n",
                          SD.cardType(), SD.cardSize());
            File r = SD.open("/");
            if (r) {
                File f = r.openNextFile();
                int n = 0;
                while (f && n < 10) {
                    Serial.printf("    %s (%d)\n", f.name(), f.size());
                    f.close(); f = r.openNextFile(); n++;
                }
                r.close();
            }
            break;
        } else {
            Serial.println("FAIL");
        }
    }

    // ── Test SPI pins ──
    Serial.println("\n--- SPI Pin Test ---");
    int spiPins[] = {11,12,13,9,10,20};
    for (int p : spiPins) {
        pinMode(p, INPUT_PULLUP);
        int v = digitalRead(p);
        Serial.printf("  IO%d = %d\n", p, v);
    }

    Serial.println("\n=== DIAGNOSTIC DONE ===");
}

void loop() {
    delay(1000);
}
