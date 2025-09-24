#include <Arduino_HTS221.h>

const int BintLED= 24;
const int GintLED= 23;
const int RintLED= 22;

const int BextLED= 7;
const int GextLED= 8;
const int RextLED= 9;

int RLED, BLED, GLED;

char data='1';

float LOWER_BOUND=29.5;
float UPPER_BOUND=29.7;

void setup() {
  Serial.begin(9600);
  while(!Serial)

  pinMode(BLED, OUTPUT);
  pinMode(GLED, OUTPUT);
  pinMode(RLED, OUTPUT);

  if(!HTS.begin())
  {
    Serial.println("Failed sensor");
    while(1);
  }
  RLED=RintLED;
  GLED=GintLED;
  BLED=BintLED;
}

void loop() {
  float temperature = HTS.readTemperature();

  Serial.print("Temperature = ");
  Serial.print(temperature);
  Serial.println(" C");

  if(Serial.available()>0){
    data =Serial.read();
    if(data=='1'){
      digitalWrite(RLED,HIGH);
      digitalWrite(GLED,HIGH);
      digitalWrite(BLED,HIGH);
      RLED=RintLED;
      GLED=GintLED;
      BLED=BintLED;
    }
    else if(data=='0'){
      digitalWrite(RLED,HIGH);
      digitalWrite(GLED,HIGH);
      digitalWrite(BLED,HIGH);
      RLED=RextLED;
      GLED=GextLED;
      BLED=BextLED;
    }
  }

  if(temperature>UPPER_BOUND) {
    digitalWrite(RLED,LOW);
    digitalWrite(GLED,HIGH);
    digitalWrite(BLED,HIGH);
  }
  if(temperature<=UPPER_BOUND && temperature>=LOWER_BOUND) {
    digitalWrite(RLED,HIGH);
    digitalWrite(GLED,LOW);
    digitalWrite(BLED,HIGH);
  }
  if(temperature<LOWER_BOUND) {
    digitalWrite(RLED,HIGH);
    digitalWrite(GLED,HIGH);
    digitalWrite(BLED,LOW);
  }

  delay(1000);
}