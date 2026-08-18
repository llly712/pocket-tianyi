/*
 * WiFi AP + HTTP upload server.
 * SSID: PocketTianyi_XXXX
 * Upload form at http://192.168.4.1
 */

#include "wifi_upload.h"
#include <WiFi.h>
#include <WebServer.h>
#include <SD.h>

static WebServer *s_server = NULL;
static bool s_active = false;

static const char *UPLOAD_HTML PROGMEM = R"rawliteral(
<!DOCTYPE html><html><head><meta charset="UTF-8">
<title>Pocket Tianyi - Upload</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{font-family:sans-serif;background:#1a1a2e;color:#eee;text-align:center;padding:20px}
h1{color:#00d4ff}
.box{border:3px dashed #555;border-radius:16px;padding:40px;margin:20px;background:#16213e}
.box.drag{border-color:#00d4ff;background:#1a3a5e}
input[type=file]{margin:10px}
button{background:#00d4ff;border:none;padding:12px 30px;border-radius:8px;font-size:16px;cursor:pointer}
#msg{margin-top:16px;font-size:14px}
ul{list-style:none;padding:0}
li{background:#16213e;margin:4px;padding:8px;border-radius:4px;font-size:12px}
</style></head><body>
<h1>Pocket Tianyi</h1>
<p>上传 .song 文件到 TF 卡</p>
<div class="box" id="drop">
  <p>拖拽文件到这里 或 点击选择</p>
  <input type="file" id="file" accept=".song" multiple>
</div>
<button onclick="upload()">上传</button>
<div id="msg"></div>
<h3>已上传歌曲</h3>
<ul id="list"></ul>
<script>
var drop=document.getElementById('drop');
drop.ondragover=function(e){e.preventDefault();drop.classList.add('drag')};
drop.ondragleave=function(){drop.classList.remove('drag')};
drop.ondrop=function(e){e.preventDefault();drop.classList.remove('drag');
  document.getElementById('file').files=e.dataTransfer.files};
function upload(){
  var files=document.getElementById('file').files;
  var msg=document.getElementById('msg');
  if(!files.length){msg.innerHTML='请选择文件';return}
  msg.innerHTML='上传中...';
  var fd=new FormData();
  for(var i=0;i<files.length;i++)fd.append('files',files[i]);
  fetch('/upload',{method:'POST',body:fd})
  .then(r=>r.text()).then(t=>{msg.innerHTML=t;loadList()}).catch(e=>{msg.innerHTML='错误: '+e});
}
function loadList(){
  fetch('/list').then(r=>r.json()).then(data=>{
    var html='';
    data.forEach(function(f){html+='<li>'+f+'</li>'});
    document.getElementById('list').innerHTML=html;
  });
}
loadList();
</script></body></html>
)rawliteral";

bool wifiUploadStart() {
    s_active = true;
    WiFi.softAP("PocketTianyi", NULL);
    delay(100);

    IPAddress ip = WiFi.softAPIP();
    Serial.printf("WiFi AP: %s\n", ip.toString().c_str());

    s_server = new WebServer(80);

    // Main page
    s_server->on("/", HTTP_GET, []() {
        s_server->send(200, "text/html; charset=utf-8", UPLOAD_HTML);
    });

    // File list JSON
    s_server->on("/list", HTTP_GET, []() {
        String json = "[";
        File root = SD.open("/");
        if (root) {
            bool first = true;
            File f = root.openNextFile();
            while (f) {
                String name = f.name();
                if (name.endsWith(".song")) {
                    if (!first) json += ",";
                    first = false;
                    json += "\"" + name + "\"";
                }
                f.close();
                f = root.openNextFile();
            }
            root.close();
        }
        json += "]";
        s_server->send(200, "application/json", json);
    });

    // Upload handler
    s_server->on("/upload", HTTP_POST, []() {
        s_server->send(200, "text/plain", "上传完成");
    }, []() {
        HTTPUpload &upload = s_server->upload();
        if (upload.status == UPLOAD_FILE_START) {
            String fn = "/" + upload.filename;
            if (!fn.endsWith(".song")) fn += ".song";
            Serial.printf("Upload: %s (%d bytes)\n", fn.c_str(), upload.totalSize);
            File f = SD.open(fn, "w");
            if (f) f.close();
        } else if (upload.status == UPLOAD_FILE_WRITE) {
            File f = SD.open("/" + upload.filename, "a");
            if (f) {
                f.write(upload.buf, upload.currentSize);
                f.close();
            }
        }
    });

    s_server->begin();
    Serial.println("Upload server ready: http://" + ip.toString());
    return true;
}

void wifiUploadStop() {
    if (s_server) {
        s_server->stop();
        delete s_server;
        s_server = NULL;
    }
    WiFi.softAPdisconnect(true);
    s_active = false;
}

void wifiUploadLoop() {
    if (s_server) s_server->handleClient();
}

bool wifiUploadActive() {
    return s_active;
}
