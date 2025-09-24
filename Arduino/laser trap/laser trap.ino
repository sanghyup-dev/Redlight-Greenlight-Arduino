int cds2 = A1;
int cds = A0;
int LED = 12;

void setup() {
    Serial.begin(9600); // Serial 통신을 초기화 합니다.
    pinMode(cds,INPUT);
  pinMode(4, OUTPUT);
  pinMode(5, OUTPUT);
  digitalWrite(4, HIGH);
  digitalWrite(5, HIGH);
}

void loop() {
    cds = analogRead(A0); // A0로 받은 아날로그 값을 cds변수로 넘겨줍니다.
    Serial.print(cds);
    Serial.print(" ");
    cds2 = analogRead(A1);
    Serial.println(cds2);
    delay(100);
}