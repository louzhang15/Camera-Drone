// EmberK.ino - EMBER Revision K phone link for the Seeed XIAO ESP32S3 Sense.
//
// What it does:
//   1. Makes its own Wi-Fi network "EMBER-K". The password is printed on the USB serial port.
//   2. Port 80: iPhone page (/), status (/status), one JPEG (/capture),
//      model files from the microSD card (/models/...).
//   3. Port 81: MJPEG video (/stream).
//   4. Port 82: WebSocket (/ws) for sticks, arm, disarm, kill, flight mode, ping.
//   5. A 50 Hz task runs bridge.h: phone sticks go to the MicoAir743 as MAVLink RC overrides
//      (XIAO D6 -> RX1, XIAO D7 <- TX1, 115200 baud) and telemetry comes back for the page.
//
// Board: "XIAO_ESP32S3", PSRAM "OPI PSRAM", USB CDC On Boot "Enabled". Arduino-ESP32 core 3.x.
//   arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32S3:PSRAM=opi,CDCOnBoot=default software/EmberK
// On this board the option value "default" is Enabled and "cdc" is Disabled. With it Disabled,
// Serial is the UART on D6/D7 (the flight controller wires) and the password never shows on USB.
// Library: "MAVLink" by Oleg Kalachev, 2.0.36.
//
// Manual flight only. Tracking runs on the iPhone and never sends commands.
// The safety logic is in bridge.h (tested on the PC and in the ArduCopter simulator).
// This sketch compiles. It has never run on a board.

#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <SPI.h>
#include <SD.h>
#include "esp_camera.h"
#include "esp_http_server.h"
#include "lwip/sockets.h"
#include "bridge.h"
#include "page_html.h"   // generated from page.html by starter-mini/software/tools/embed_page.py

// ============================== SETTINGS ===========================================
static const char    *AP_SSID        = "EMBER-K";
static const char    *AP_PASSWORD    = "";       // empty: a random one is made once and kept
static const int      AP_CHANNEL     = 1;
static const float    TILT_SCALE     = 0.7f;     // full phone stick = 70% of ATC_ANGLE_MAX
static const float    YAW_SCALE      = 0.7f;     // full phone stick = 70% of PILOT_Y_RATE
static const float    ROLL_SIGN      = +1.0f;    // flip if roll is reversed (props-off test)
static const float    PITCH_SIGN     = -1.0f;    // stick forward lowers channel 2: nose down
static const float    YAW_SIGN       = +1.0f;
static const uint32_t FC_BAUD        = 115200;   // SERIAL1_BAUD 115
static const int      FC_TX_PIN      = 43;       // XIAO D6 -> flight controller RX1
static const int      FC_RX_PIN      = 44;       // XIAO D7 <- flight controller TX1
static const int      JPEG_QUALITY   = 12;       // 10 = better, 20 = smaller
static const uint32_t STREAM_MAX_FPS = 15;       // leaves radio time for the stick messages
static const int      CAM_VFLIP      = 0;        // 1 if the camera is mounted upside down
static const int      CAM_HMIRROR    = 0;
// ===================================================================================

// XIAO ESP32S3 Sense camera and microSD pins (fixed by the Sense expansion board)
#define XCLK_GPIO_NUM   10
#define SIOD_GPIO_NUM   40
#define SIOC_GPIO_NUM   39
#define Y9_GPIO_NUM     48
#define Y8_GPIO_NUM     11
#define Y7_GPIO_NUM     12
#define Y6_GPIO_NUM     14
#define Y5_GPIO_NUM     16
#define Y4_GPIO_NUM     18
#define Y3_GPIO_NUM     17
#define Y2_GPIO_NUM     15
#define VSYNC_GPIO_NUM  38
#define HREF_GPIO_NUM   47
#define PCLK_GPIO_NUM   13
#define SD_SCK_PIN       7
#define SD_MISO_PIN      8
#define SD_MOSI_PIN      9
#define SD_CS_PIN       21

static emberk::Bridge *bridge = nullptr;
static SemaphoreHandle_t bridge_lock;   // bridge task, WebSocket task and loop() share the bridge
static httpd_handle_t web_httpd = nullptr, stream_httpd = nullptr, ws_httpd = nullptr;
static volatile bool sd_ok = false, cam_ok = false;
static volatile framesize_t cur_frame = FRAMESIZE_QVGA;
static String ap_pass;
static String ws_origin;  // "http://192.168.4.1": the only page address /ws accepts

// ---------------------------------------------------------------- camera -----------

static bool camera_begin() {
  if (!psramFound()) return false;  // frame buffers need the PSRAM
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = Y2_GPIO_NUM;  c.pin_d1 = Y3_GPIO_NUM;  c.pin_d2 = Y4_GPIO_NUM;  c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM;  c.pin_d5 = Y7_GPIO_NUM;  c.pin_d6 = Y8_GPIO_NUM;  c.pin_d7 = Y9_GPIO_NUM;
  c.pin_xclk = XCLK_GPIO_NUM;
  c.pin_pclk = PCLK_GPIO_NUM;
  c.pin_vsync = VSYNC_GPIO_NUM;
  c.pin_href = HREF_GPIO_NUM;
  c.pin_sccb_sda = SIOD_GPIO_NUM;
  c.pin_sccb_scl = SIOC_GPIO_NUM;
  c.pin_pwdn = -1;
  c.pin_reset = -1;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_VGA;   // buffers sized for the largest frame allowed; start at QVGA below
  c.jpeg_quality = JPEG_QUALITY;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) {
    Serial.printf("camera init failed 0x%x\n", err);
    return false;
  }
  sensor_t *s = esp_camera_sensor_get();
  s->set_framesize(s, FRAMESIZE_QVGA);
  s->set_vflip(s, CAM_VFLIP);
  s->set_hmirror(s, CAM_HMIRROR);
  cur_frame = FRAMESIZE_QVGA;
  return true;
}

static const char *frame_name(framesize_t f) {
  switch (f) {
    case FRAMESIZE_QVGA: return "QVGA";
    case FRAMESIZE_HVGA: return "HVGA";
    case FRAMESIZE_VGA: return "VGA";
    default: return "?";
  }
}

static bool set_frame(const char *name) {
  framesize_t f;
  if (!strcmp(name, "QVGA")) f = FRAMESIZE_QVGA;
  else if (!strcmp(name, "HVGA")) f = FRAMESIZE_HVGA;
  else if (!strcmp(name, "VGA")) f = FRAMESIZE_VGA;
  else return false;
  sensor_t *s = cam_ok ? esp_camera_sensor_get() : nullptr;
  if (!s) return false;
  s->set_framesize(s, f);
  cur_frame = f;
  return true;
}

// ---------------------------------------------------------------- Wi-Fi ------------

// Anyone on this network can arm or stop the motors, so the password is random per board.
// Call after WiFi.mode(): the radio must be on for esp_random() to be truly random.
static String wifi_password() {
  if (strlen(AP_PASSWORD) >= 8) return AP_PASSWORD;
  Preferences prefs;
  prefs.begin("emberk", false);
  String pass = prefs.getString("pass", "");
  if (pass.length() != 12) {
    static const char letters[] = "abcdefghjkmnpqrstuvwxyz23456789";  // no 0 o 1 l i
    pass = "";
    for (int i = 0; i < 12; i++) pass += letters[esp_random() % (sizeof(letters) - 1)];
    prefs.putString("pass", pass);
  }
  prefs.end();
  return pass;
}

// ---------------------------------------------------------------- bridge task ------

static void bridge_task(void *) {
  static uint8_t out[emberk::Bridge::OUT_MAX];
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(20));
    xSemaphoreTake(bridge_lock, portMAX_DELAY);
    uint32_t now = millis();  // read under the lock: a stick stamped later than "now" would look 49 days old
    for (int i = 0; i < 1024 && Serial1.available(); i++) bridge->on_fc_byte((uint8_t)Serial1.read(), now);
    size_t n = bridge->tick(now, out);
    xSemaphoreGive(bridge_lock);
    if (n) Serial1.write(out, n);
  }
}

// ---------------------------------------------------------------- HTTP helpers -----

static esp_err_t page_handler(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html; charset=utf-8");
  httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
#if PAGE_HTML_GZIPPED
  httpd_resp_set_hdr(req, "Content-Encoding", "gzip");
#endif
  return httpd_resp_send(req, (const char *)PAGE_HTML, PAGE_HTML_LEN);
}

// The bridge's status plus this board's own fields.
static int status_json(char *buf, size_t n) {
  xSemaphoreTake(bridge_lock, portMAX_DELAY);
  int len = bridge->status_json(buf, n, millis());
  xSemaphoreGive(bridge_lock);
  if (len < 2 || (size_t)len >= n) return snprintf(buf, n, "{\"fc\":0}");
  len--;  // write over the closing brace
  len += snprintf(buf + len, n - len, ",\"sd\":%s,\"cam\":%s,\"res\":\"%s\",\"up\":%lu}",
                  sd_ok ? "true" : "false", cam_ok ? "true" : "false", frame_name(cur_frame),
                  (unsigned long)(millis() / 1000));
  return (size_t)len < n ? len : (int)n - 1;
}

static esp_err_t status_handler(httpd_req_t *req) {
  char buf[640];
  int len = status_json(buf, sizeof(buf));
  httpd_resp_set_type(req, "application/json");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, buf, len);
}

static esp_err_t capture_handler(httpd_req_t *req) {
  camera_fb_t *fb = cam_ok ? esp_camera_fb_get() : nullptr;
  if (!fb) return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "no frame");
  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  esp_err_t r = httpd_resp_send(req, (const char *)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return r;
}

static const char *mime_for(const char *path) {
  const char *dot = strrchr(path, '.');
  if (!dot) return "application/octet-stream";  // weight shards: group1-shard1of5
  if (!strcmp(dot, ".js")) return "application/javascript";
  if (!strcmp(dot, ".json")) return "application/json";
  return "application/octet-stream";
}

static char file_buf[8192];  // only the port-80 server task uses this

static esp_err_t sd_file_handler(httpd_req_t *req) {
  char path[200];
  const char *uri = req->uri;
  size_t ulen = strcspn(uri, "?#");
  if (!sd_ok) return httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "SD card not mounted");
  if (ulen + 4 >= sizeof(path) || strstr(uri, "..")) {
    return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "bad path");
  }
  snprintf(path, sizeof(path), "/sd%.*s", (int)ulen, uri);
  FILE *f = fopen(path, "rb");
  if (!f) return httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "file not on SD card");
  httpd_resp_set_type(req, mime_for(path));
  httpd_resp_set_hdr(req, "Cache-Control", "public, max-age=31536000, immutable");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  size_t n;
  esp_err_t r = ESP_OK;
  while ((n = fread(file_buf, 1, sizeof(file_buf), f)) > 0) {
    r = httpd_resp_send_chunk(req, file_buf, n);
    if (r != ESP_OK) break;
  }
  fclose(f);
  if (r == ESP_OK) r = httpd_resp_send_chunk(req, nullptr, 0);
  return r;
}

// ---------------------------------------------------------------- MJPEG stream -----

#define PART_BOUNDARY "emberkframe"
static const char *STREAM_TYPE = "multipart/x-mixed-replace;boundary=" PART_BOUNDARY;
static const char *STREAM_SEP = "\r\n--" PART_BOUNDARY "\r\n";
static const char *STREAM_PART = "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";

// shortcut: one video viewer at a time, this handler holds the port-81 server task;
// move to httpd async handlers if a second phone must also see video.
static esp_err_t stream_handler(httpd_req_t *req) {
  char part[64];
  if (!cam_ok) return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "camera not found");
  httpd_resp_set_type(req, STREAM_TYPE);
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  esp_err_t r = ESP_OK;
  const uint32_t gap_ms = 1000 / STREAM_MAX_FPS;
  uint32_t last_ms = millis() - gap_ms;
  while (r == ESP_OK) {
    uint32_t since = millis() - last_ms;
    if (since < gap_ms) vTaskDelay(pdMS_TO_TICKS(gap_ms - since));
    last_ms = millis();
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) { vTaskDelay(pdMS_TO_TICKS(10)); continue; }
    int hl = snprintf(part, sizeof(part), STREAM_PART, (unsigned)fb->len);
    r = httpd_resp_send_chunk(req, STREAM_SEP, strlen(STREAM_SEP));
    if (r == ESP_OK) r = httpd_resp_send_chunk(req, part, hl);
    if (r == ESP_OK) r = httpd_resp_send_chunk(req, (const char *)fb->buf, fb->len);
    esp_camera_fb_return(fb);
  }
  return r;
}

// ---------------------------------------------------------------- WebSocket --------

static esp_err_t ws_send_text(httpd_req_t *req, const char *s, size_t len) {
  httpd_ws_frame_t out = {};
  out.type = HTTPD_WS_TYPE_TEXT;
  out.payload = (uint8_t *)s;
  out.len = len;
  return httpd_ws_send_frame(req, &out);
}

static esp_err_t ws_handler(httpd_req_t *req) {
  if (req->method == HTTP_GET) {
    // Handshake. A browser sends the address of the page that opens the socket. A page from
    // any other site, open on a phone that has joined EMBER-K, could otherwise send KILL.
    // A program that is not a browser sends no Origin, or any Origin it likes: the Wi-Fi
    // password is what keeps those out.
    char origin[40];
    esp_err_t r = httpd_req_get_hdr_value_str(req, "Origin", origin, sizeof(origin));
    if (r != ESP_ERR_NOT_FOUND && (r != ESP_OK || ws_origin != origin)) return ESP_FAIL;  // closes the socket
    return ESP_OK;
  }
  httpd_ws_frame_t pkt = {};
  pkt.type = HTTPD_WS_TYPE_TEXT;
  esp_err_t r = httpd_ws_recv_frame(req, &pkt, 0);
  if (r != ESP_OK) return r;
  if (pkt.len == 0) return ESP_OK;
  // The payload of a frame we do not read would stay in the socket and corrupt the next
  // frame header, so an oversized frame closes this connection (the page reconnects).
  if (pkt.len > 95) return ESP_FAIL;
  uint8_t buf[96];
  pkt.payload = buf;
  r = httpd_ws_recv_frame(req, &pkt, pkt.len);
  if (r != ESP_OK) return r;
  if (pkt.type != HTTPD_WS_TYPE_TEXT) return ESP_OK;

  int fd = httpd_req_to_sockfd(req);
  emberk::Msg m = emberk::parse_msg((const char *)buf, pkt.len);
  char out[640];
  if (m.type == emberk::MsgType::BAD) return ESP_OK;
  if (m.type == emberk::MsgType::PING) {
    int n = snprintf(out, sizeof(out), "{\"pong\":%.0f}", m.num);
    return ws_send_text(req, out, n);
  }
  if (m.type == emberk::MsgType::RES) {
    // Refused while armed: the sensor change runs in this task and its duration is unmeasured.
    // Past 0.5 s it would starve the sticks and land the drone.
    xSemaphoreTake(bridge_lock, portMAX_DELAY);
    bool armed = bridge->armed();
    xSemaphoreGive(bridge_lock);
    bool ok = !armed && set_frame(m.res);
    int n = snprintf(out, sizeof(out), "{\"res\":\"%s\",\"ok\":%s}", frame_name(cur_frame), ok ? "true" : "false");
    return ws_send_text(req, out, n);
  }
  // The bridge decides who may fly: fd identifies the phone. A refusal shows up as "rej".
  xSemaphoreTake(bridge_lock, portMAX_DELAY);
  bridge->apply(m, millis(), fd);
  xSemaphoreGive(bridge_lock);
  // Status: every 6th stick message of each phone (5 Hz at 30 Hz sticks) and after every command.
  static uint8_t count[16];
  if (m.type == emberk::MsgType::STICKS) {
    uint8_t &c = count[fd & 15];
    if (++c < 6) return ESP_OK;
    c = 0;
  }
  int n = status_json(out, sizeof(out));
  return ws_send_text(req, out, n);
}

// One task serves both phones, and by default a read or write waits 5 s. A phone that stalls in
// the middle of a frame would hold up the pilot's sticks past the 0.5 s link timeout, so this
// server gives up on a stalled socket after 350 ms and closes it. The page reconnects.
static esp_err_t ws_open_fn(httpd_handle_t, int sockfd) {
  struct timeval tv = {0, 350000};
  setsockopt(sockfd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
  setsockopt(sockfd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv));
  return ESP_OK;
}

static void ws_close_fn(httpd_handle_t, int sockfd) {
  xSemaphoreTake(bridge_lock, portMAX_DELAY);
  bridge->forget(sockfd);  // a flying phone that drops its socket is a lost phone: Land
  xSemaphoreGive(bridge_lock);
  close(sockfd);
}

// ---------------------------------------------------------------- servers ----------

static httpd_handle_t start_server(uint16_t port, uint16_t ctrl_port, uint16_t max_socks, uint8_t prio,
                                   httpd_open_func_t open_fn, httpd_close_func_t close_fn, bool phones = false) {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  cfg.server_port = port;
  cfg.ctrl_port = ctrl_port;
  cfg.max_open_sockets = max_socks;
  cfg.max_uri_handlers = 8;
  // Ports 80 and 81: when the sockets are used up, a new connection closes the least recently
  // used one (Safari opens several). Port 82 never does that: with two pages sending sticks the
  // pick is close to random and would land a flying phone. There a third page waits, and TCP
  // keep-alive finds a socket whose phone has gone in 3 s (1 s idle, 2 probes 1 s apart).
  cfg.lru_purge_enable = !phones;
  cfg.keep_alive_enable = phones;
  cfg.keep_alive_idle = 1;
  cfg.keep_alive_interval = 1;
  cfg.keep_alive_count = 2;
  cfg.uri_match_fn = httpd_uri_match_wildcard;
  cfg.task_priority = prio;
  cfg.stack_size = 8192;
  cfg.open_fn = open_fn;
  cfg.close_fn = close_fn;
  httpd_handle_t h = nullptr;
  if (httpd_start(&h, &cfg) != ESP_OK) {
    Serial.printf("httpd on port %u failed\n", port);
    return nullptr;
  }
  return h;
}

static void add_uri(httpd_handle_t h, const char *uri, esp_err_t (*fn)(httpd_req_t *), bool ws = false) {
  httpd_uri_t u = {};
  u.uri = uri;
  u.method = HTTP_GET;
  u.handler = fn;
  u.user_ctx = nullptr;
  u.is_websocket = ws;
  httpd_register_uri_handler(h, &u);
}

static void start_servers() {
  // Socket budget (LWIP_MAX_SOCKETS = 16). Each server uses 3 of its own (listen, control,
  // message): 80 -> 3+3, 81 -> 1+3, 82 -> 2+3 = 15.
  web_httpd = start_server(80, 32768, 3, 5, nullptr, nullptr);
  if (web_httpd) {
    add_uri(web_httpd, "/", page_handler);
    add_uri(web_httpd, "/index.html", page_handler);
    add_uri(web_httpd, "/status", status_handler);
    add_uri(web_httpd, "/capture", capture_handler);
    add_uri(web_httpd, "/models/*", sd_file_handler);
  }
  stream_httpd = start_server(81, 32769, 1, 5, nullptr, nullptr);
  if (stream_httpd) add_uri(stream_httpd, "/stream", stream_handler);
  // The WebSocket has its own server at higher priority, so a model download or the video
  // never delays stick messages.
  ws_httpd = start_server(82, 32770, 2, 7, ws_open_fn, ws_close_fn, true);
  if (ws_httpd) add_uri(ws_httpd, "/ws", ws_handler, true);
}

// ---------------------------------------------------------------- setup / loop -----

void setup() {
  Serial.begin(115200);
  Serial.println("\nEmberK starting");

  emberk::Config cfg;
  cfg.tilt_scale = TILT_SCALE;
  cfg.yaw_scale = YAW_SCALE;
  cfg.roll_sign = ROLL_SIGN;
  cfg.pitch_sign = PITCH_SIGN;
  cfg.yaw_sign = YAW_SIGN;
  bridge = new emberk::Bridge(cfg);
  bridge_lock = xSemaphoreCreateMutex();

  // Flight controller link first: it must work even if the camera or the SD card fails.
  Serial1.setRxBufferSize(1024);  // 20 ms at 115200 baud is 230 bytes
  Serial1.setTxBufferSize(1024);  // a write never blocks the 50 Hz task
  Serial1.begin(FC_BAUD, SERIAL_8N1, FC_RX_PIN, FC_TX_PIN);
  xTaskCreatePinnedToCore(bridge_task, "bridge", 8192, nullptr, 10, nullptr, 1);

  cam_ok = camera_begin();
  SPI.begin(SD_SCK_PIN, SD_MISO_PIN, SD_MOSI_PIN, -1);
  sd_ok = SD.begin(SD_CS_PIN, SPI);  // mounted at /sd
  Serial.printf("camera: %s, SD card: %s\n", cam_ok ? "ok" : "not found",
                sd_ok ? "mounted" : "not found (tracking will be off)");

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  ap_pass = wifi_password();
  if (!WiFi.softAP(AP_SSID, ap_pass.c_str(), AP_CHANNEL, 0, 2)) Serial.println("Wi-Fi network failed to start");
  ws_origin = "http://" + WiFi.softAPIP().toString();
  start_servers();
}

void loop() {
  char buf[640];
  status_json(buf, sizeof(buf));
  Serial.printf("Wi-Fi \"%s\" password %s  http://%s\n%s\n", AP_SSID, ap_pass.c_str(),
                WiFi.softAPIP().toString().c_str(), buf);
  delay(5000);
}
