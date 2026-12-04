// ==========================================
// SECCIÓN 1: CONFIGURACIÓN Y LIBRERÍAS (GCS)
// ==========================================
#include <SoftwareSerial.h>
SoftwareSerial mySerial(10, 11);
#include <string.h>
#include <stdbool.h>

int led = 13;

unsigned long T_UltimoHeartbeat = 0;
const long T_MaxHeartbeat = 5000;
bool comunicacion = true;
String mensaje_comunicacion = "0:1";

unsigned long T_UltimoEncendidoLED = 0;
bool EncendidoLED = false;

// ==========================================
// SECCIÓN 2: SETUP DE LA GCS
// ==========================================
void setup(){
  Serial.begin(9600);
  mySerial.begin(9600);
  Serial.setTimeout(50);
  mySerial.setTimeout(50);
  pinMode(led, OUTPUT);
}

// ==========================================
// SECCIÓN 3: BUCLE PRINCIPAL DE LA GCS
// ==========================================
void loop(){
  unsigned long T_Actual = millis();

  if((T_Actual - T_UltimoEncendidoLED >= 100) && (EncendidoLED == true)){
    digitalWrite(led, LOW);
    EncendidoLED = false;
  }

  if(mySerial.available()){
    String mensajeBruto = mySerial.readStringUntil('\n');
    mensajeBruto.trim();

    String cuerpo = "";
    if (verificarChecksum(mensajeBruto, cuerpo)) {
      int posicion = cuerpo.indexOf(":");
      int codigo = cuerpo.substring(0, posicion).toInt();
      
      if(codigo == 0){ 
        T_UltimoHeartbeat = T_Actual;
        if(comunicacion == false){
          comunicacion = true;
          mensaje_comunicacion = "0:1";
          Serial.println(mensaje_comunicacion);
        }
      }
      if(codigo == 1){ 
        Serial.println(cuerpo);
        digitalWrite(led, HIGH);
        T_UltimoEncendidoLED = T_Actual;
        EncendidoLED = true;
      }
      if(codigo == 2){ 
        Serial.println(cuerpo);
      }
      if(codigo == 3){ 
        Serial.println(cuerpo);
      }
      if(codigo == 4){ 
        Serial.println(cuerpo);
      }
      if(codigo == 5){ // Recibir posición orbital -> Código 5
        Serial.println(cuerpo);
      }
    }
  }

  if(Serial.available()){
    String comando = Serial.readStringUntil('\n');
    comando.trim();
    if(comando.length() > 0){
      enviarComandoConChecksum(comando);
    }
  }

  if(T_Actual - T_UltimoHeartbeat >= T_MaxHeartbeat){ 
    if(comunicacion == true){
      comunicacion = false;
      mensaje_comunicacion = "0:0";
      Serial.println(mensaje_comunicacion);
    }
  }
}

// ==========================================
// SECCIÓN 4: FUNCIONES DE CHECKSUM (AL FINAL)
// ==========================================
void enviarComandoConChecksum(String cuerpo){
   byte checksum = 0;
   for (unsigned int i = 0; i < cuerpo.length(); i++) {
      checksum += (byte)cuerpo[i];
   }
   mySerial.print(cuerpo);
   mySerial.print(":");
   mySerial.println(checksum);
}

bool verificarChecksum(String mensajeCompleto, String &cuerpoLimpio){
   int ultimaPos = mensajeCompleto.lastIndexOf(":");
   if (ultimaPos == -1) return false;

   cuerpoLimpio = mensajeCompleto.substring(0, ultimaPos);
   byte checksumRecibido = mensajeCompleto.substring(ultimaPos + 1).toInt();

   byte checksumCalculado = 0;
   for (unsigned int i = 0; i < cuerpoLimpio.length(); i++) {
      checksumCalculado += (byte)cuerpoLimpio[i];
   }

   return (checksumRecibido == checksumCalculado);
}