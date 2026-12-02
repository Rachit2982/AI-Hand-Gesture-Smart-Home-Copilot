#include <WiFi.h>
#include <WebServer.h>
#include <DHT.h>
#include <ESP32Servo.h>
const char* SSID="Rachit Saxena";
const char* PASSWORD="9548534044";
#define RGB_PIN 4
#define LIGHT_PIN 5
#define DHT_PIN 21
#define SERVO_PIN 18
#define IN1 16
#define IN2 17
DHT dht(DHT_PIN,DHT11);
Servo doorServo;
WebServer server(80);
bool light=false,fan=false,door=false,ac=false;
float temperature=NAN,humidity=NAN;
unsigned long lastRead=0,servoMoved=0;
const int CLOSED_ANGLE=60,OPEN_ANGLE=0;
void applyFan(){digitalWrite(IN2,LOW);digitalWrite(IN1,fan && millis()-servoMoved>=1000 ? HIGH:LOW);}
String statusJson(){
 String s="{\"light\":";s+=(light?"true":"false");s+=",\"fan\":";s+=(fan?"true":"false");s+=",\"door\":";s+=(door?"true":"false");s+=",\"ac\":";s+=(ac?"true":"false");s+=",\"temperature\":";s+=(isnan(temperature)?String("null"):String(temperature,1));s+=",\"humidity\":";s+=(isnan(humidity)?String("null"):String(humidity,1));s+="}";return s;
}
void reply(){server.send(200,"application/json",statusJson());}
void setDoor(bool open){if(door!=open){digitalWrite(IN1,LOW);door=open;servoMoved=millis();doorServo.write(open?OPEN_ANGLE:CLOSED_ANGLE);}}
void setup(){
 Serial.begin(115200);
 pinMode(RGB_PIN,OUTPUT);pinMode(LIGHT_PIN,OUTPUT);pinMode(IN1,OUTPUT);pinMode(IN2,OUTPUT);
 digitalWrite(RGB_PIN,LOW);digitalWrite(LIGHT_PIN,LOW);digitalWrite(IN1,LOW);digitalWrite(IN2,LOW);
 dht.begin();doorServo.setPeriodHertz(50);doorServo.attach(SERVO_PIN,1000,2000);doorServo.write(CLOSED_ANGLE);servoMoved=millis();
 WiFi.mode(WIFI_STA);WiFi.setAutoReconnect(true);WiFi.begin(SSID,PASSWORD);
 while(WiFi.status()!=WL_CONNECTED){delay(500);Serial.print(".");}
 Serial.println();Serial.println(WiFi.localIP());
 server.on("/status",HTTP_GET,reply);server.on("/sensors",HTTP_GET,reply);
 server.on("/light/on",HTTP_POST,[]{light=true;digitalWrite(LIGHT_PIN,HIGH);reply();});
 server.on("/light/off",HTTP_POST,[]{light=false;digitalWrite(LIGHT_PIN,LOW);reply();});
 server.on("/ac/on",HTTP_POST,[]{ac=true;digitalWrite(RGB_PIN,HIGH);reply();});
 server.on("/ac/off",HTTP_POST,[]{ac=false;digitalWrite(RGB_PIN,LOW);reply();});
 server.on("/fan/on",HTTP_POST,[]{fan=true;applyFan();reply();});
 server.on("/fan/off",HTTP_POST,[]{fan=false;applyFan();reply();});
 server.on("/door/open",HTTP_POST,[]{setDoor(true);reply();});
 server.on("/door/close",HTTP_POST,[]{setDoor(false);reply();});
 server.onNotFound([]{server.send(404,"application/json","{\"error\":\"Unknown endpoint\"}");});server.begin();
}
void loop(){server.handleClient();applyFan();if(millis()-lastRead>=2000){lastRead=millis();temperature=dht.readTemperature();humidity=dht.readHumidity();}}
