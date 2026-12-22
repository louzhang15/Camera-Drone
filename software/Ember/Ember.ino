#include <WiFi.h>
#include <WebServer.h>
#include <esp_camera.h>
#include <Adafruit_MLX90640.h>
#include "Learner.h"
#include "Page.h"

WebServer server(80);
Adafruit_MLX90640 mlx;
Learner model;
float frame[768], features[Learner::N];
uint32_t stamp, seq, lastTraining;
bool rgb, valid;
SemaphoreHandle_t lockFrame;

bool startCamera(){
  camera_config_t c={};
  c.pin_pwdn=c.pin_reset=-1;
  c.pin_xclk=10; c.pin_sccb_sda=40; c.pin_sccb_scl=39;
  c.pin_d0=15; c.pin_d1=17; c.pin_d2=18; c.pin_d3=16;
  c.pin_d4=14; c.pin_d5=12; c.pin_d6=11; c.pin_d7=48;
  c.pin_vsync=38; c.pin_href=47; c.pin_pclk=13;
  c.xclk_freq_hz=20000000;
  c.ledc_timer=LEDC_TIMER_0; c.ledc_channel=LEDC_CHANNEL_0;
  c.pixel_format=PIXFORMAT_JPEG; c.frame_size=FRAMESIZE_VGA;
  c.jpeg_quality=14; c.fb_count=2; c.fb_location=CAMERA_FB_IN_PSRAM;
  c.grab_mode=CAMERA_GRAB_LATEST;
  return psramFound() && esp_camera_init(&c)==ESP_OK;
}
void sample(void*){
  static float raw[768], x[Learner::N];
  for(;;){
    bool ok=mlx.getFrame(raw)==0 && Learner::extract(raw,x);
    xSemaphoreTake(lockFrame,portMAX_DELAY);
    valid=ok;
    if(ok){
      memcpy(frame,raw,sizeof frame); memcpy(features,x,sizeof features);
      stamp=millis(); seq++;
    }
    xSemaphoreGive(lockFrame);
    delay(20);
  }
}
void thermal(){
  static float copy[768];
  xSemaphoreTake(lockFrame,portMAX_DELAY);
  bool ok=valid && millis()-stamp<1500;
  unsigned id=seq;
  int label=ok?model.predict(features):-1;
  memcpy(copy,frame,sizeof copy);
  xSemaphoreGive(lockFrame);
  if(!ok) return server.send(503,"text/plain","Thermal unavailable");
  String s;
  s.reserve(6000);
  char header[112];
  snprintf(header,sizeof header,"{\"id\":%u,\"counts\":[%u,%u],\"label\":%d,\"t\":[",id,model.count[0],model.count[1],label);
  s+=header;
  for(int i=0;i<768;i++){ if(i) s+=','; s+=String(copy[i],1); }
  s+="]}";
  server.sendHeader("Cache-Control","no-store");
  server.send(200,"application/json",s);
}
void teach(){
  String k=server.arg("class");
  unsigned id=server.arg("id").toInt();
  xSemaphoreTake(lockFrame,portMAX_DELAY);
  bool ok=valid && id==seq && id!=lastTraining && millis()-stamp<1500 && (k=="0"||k=="1");
  if(ok){ model.train(k.toInt(),features); lastTraining=id; }
  xSemaphoreGive(lockFrame);
  server.send(ok?200:409,"text/plain",ok?"Learned":"Frame changed. Try again.");
}
void camera(){
  camera_fb_t *f=rgb?esp_camera_fb_get():nullptr;
  if(!f) return server.send(503,"text/plain","Camera unavailable");
  server.sendHeader("Cache-Control","no-store");
  server.send_P(200,"image/jpeg",(const char*)f->buf,f->len);
  esp_camera_fb_return(f);
}
// Input monitor only. No motor outputs, arming or flight-controller connection.
struct BenchInput { int yaw, lift, roll, pitch; };
QueueHandle_t inputs;
void monitorSticks(void*){
  BenchInput input{};
  bool held=false;
  for(;;){
    if(xQueueReceive(inputs,&input,held?pdMS_TO_TICKS(450):portMAX_DELAY)){
      held=input.yaw||input.lift||input.roll||input.pitch;
    }else{
      input={};
      held=false;
    }
    Serial.printf("BENCH yaw=%d lift=%d roll=%d pitch=%d\n",
                  input.yaw,input.lift,input.roll,input.pitch);
  }
}
void sticks(){
  BenchInput input{};
  int *axes[]={&input.yaw,&input.lift,&input.roll,&input.pitch};
  const char *names[]={"yaw","lift","roll","pitch"};
  for(int i=0;i<4;i++){
    String value=server.arg(names[i]);
    int n=value.toInt();
    if(n < -100 || n > 100 || String(n)!=value)
      return server.send(400,"text/plain","Invalid bench input");
    *axes[i]=n;
  }
  xQueueOverwrite(inputs,&input);
  server.send(200,"text/plain","Received");
}
void setup(){
  Serial.begin(115200);
  lockFrame=xSemaphoreCreateMutex();
  rgb=startCamera();
  if(Wire.begin(5,6,400000) && mlx.begin(0x33,&Wire)){
    mlx.setMode(MLX90640_CHESS);
    mlx.setResolution(MLX90640_ADC_18BIT);
    mlx.setRefreshRate(MLX90640_4_HZ);
    Wire.setClock(400000);
    xTaskCreate(sample,"thermal",16384,nullptr,1,nullptr);
  }
  WiFi.mode(WIFI_AP);
  char pass[17];
  snprintf(pass,sizeof pass,"%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());
  WiFi.softAP("Ember-Bench",pass);
  server.on("/",HTTP_GET,[]{ server.send_P(200,"text/html",PAGE); });
  server.on("/thermal",HTTP_GET,thermal);
  server.on("/teach",HTTP_POST,teach);
  server.on("/camera.jpg",HTTP_GET,camera);
  inputs=xQueueCreate(1,sizeof(BenchInput));
  if(inputs && xTaskCreate(monitorSticks,"sticks",4096,nullptr,2,nullptr)==pdPASS)
    server.on("/sticks",HTTP_POST,sticks);
  server.begin();
  for(;;){
    Serial.printf("Ember-Bench password %s  http://%s\n",pass,WiFi.softAPIP().toString().c_str());
    for(int i=0;i<2000;i++){server.handleClient(); delay(2);}
  }
}
void loop(){}

