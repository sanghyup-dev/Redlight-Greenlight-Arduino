#include <CapacitiveSensor.h>
#include "pitches.h"
#include <Servo.h>

Servo servo;

int gamestart = 0;

int cds =A0;
int cds2 = A1;

unsigned long lastUpdate = 0;

const int SPEAKER = 6;

int notes[] = {
NOTE_E4,NOTE_A4,NOTE_A4,NOTE_A4,NOTE_G4,
NOTE_A4,NOTE_A4,NOTE_E4,NOTE_E4,NOTE_G4
};

int times[] = {
  200,200,400,400,400,
  200,200,200,200,800
};

int check = 0;

CapacitiveSensor   cs_8_9 = CapacitiveSensor(8,9);

const int ledPin = 12; 
int incomingByte;       

void setup() {
  Serial.begin(9600);
  pinMode(ledPin, OUTPUT);
  pinMode(10, INPUT_PULLUP);
  pinMode(4, OUTPUT);
  pinMode(5, OUTPUT);
  digitalWrite(4, HIGH);
  digitalWrite(5, HIGH);
  servo.attach(7);
  servo.write(179);
}

void loop() {
  int sensorVal = digitalRead(10);
  if(sensorVal == LOW) {
    gamestart = 1;
  }
  while(gamestart == 1){
  if(millis() - lastUpdate > 7000){
    servo.write(0);
    delay(500);
    lastUpdate = millis();
      digitalWrite(ledPin, LOW);
    for(int i=0;i<10;i++){
      tone(SPEAKER,notes[i],times[i]);
      delay(times[i]);
    }
    servo.write(152);
    delay(500);
    while (Serial.available() > 0) {
      int trash = Serial.read();
    }
  }

  long SEN1 = cs_8_9.capacitiveSensorRaw(250);//89->23
  if (check>1){
    SEN1++;
  }
  if(SEN1<500){
    gamestart = 0;
  }
  else{
    digitalWrite(ledPin,LOW);
  }
  check = SEN1;

  cds = analogRead(A0);
  if(cds<960){
      gamestart=0; 
      delay(300);
  }
  cds2 = analogRead(A1);
  if(cds2<900){
      gamestart=0; 
      delay(300);
  }

  if (Serial.available() > 0) {

    incomingByte = Serial.read();
    if (incomingByte == 'H') {
      gamestart = 0;
      delay(500);
    }
    if (incomingByte == 'L') {
      digitalWrite(ledPin, LOW);
    }
  }
  if(gamestart == 0){
    digitalWrite(ledPin, HIGH);
    tone(SPEAKER,4186,3000);
  }
  }
}

