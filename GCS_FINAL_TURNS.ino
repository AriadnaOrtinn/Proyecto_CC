// ==========================================
// SECCIÓN 1: CONFIGURACIÓN Y LIBRERÍAS (GCS)
// ==========================================
// Comunicación, envío y recepción de datos
#include <SoftwareSerial.h>
SoftwareSerial mySerial(10, 11);
#include <string.h>
#include <stdbool.h>

// Buffers no bloqueantes para recepción LoRa y PC
String bufferLoRa = "";
String bufferPC = "";

// Cola simple de comandos y control de turnos / ACK con el SAT
const int MAX_COLA_CMD = 8;
String colaComandos[MAX_COLA_CMD];
int indiceCabeza = 0;
int indiceCola = 0;
int countCola = 0;

bool esperandoACK = false;
String comandoEnCurso = "";
int codigoEnCurso = -1;
unsigned long T_UltimoIntentoEnvio = 0;
int reintentosActuales = 0;
const int MAX_REINTENTOS = 3;
const unsigned long TIMEOUT_ACK_MS = 900;

// Potenciómetro de control manual del servo
const int pinPotenciometro = A0;
bool modoManualPot = false;
int ultimoAnguloPotEnviado = -1;
unsigned long T_UltimoEnvioPot = 0;
const unsigned long IntervaloLecturaPot = 1000;

// Pines de los LEDS y del BUZZER
int ledWHITE = 7;  // Recepción del heartbeat
int ledBLUE = 12;  // Estado de la comunicación
int ledGREEN = 13; // Recepción de datos para la interfaz de parte del SAT
int ledYELLOW = 6; // Envío de órdenes al SAT
int ledRED = 5;    // Recepción de errores para la interfaz de parte del SAT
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
// FUNCIONES DE COLA Y GESTIÓN DE TURNOS
// ==========================================
bool encolarComando(String cmd) {
   if (countCola >= MAX_COLA_CMD) {
      // Si la cola está llena, descartamos el comando más antiguo para priorizar el actual
      indiceCabeza = (indiceCabeza + 1) % MAX_COLA_CMD;
      countCola--;
   }
   colaComandos[indiceCola] = cmd;
   indiceCola = (indiceCola + 1) % MAX_COLA_CMD;
   countCola++;
   return true;
}

bool desencolarComando(String &cmd) {
   if (countCola <= 0) return false;
   cmd = colaComandos[indiceCabeza];
   indiceCabeza = (indiceCabeza + 1) % MAX_COLA_CMD;
   countCola--;
   return true;
}

void dispararTransmisionComando(String cmd, unsigned long T_Actual) {
   int sep = cmd.indexOf(":");
   codigoEnCurso = (sep == -1) ? cmd.toInt() : cmd.substring(0, sep).toInt();
   comandoEnCurso = cmd;
   esperandoACK = true;
   reintentosActuales = 0;
   T_UltimoIntentoEnvio = T_Actual;

   digitalWrite(ledYELLOW, HIGH);
   T_UltimoEncendidoLedYELLOW = T_Actual;
   EncendidoLedYELLOW = true;

   enviarComandoConChecksum(cmd);
}

void gestionarTurnosEnvio(unsigned long T_Actual) {
   // Si estamos esperando ACK de una orden enviada, comprobamos timeout para reintentar
   if (esperandoACK) {
      if (T_Actual - T_UltimoIntentoEnvio >= TIMEOUT_ACK_MS) {
         if (reintentosActuales < MAX_REINTENTOS) {
            reintentosActuales++;
            T_UltimoIntentoEnvio = T_Actual;

            digitalWrite(ledYELLOW, HIGH);
            T_UltimoEncendidoLedYELLOW = T_Actual;
            EncendidoLedYELLOW = true;

            enviarComandoConChecksum(comandoEnCurso);
         }
         else {
            // Agotados los reintentos en este turno; liberamos para el siguiente comando
            esperandoACK = false;
            comandoEnCurso = "";
            codigoEnCurso = -1;
            reintentosActuales = 0;
         }
      }
      return;
   }

   // Si no estamos esperando ACK y hay comandos en cola, enviamos el siguiente en su turno
   String siguienteCmd = "";
   if (desencolarComando(siguienteCmd)) {
      dispararTransmisionComando(siguienteCmd, T_Actual);
   }
}

// ==========================================
// FUNCIONES DE PROCESADO DE TRAMAS
// ==========================================
void procesarTramaSatelite(String mensajeBruto, unsigned long T_Actual) {
   mensajeBruto.trim();
   if (mensajeBruto.length() == 0) return;

   String cuerpo = "";
   if (verificarChecksum(mensajeBruto, cuerpo)) { // Validamos integridad con checksum antes de procesar
      if (cuerpo.startsWith("ACK:")) {
         int codAck = cuerpo.substring(4).toInt();
         if (esperandoACK && codAck == codigoEnCurso) {
            esperandoACK = false;
            comandoEnCurso = "";
            codigoEnCurso = -1;
            reintentosActuales = 0;
         }
         return;
      }

      int posicion = cuerpo.indexOf(":");
      int codigo = (posicion == -1) ? cuerpo.toInt() : cuerpo.substring(0, posicion).toInt();

      if (codigo == 0) { // Recepción de heartbeat --> CODE 0
         T_UltimoHeartbeat = T_Actual;
         digitalWrite(ledWHITE, HIGH);
         T_UltimoEncendidoLedWHITE = T_Actual;
         EncendidoLedWHITE = true;

         if (comunicacion == false) {
            comunicacion = true;
            mensaje_comunicacion = "0:1";
            Serial.println(mensaje_comunicacion);
         }
      }
      else if (codigo == 1) { // Recepción de temperatura y humedad --> CODE 1
         digitalWrite(ledGREEN, HIGH);
         T_UltimoEncendidoLedGREEN = T_Actual;
         EncendidoLedGREEN = true;

         Serial.println(cuerpo);
      }
      else if (codigo == 2) { // Recepción de error de lectura (DHT11 o Radar 2:R) --> CODE 2
         digitalWrite(ledRED, HIGH);
         T_UltimoEncendidoLedRED = T_Actual;
         EncendidoLedRED = true;

         tone(BUZZ, 3000);
         T_UltimoEncendidoBUZZ = T_Actual;
         EncendidoBUZZ = true;

         Serial.println(cuerpo);
      }
      else if (codigo == 3) { // Recepción de medias de temperatura y humedad --> CODE 3
         digitalWrite(ledGREEN, HIGH);
         T_UltimoEncendidoLedGREEN = T_Actual;
         EncendidoLedGREEN = true;

         Serial.println(cuerpo);
      }
      else if (codigo == 4) { // Recepción de ángulo y distancia del radar --> CODE 4
         digitalWrite(ledGREEN, HIGH);
         T_UltimoEncendidoLedGREEN = T_Actual;
         EncendidoLedGREEN = true;

         Serial.println(cuerpo);
      }
      else if (codigo == 5) { // Recepción de posición orbital 3D --> CODE 5
         digitalWrite(ledGREEN, HIGH);
         T_UltimoEncendidoLedGREEN = T_Actual;
         EncendidoLedGREEN = true;

         Serial.println(cuerpo);
      }
   }
}

void procesarComandoPC(String comando, unsigned long T_Actual) {
   comando.trim();
   if (comando.length() == 0) return;

   int sep = comando.indexOf(":");
   int codCmd = (sep == -1) ? comando.toInt() : comando.substring(0, sep).toInt();
   if (codCmd == 4 && sep != -1) {
      int valCmd = comando.substring(sep + 1).toInt();
      if (valCmd == -2) {
         modoManualPot = true;
         ultimoAnguloPotEnviado = -1;
         T_UltimoEnvioPot = T_Actual - IntervaloLecturaPot;
      }
      else {
         modoManualPot = false;
      }
   }

   encolarComando(comando);
}

void leerPuertos(unsigned long T_Actual) {
   mySerial.listen();
   while (mySerial.available() > 0) {
      char c = (char)mySerial.read();
      if (c == '\n') {
         procesarTramaSatelite(bufferLoRa, T_Actual);
         bufferLoRa = "";
      }
      else if (c != '\r') {
         bufferLoRa += c;
         if (bufferLoRa.length() > 140) {
            bufferLoRa = "";
         }
      }
   }

   while (Serial.available() > 0) {
      char c = (char)Serial.read();
      if (c == '\n') {
         procesarComandoPC(bufferPC, T_Actual);
         bufferPC = "";
      }
      else if (c != '\r') {
         bufferPC += c;
         if (bufferPC.length() > 120) {
            bufferPC = "";
         }
      }
   }
}

// ==========================================
// SECCIÓN 2: SETUP DE LA GCS
// ==========================================
void setup() {
   // Envío y recepción de datos
   Serial.begin(9600);
   mySerial.begin(9600);
   mySerial.listen();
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
void loop() {
   unsigned long T_Actual = millis();

   // Control de LEDS (Apagados + LED azul)
   if ((T_Actual - T_UltimoEncendidoLedGREEN >= 100) && (EncendidoLedGREEN == true)) {
      digitalWrite(ledGREEN, LOW);
      EncendidoLedGREEN = false;
   }
   if ((T_Actual - T_UltimoEncendidoLedWHITE >= 100) && (EncendidoLedWHITE == true)) {
      digitalWrite(ledWHITE, LOW);
      EncendidoLedWHITE = false;
   }
   if ((T_Actual - T_UltimoEncendidoLedYELLOW >= 100) && (EncendidoLedYELLOW == true)) {
      digitalWrite(ledYELLOW, LOW);
      EncendidoLedYELLOW = false;
   }
   if ((T_Actual - T_UltimoEncendidoLedRED >= 100) && (EncendidoLedRED == true)) {
      digitalWrite(ledRED, LOW);
      EncendidoLedRED = false;
   }
   if ((T_Actual - T_UltimoEncendidoBUZZ >= 200) && (EncendidoBUZZ == true)) {
      noTone(BUZZ);
      EncendidoBUZZ = false;
   }
   if (comunicacion == true) {
      digitalWrite(ledBLUE, HIGH);
   }
   else {
      digitalWrite(ledBLUE, LOW);
   }

   // ===== LECTURA NO BLOQUEANTE DE LORA Y PC =====
   leerPuertos(T_Actual);

   // ===== LECTURA Y ENCOLADO DE POTENCIÓMETRO EN MODO MANUAL --> CODE 6 =====
   if (modoManualPot == true && (T_Actual - T_UltimoEnvioPot >= IntervaloLecturaPot)) {
      T_UltimoEnvioPot = T_Actual;

      int lecturaAnalogica = analogRead(pinPotenciometro);
      int anguloPot = map(lecturaAnalogica, 0, 1023, 0, 180);
      anguloPot = constrain(anguloPot, 0, 180);

      bool cambioAngulo = (ultimoAnguloPotEnviado == -1) || (abs(anguloPot - ultimoAnguloPotEnviado) >= 2);

      if (cambioAngulo) {
         ultimoAnguloPotEnviado = anguloPot;
         String msgManual = "6:" + String(anguloPot);
         encolarComando(msgManual);
         Serial.println(msgManual);
      }
   }

   // ===== GESTIÓN DE TURNOS DE ENVÍO AL SATÉLITE =====
   gestionarTurnosEnvio(T_Actual);

   // ===== CONTROL DE PÉRDIDA DE COMUNICACIÓN =====
   if (T_Actual - T_UltimoHeartbeat >= T_MaxHeartbeat) {
      if (comunicacion == true) {
         comunicacion = false;
         mensaje_comunicacion = "0:0";
         Serial.println(mensaje_comunicacion);
      }
   }
}

// ==========================================
// SECCIÓN 4: FUNCIONES DE CHECKSUM (AL FINAL)
// ==========================================
void enviarComandoConChecksum(String cuerpo) {
   byte checksum = 0;
   for (unsigned int i = 0; i < cuerpo.length(); i++) {
      checksum += (byte)cuerpo[i];
   }
   mySerial.print(cuerpo);
   mySerial.print(":");
   mySerial.println(checksum);
   mySerial.flush();
}

bool verificarChecksum(String mensajeCompleto, String &cuerpoLimpio) {
   int ultimaPos = mensajeCompleto.lastIndexOf(":");
   if (ultimaPos <= 0) return false;

   String parteChecksum = mensajeCompleto.substring(ultimaPos + 1);
   parteChecksum.trim();
   if (parteChecksum.length() == 0) return false;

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