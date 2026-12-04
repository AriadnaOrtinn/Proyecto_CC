#include <SoftwareSerial.h>

SoftwareSerial mySerial(10, 11); // RX, TX


void setup() {
   Serial.begin(9600);
   mySerial.begin(9600);
}

void loop() {
   Serial.println("Enviando PING");
   mySerial.println("PING");
   delay(2000);
}
