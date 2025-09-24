#include "pitches.h"
const int SPEAKER = 10;

int notes[] = {
NOTE_E3,NOTE_A3,NOTE_A3,NOTE_A3,NOTE_G3,
NOTE_A3,NOTE_A3,NOTE_E3,NOTE_E3,NOTE_G3
};

int times[] = {
  200,200,400,400,400,
  200,200,200,200,800
};

void setup() {
  

}

void loop() {
  for(int i=0;i<10;i++){
    tone(SPEAKER,notes[i],times[i]);
    delay(times[i]);
  }
  delay(3000);
}
