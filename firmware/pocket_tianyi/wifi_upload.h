/*
 * Pocket Tianyi - WiFi .song Upload
 * Opens WiFi AP with captive portal for drag-and-drop .song upload.
 * Uploaded files saved to TF card root.
 */

#ifndef WIFI_UPLOAD_H
#define WIFI_UPLOAD_H

#include <Arduino.h>

// Start WiFi AP + HTTP upload server
// Returns true on success
bool wifiUploadStart();

// Stop server and free WiFi resources
void wifiUploadStop();

// Call in loop() to handle incoming requests
void wifiUploadLoop();

// Whether upload mode is active
bool wifiUploadActive();

#endif
