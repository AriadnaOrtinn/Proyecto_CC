#include <SoftwareSerial.h>

SoftwareSerial mySerial(10, 11); // RX, TX

void setup() {
   Serial.begin(9600);
   mySerial.begin(9600);
   Serial.println("Test Estacion de Tierra iniciado. Esperando PING...");
}

void loop() {
   if (mySerial.available()) {
      String mensaje = mySerial.readStringUntil('\n');
      mensaje.trim();
      Serial.println("PING recibido!");
   }
}