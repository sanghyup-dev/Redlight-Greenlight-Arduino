#include <CapacitiveSensor.h>

CapacitiveSensor   cs_8_9 = CapacitiveSensor(8,9);     // 8번이 송신핀, 9번이 수신핀 <1번 터치패드>
void setup() 
{
  Serial.begin(9600);
  pinMode(12,OUTPUT);
}

void loop() 
{
  long SEN1 = cs_8_9.capacitiveSensorRaw(250);    // 1번 터치패드 값 수신 <접촉시 55~60의 정수값 출력>
  Serial.println(SEN1);
  if(!SEN1){
    digitalWrite(12,HIGH);
  }
  else{
    digitalWrite(12,LOW);
  }

}