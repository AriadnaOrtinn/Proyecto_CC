// ==========================================
// SECCIÓN 1: CONFIGURACIÓN Y LIBRERÍAS (GCS)
// ==========================================
// Comunicación, envío y recepción de datos
#include <SoftwareSerial.h>
SoftwareSerial mySerial(10, 11);
#include <string.h>
#include <stdbool.h>

// Potenciómetro de control manual del servo
const int pinPotenciometro = A0;
bool modoManualPot = false;
int ultimoAnguloPotEnviado = -1;
unsigned long T_UltimoEnvioPot = 0;
const unsigned long IntervaloLecturaPot = 1000;

// Pines de los LEDS y del BUZZER
int ledWHITE = 7; // Recepción del heartbeat
int ledBLUE = 12; // Estado de la comunicación
int ledGREEN = 13; // Recepción de datos para la interfaz de parte del SAT
int ledYELLOW = 6; // Envío de órdenes al SAT 
int ledRED = 5; // Recepción de errores para la interfaz de parte del SAT
int BUZZ = 3;

// Variables heartbeat
unsigned long T_UltimoHeartbeat = 0;
const long T_MaxHeartbeat = 5000;
bool comunicacion = true;
String mensaje_comunicacion = "0:1";

// Variables de control de los LED y del BUZZER
unsigned long T_UltimoEncendidoLedGREEN = 0;
bool EncendidoLedGREEN = false;
unsigned long T_UltimoEncendidoLedWHITE = 0;
bool EncendidoLedWHITE = false;
unsigned long T_UltimoEncendidoLedYELLOW = 0;
bool EncendidoLedYELLOW = false;
unsigned long T_UltimoEncendidoLedRED = 0;
bool EncendidoLedRED = false;
unsigned long T_UltimoEncendidoBUZZ = 0;
bool EncendidoBUZZ = false;


// ==========================================
// SECCIÓN 2: SETUP DE LA GCS
// ==========================================
void setup(){
  // Envío y recepción de datos
  Serial.begin(9600);
  mySerial.begin(9600);
  Serial.setTimeout(50);
  mySerial.setTimeout(50);

  pinMode(pinPotenciometro, INPUT);

  // LEDs y buzzer
  pinMode(ledWHITE, OUTPUT);
  pinMode(ledBLUE, OUTPUT);
  pinMode(ledGREEN, OUTPUT);
  pinMode(ledYELLOW, OUTPUT);
  pinMode(ledRED, OUTPUT);
  pinMode(BUZZ, OUTPUT);

  digitalWrite(ledWHITE, LOW);
  digitalWrite(ledBLUE, LOW);
  digitalWrite(ledGREEN, LOW);
  digitalWrite(ledYELLOW, LOW);
  digitalWrite(ledRED, LOW);
  noTone(BUZZ);
}

// ==========================================
// SECCIÓN 3: BUCLE PRINCIPAL DE LA GCS
// ==========================================
void loop(){
  unsigned long T_Actual = millis(); // Mantengo el tiempo actual actualizado de manera constante

  // Control de LEDS (Apagados + LED azul) =================================================================================================================================================
  if((T_Actual - T_UltimoEncendidoLedGREEN >= 100) && (EncendidoLedGREEN == true)){
    digitalWrite(ledGREEN, LOW);
    EncendidoLedGREEN = false;
  }
  if((T_Actual - T_UltimoEncendidoLedWHITE >= 100) && (EncendidoLedWHITE == true)){
    digitalWrite(ledWHITE, LOW);
    EncendidoLedWHITE = false;
  }
  if((T_Actual - T_UltimoEncendidoLedYELLOW >= 100) && (EncendidoLedYELLOW == true)){
    digitalWrite(ledYELLOW, LOW);
    EncendidoLedYELLOW = false;
  }
  if((T_Actual - T_UltimoEncendidoLedRED >= 100) && (EncendidoLedRED == true)){
    digitalWrite(ledRED, LOW);
    EncendidoLedRED = false;
  }
  if((T_Actual - T_UltimoEncendidoBUZZ >= 200) && (EncendidoBUZZ == true)){
    noTone(BUZZ);
    EncendidoBUZZ = false;
  }
  if(comunicacion == true){
    digitalWrite(ledBLUE, HIGH);
  }
  if(comunicacion == false){
    digitalWrite(ledBLUE, LOW);
  }


  // ===== RECEPCIÓN DE DATOS DESDE EL SATÉLITE (BINARIO -> DECODIFICAR -> CHECKSUM -> EJECUTAR) =====
  if(mySerial.available()){
    String tramaBinaria = mySerial.readStringUntil('\n');
    tramaBinaria.trim();

    if(tramaBinaria.length() > 0){ // Ignoramos líneas vacías o solo con ruido de salto de línea
      String mensajeBruto = "";
      String cuerpo = "";
      if (decodificarBinario(tramaBinaria, mensajeBruto) && verificarChecksum(mensajeBruto, cuerpo)) { // Validamos integridad con checksum antes de procesar
        int posicion = cuerpo.indexOf(":");
        int codigo = (posicion == -1) ? cuerpo.toInt() : cuerpo.substring(0, posicion).toInt();
        
        if(codigo == 0){ // Recepción de heartbeat --> CODE 0
          T_UltimoHeartbeat = T_Actual;
          //=============================================================================================================================================================== LED BLANCO
          digitalWrite(ledWHITE, HIGH);
          T_UltimoEncendidoLedWHITE = T_Actual;
          EncendidoLedWHITE = true;

          if(comunicacion == false){ // Si habíamos perdido conexión, avisamos que se ha recuperado
            comunicacion = true;
            mensaje_comunicacion = "0:1";
            Serial.println(mensaje_comunicacion);
          }
        }
        if(codigo == 1){ // Recepción de temperatura y humedad --> CODE 1
          //=============================================================================================================================================================== LED VERDE
          digitalWrite(ledGREEN, HIGH);
          T_UltimoEncendidoLedGREEN = T_Actual;
          EncendidoLedGREEN = true;

          Serial.println(cuerpo);
        }
        if(codigo == 2){ // Recepción de error de lectura (DHT11 o Radar 2:R) --> CODE 2
          // ============================================================================================================================================================== LED ROJO
          digitalWrite(ledRED, HIGH);
          T_UltimoEncendidoLedRED = T_Actual;
          EncendidoLedRED = true;

          // ============================================================================================================================================================== BUZZER
          tone(BUZZ, 3000);
          T_UltimoEncendidoBUZZ = T_Actual;
          EncendidoBUZZ = true;

          Serial.println(cuerpo);
        }
        if(codigo == 3){ // Recepción de medias de temperatura y humedad --> CODE 3
          //=============================================================================================================================================================== LED VERDE
          digitalWrite(ledGREEN, HIGH);
          T_UltimoEncendidoLedGREEN = T_Actual;
          EncendidoLedGREEN = true;

          Serial.println(cuerpo);
        }
        if(codigo == 4){ // Recepción de ángulo y distancia del radar --> CODE 4
          //=============================================================================================================================================================== LED VERDE
          digitalWrite(ledGREEN, HIGH);
          T_UltimoEncendidoLedGREEN = T_Actual;
          EncendidoLedGREEN = true;

          Serial.println(cuerpo);
        }
        if(codigo == 5){ // Recepción de posición orbital 3D --> CODE 5
          //=============================================================================================================================================================== LED VERDE
          digitalWrite(ledGREEN, HIGH);
          T_UltimoEncendidoLedGREEN = T_Actual;
          EncendidoLedGREEN = true;

          Serial.println(cuerpo);
        }
      }
    }
  }

  // ===== ENVÍO DE COMANDOS HACIA EL SATÉLITE =====
  if(Serial.available()){
    String comando = Serial.readStringUntil('\n');
    comando.trim();
    if(comando.length() > 0){ // Actualizamos estado local del modo servo si es código 4
      int sep = comando.indexOf(":");
      int codCmd = (sep == -1) ? comando.toInt() : comando.substring(0, sep).toInt();
      if(codCmd == 4 && sep != -1){
        int valCmd = comando.substring(sep + 1).toInt();
        if(valCmd == -2){
          modoManualPot = true;
          ultimoAnguloPotEnviado = -1;
          T_UltimoEnvioPot = T_Actual - IntervaloLecturaPot;
        }
        else{
          modoManualPot = false;
        }
      }

      // ================================================================================================================================================================ LED AMARILLO
      digitalWrite(ledYELLOW, HIGH);
      T_UltimoEncendidoLedYELLOW = T_Actual;
      EncendidoLedYELLOW = true;
      enviarComandoConChecksum(comando);
    }
  }

  // ===== LECTURA Y ENVÍO DE POTENCIÓMETRO EN MODO MANUAL --> CODE 6 =====
  if(modoManualPot == true && (T_Actual - T_UltimoEnvioPot >= IntervaloLecturaPot)){
    T_UltimoEnvioPot = T_Actual;

    int lecturaAnalogica = analogRead(pinPotenciometro);
    int anguloPot = map(lecturaAnalogica, 0, 1023, 0, 180);
    anguloPot = constrain(anguloPot, 0, 180);

    bool cambioAngulo = (ultimoAnguloPotEnviado == -1) || (abs(anguloPot - ultimoAnguloPotEnviado) >= 2);

    if(cambioAngulo){
      ultimoAnguloPotEnviado = anguloPot;

      digitalWrite(ledYELLOW, HIGH);
      T_UltimoEncendidoLedYELLOW = T_Actual;
      EncendidoLedYELLOW = true;

      String msgManual = "6:" + String(anguloPot);
      enviarComandoConChecksum(msgManual);
      Serial.println(msgManual);
    }
  }

  // ===== CONTROL DE PÉRDIDA DE COMUNICACIÓN =====
  if(T_Actual - T_UltimoHeartbeat >= T_MaxHeartbeat){ // Si pasa el tiempo límite sin recibir heartbeat, enviamos alerta
    if(comunicacion == true){
      comunicacion = false;
      mensaje_comunicacion = "0:0";
      Serial.println(mensaje_comunicacion);
    }
  }
}

// ==========================================
// SECCIÓN 4: CODIFICACIÓN BINARIA Y CHECKSUM
// ==========================================
String codificarBinario(String texto){
   String bin = "";
   bin.reserve(texto.length() * 8);
   for (unsigned int i = 0; i < texto.length(); i++) {
      byte b = (byte)texto[i];
      for (int bit = 7; bit >= 0; bit--) {
         bin += ((b >> bit) & 0x01) ? '1' : '0';
      }
   }
   return bin;
}

bool decodificarBinario(String bin, String &textoDecodificado){
   if (bin.length() == 0 || (bin.length() % 8) != 0) return false;
   textoDecodificado = "";
   for (unsigned int i = 0; i < bin.length(); i += 8) {
      byte b = 0;
      for (int bit = 0; bit < 8; bit++) {
         char c = bin[i + bit];
         if (c != '0' && c != '1') return false;
         b = (b << 1) | (c == '1' ? 1 : 0);
      }
      textoDecodificado += (char)b;
   }
   return true;
}

// Calcula el checksum del comando recibido desde Python, lo codifica en binario y lo envía al satélite
void enviarComandoConChecksum(String cuerpo){
   byte checksum = 0;
   for (unsigned int i = 0; i < cuerpo.length(); i++) {
      checksum += (byte)cuerpo[i];
   }
   String paquete = cuerpo + ":" + String(checksum);
   mySerial.println(codificarBinario(paquete));
}

// Recalcula el checksum del mensaje entrante y verifica que coincida con el enviado
bool verificarChecksum(String mensajeCompleto, String &cuerpoLimpio){ 
   int ultimaPos = mensajeCompleto.lastIndexOf(":");
   if (ultimaPos <= 0) return false; // Debe existir cuerpo antes de ":"

   String parteChecksum = mensajeCompleto.substring(ultimaPos + 1);
   parteChecksum.trim();
   if (parteChecksum.length() == 0) return false;

   // Comprobamos que todos los caracteres del checksum sean dígitos para evitar que basura valga 0
   for (unsigned int i = 0; i < parteChecksum.length(); i++) {
      if (!isDigit(parteChecksum[i])) return false;
   }

   long checksumRecibido = parteChecksum.toInt();
   if (checksumRecibido < 0 || checksumRecibido > 255) return false;

   cuerpoLimpio = mensajeCompleto.substring(0, ultimaPos);
   byte checksumCalculado = 0;
   for (unsigned int i = 0; i < cuerpoLimpio.length(); i++) {
      checksumCalculado += (byte)cuerpoLimpio[i];
   }

   return ((byte)checksumRecibido == checksumCalculado);
}