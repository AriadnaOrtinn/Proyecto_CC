// ==========================================
// SECCIÓN 1: SENSORES Y ACTUADORES
// ==========================================
// Temperatura y humedad
#include <DHT.h>
#define PIN_DHT 2
#define TIPO_DHT DHT11
DHT dht(PIN_DHT, TIPO_DHT);

// Servomotor
#include <Servo.h>
Servo miServo;
const int pinServo = 9;
int anguloActual = 0;
int direccionBarrido = 1;
int anguloFijo = 0;
int anguloManual = 0;
bool barrido = true;
bool manual = false;
bool servoConectado = false;

// Sensor de ultrasonidos (Radar)
const int pinDisparo = 6;
const int pinEco = 7;

// Pines de los LEDS
int ledGREEN = 13; // Envío de datos para la interfaz de la GCS
int ledWHITE = 12; // Envío del heartbeat
int ledYELLOW = 5; // Recepción de órdenes de parte de la GCS

// ==========================================
// SECCIÓN 2: VARIABLES Y CONTROL DE DATOS
// ==========================================
#include <SoftwareSerial.h>
SoftwareSerial mySerial(10, 11);
#include <string.h>
#include <stdbool.h>
bool enviando = true;
bool medias = true;

// Gestión de turnos / ventana de escucha para recibir órdenes LoRa sin colisiones
bool enVentanaEscucha = false;
unsigned long T_InicioVentanaEscucha = 0;
const unsigned long DURACION_VENTANA_ESCUCHA = 600; // ms dedicados a escuchar órdenes tras telemetría
String bufferRecepcion = "";

// Listas de Temperatura y humedad para calcular las medias.
float listaTemp[10];
int contadorTemp = 0;

float listaHum[10];
int contadorHum = 0;

// Intervalo de envío para todos los datos.
unsigned long T_UltimoEnvio = 0;
unsigned long IntervaloEnvio = 5000;

// Intervalo exclusivo de heartbeat.
unsigned long T_UltimoHeartbeat = 0;
const long IntervaloHeartbeat = 2500;

// Variables de control del LED.
unsigned long T_UltimoEncendidoLedGREEN = 0;
bool EncendidoLedGREEN = false;
unsigned long T_UltimoEncendidoLedWHITE = 0;
bool EncendidoLedWHITE = false;
unsigned long T_UltimoEncendidoLedYELLOW = 0;
bool EncendidoLedYELLOW = false;

// Intervalo de giro físico del servo.
unsigned long T_UltimoServo = 0;
unsigned long IntervaloServo = 30;

// Simulador orbital 3D (mayor radio -> mayor periodo -> menor velocidad angular)
const double G = 6.6743e-11;
const double M = 5.97219e24;
const double R_TIERRA = 6371000;
const double ALTITUD = 400000;
const double COMPRESION_TIEMPO = 90.0;
double periodo_orbital_real = 0;
double r = 0;
double inclinacionGrados = 0.0;
double inclinacionRad = 0.0;

// ==========================================
// FUNCIONES AUXILIARES DE SERVO, TURNOS Y PROCESADO
// ==========================================
void asegurarServoConectado() {
   if (!servoConectado) {
      miServo.attach(pinServo);
      servoConectado = true;
   }
}

void abrirVentanaEscucha(unsigned long T_Actual) {
   enVentanaEscucha = true;
   T_InicioVentanaEscucha = T_Actual;
}

void enviarACK(int codigo) {
   enviarConChecksum("ACK:" + String(codigo));
}

void procesarComando(String mensajeBruto, unsigned long T_Actual) {
   mensajeBruto.trim();
   if (mensajeBruto.length() == 0) return;

   String cuerpo = "";
   if (verificarChecksum(mensajeBruto, cuerpo)) { // Validamos integridad con checksum
      digitalWrite(ledYELLOW, HIGH);
      T_UltimoEncendidoLedYELLOW = T_Actual;
      EncendidoLedYELLOW = true;

      int posicion = cuerpo.indexOf(":");
      int codigo = (posicion == -1) ? cuerpo.toInt() : cuerpo.substring(0, posicion).toInt();

      if (codigo == 1) { // Modificar el intervalo unificado de envío de datos --> CODE 1
         IntervaloEnvio = modificarIntervalo(cuerpo);
         enviarACK(codigo);
      }
      else if (codigo == 2) { // Parar o reanudar el envío de todos los datos --> CODE 2
         enviando = pararReanudar(cuerpo);
         enviarACK(codigo);
      }
      else if (codigo == 3) { // Calcular las medias en el satélite --> CODE 3
         medias = mediaTempHum(cuerpo);
         enviarACK(codigo);
      }
      else if (codigo == 4) { // Controlar modo del servo del radar (fijo, barrido -1, manual -2) --> CODE 4
         controlServo(cuerpo);
         enviarACK(codigo);
      }
      else if (codigo == 5) { // Modificar radio e inclinación de la órbita --> CODE 5
         configurarOrbita(cuerpo);
         enviarACK(codigo);
      }
      else if (codigo == 6) { // Ángulo manual enviado desde potenciómetro en GCS --> CODE 6
         actualizarAnguloManual(cuerpo);
         enviarACK(codigo);
      }
   }
}

void leerEnlaceEntrante(unsigned long T_Actual) {
   mySerial.listen();
   while (mySerial.available() > 0) {
      char c = (char)mySerial.read();
      if (c == '\n') {
         procesarComando(bufferRecepcion, T_Actual);
         bufferRecepcion = "";
      }
      else if (c != '\r') {
         bufferRecepcion += c;
         if (bufferRecepcion.length() > 120) {
            bufferRecepcion = "";
         }
      }
   }
}

// ==========================================
// SECCIÓN 3: SETUP DEL SATÉLITE
// ==========================================
void setup() {
   // Envío y recepción de datos.
   Serial.begin(9600);
   mySerial.begin(9600);
   mySerial.listen();
   Serial.setTimeout(50);
   mySerial.setTimeout(50);

   // Sensor temperatura y humedad
   dht.begin();

   // LEDs
   pinMode(ledGREEN, OUTPUT);
   pinMode(ledWHITE, OUTPUT);
   pinMode(ledYELLOW, OUTPUT);

   digitalWrite(ledGREEN, LOW);
   digitalWrite(ledWHITE, LOW);
   digitalWrite(ledYELLOW, LOW);

   // Radar y servo
   asegurarServoConectado();
   anguloActual = 0;
   miServo.write(anguloActual);
   pinMode(pinDisparo, OUTPUT);
   pinMode(pinEco, INPUT);

   // Simulador orbital inicial
   r = R_TIERRA + ALTITUD;
   inclinacionRad = inclinacionGrados * PI / 180.0;
   periodo_orbital_real = 2 * PI * sqrt(pow(r, 3) / (G * M));
}

// ==========================================
// SECCIÓN 4: BUCLE PRINCIPAL DEL SATÉLITE
// ==========================================
void loop() {
   unsigned long T_Actual = millis(); // Mantengo el tiempo actual actualizado de manera constante.

   // Apagado de LEDS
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

   // Cierre de ventana de escucha cuando cumple su duración
   if (enVentanaEscucha && (T_Actual - T_InicioVentanaEscucha >= DURACION_VENTANA_ESCUCHA)) {
      enVentanaEscucha = false;
   }

   // ===== RECEPCIÓN DE DATOS (SIEMPRE ACTIVA) =====
   leerEnlaceEntrante(T_Actual);

   // ===== CONTROL FÍSICO DEL SERVOMOTOR =====
   if (barrido == true) {
      if (T_Actual - T_UltimoServo >= IntervaloServo) {
         T_UltimoServo = T_Actual;
         anguloActual += direccionBarrido;

         if (anguloActual >= 180) {
            anguloActual = 180;
            direccionBarrido = -1;
         }
         else if (anguloActual <= 0) {
            anguloActual = 0;
            direccionBarrido = 1;
         }
         asegurarServoConectado();
         miServo.write(anguloActual);
      }
   }
   else if (manual == true) {
      asegurarServoConectado();
      miServo.write(anguloManual);
   }
   else {
      asegurarServoConectado();
      miServo.write(anguloFijo);
   }

   // Si estamos en ventana de escucha exclusiva, no transmitimos telemetría ni heartbeat
   if (enVentanaEscucha) {
      return;
   }

   // ===== HEARTBEAT =====
   if (T_Actual - T_UltimoHeartbeat >= IntervaloHeartbeat) {
      T_UltimoHeartbeat = T_Actual;
      digitalWrite(ledWHITE, HIGH);
      T_UltimoEncendidoLedWHITE = T_Actual;
      EncendidoLedWHITE = true;
      heartbeat();
      abrirVentanaEscucha(T_Actual);
      return;
   }

   // ===== TELEMETRÍA (T&H, MEDIAS, RADAR Y ÓRBITA) =====
   if (T_Actual - T_UltimoEnvio >= IntervaloEnvio) {
      T_UltimoEnvio = T_Actual;

      // Adquisición de temperatura y humedad y actualización de colas circulares
      float t = dht.readTemperature();
      float h = dht.readHumidity();
      leerEnlaceEntrante(T_Actual);

      if (!isnan(t)) { // Actualización de la lista de temperaturas
         if (contadorTemp < 10) {
            listaTemp[contadorTemp] = t;
            contadorTemp++;
         }
         else {
            for (int i = 0; i < 9; i++) {
               listaTemp[i] = listaTemp[i + 1];
            }
            listaTemp[9] = t;
         }
      }
      if (!isnan(h)) { // Actualización de la lista de humedades
         if (contadorHum < 10) {
            listaHum[contadorHum] = h;
            contadorHum++;
         }
         else {
            for (int i = 0; i < 9; i++) {
               listaHum[i] = listaHum[i + 1];
            }
            listaHum[9] = h;
         }
      }

      // Transmisión de toda la telemetría sólo si la orden de envío está activa
      if (enviando == true) {
         digitalWrite(ledGREEN, HIGH);
         T_UltimoEncendidoLedGREEN = T_Actual;
         EncendidoLedGREEN = true;

         // Envío de temperatura y humedad --> CODE 1/2
         enviarTempHum(t, h);
         leerEnlaceEntrante(T_Actual);

         // Envío de medias de temperatura y humedad --> CODE 3
         if (medias == true) {
            enviarMediaTempHum(listaTemp, contadorTemp, listaHum, contadorHum);
            leerEnlaceEntrante(T_Actual);
         }

         // Envío de Radar según modo barrido, manual o ángulo fijo --> CODE 4 (o error 2:R)
         if (barrido == true) {
            enviarAngDist(anguloActual);
         }
         else if (manual == true) {
            enviarAngDist(anguloManual);
         }
         else {
            enviarAngDist(anguloFijo);
         }
         leerEnlaceEntrante(T_Actual);

         // Envío de Posición Orbital 3D --> CODE 5
         simular_orbita(T_Actual, inclinacionRad, 0);
      }

      // Tras terminar el ciclo de telemetría, abrimos turno de escucha para la GCS
      abrirVentanaEscucha(T_Actual);
   }
}

// ==========================================
// SECCIÓN 5: FUNCIONES DE ENVÍO (Todas pasan por "enviarConChecksum")
// ==========================================
void heartbeat() { // Heartbeat --> CODE 0
   enviarConChecksum("0");
}

void enviarTempHum(float t, float h) { // Temperatura, humedad, y error de lectura --> CODE 1/2
   if (isnan(h) && isnan(t)) {
      enviarConChecksum("2:0");
   }
   else if (isnan(t)) {
      enviarConChecksum("2:T");
   }
   else if (isnan(h)) {
      enviarConChecksum("2:H");
   }
   else {
      String cuerpo = "1:" + String(t, 2) + ":" + String(h, 2);
      enviarConChecksum(cuerpo);
   }
}

void enviarMediaTempHum(float listaTemp[], int contadorTemp, float listaHum[], int contadorHum) { // Medias de T y H --> CODE 3
   float mediaTemp = -1;
   float mediaHum = -1;

   if (contadorTemp > 0) { // Media de temperatura
      float sumaTemp = 0;
      for (int i = 0; i < contadorTemp; i++) {
         sumaTemp += listaTemp[i];
      }
      mediaTemp = sumaTemp / contadorTemp;
   }
   if (contadorHum > 0) { // Media de humedad
      float sumaHum = 0;
      for (int i = 0; i < contadorHum; i++) {
         sumaHum += listaHum[i];
      }
      mediaHum = sumaHum / contadorHum;
   }

   String cuerpo = "3:" + String(mediaTemp, 2) + ":" + String(mediaHum, 2);
   enviarConChecksum(cuerpo);
}

void enviarAngDist(int angulo) { // Ángulo del servo y distancia del radar --> CODE 4 (o null/error 2:R)
   digitalWrite(pinDisparo, LOW);
   delayMicroseconds(2);
   digitalWrite(pinDisparo, HIGH);
   delayMicroseconds(10);
   digitalWrite(pinDisparo, LOW);

   long duracion = pulseIn(pinEco, HIGH, 20000);
   if (duracion == 0) {
      enviarConChecksum("2:R");
      return;
   }

   float distancia = duracion * 0.034 / 2.0;
   if (isnan(distancia) || distancia <= 0) {
      enviarConChecksum("2:R");
      return;
   }

   String cuerpo = "4:" + String(angulo) + ":" + String(distancia, 2);
   enviarConChecksum(cuerpo);
}

void simular_orbita(unsigned long valorMilis, double inclinacion, int ecef) { // Simulación orbital 3D --> CODE 5
   periodo_orbital_real = 2 * PI * sqrt(pow(r, 3) / (G * M));
   double tiempo_sim = (valorMilis / 1000.0) * COMPRESION_TIEMPO;
   double velocidad_angular = (2 * PI) / periodo_orbital_real;
   double angulo = velocidad_angular * tiempo_sim;

   double x_plano = r * cos(angulo);
   double y_plano = r * sin(angulo);

   double x = x_plano;
   double y = y_plano * cos(inclinacion);
   double z = y_plano * sin(inclinacion);

   String cuerpo = "5:" + String(x, 2) + ":" + String(y, 2) + ":" + String(z, 2);
   enviarConChecksum(cuerpo);
}

// ==========================================
// SECCIÓN 6: FUNCIONES DE RECEPCIÓN
// ==========================================
float modificarIntervalo(String mensaje) { // Modificar intervalo de envío de telemetría --> CODE 1
   int posicion = mensaje.indexOf(":");
   float nuevoIntervalo = mensaje.substring(posicion + 1).toFloat() * 1000;
   return (nuevoIntervalo > 100) ? nuevoIntervalo : 1000;
}

bool pararReanudar(String mensaje) { // Parar o reanudar el envío global de telemetría --> CODE 2
   int posicion = mensaje.indexOf(":");
   int nuevoEstado = mensaje.substring(posicion + 1).toInt();
   return (nuevoEstado == 1);
}

bool mediaTempHum(String mensaje) { // Activar/desactivar cálculo de medias en SAT --> CODE 3
   int posicion = mensaje.indexOf(":");
   int nuevoEstado = mensaje.substring(posicion + 1).toInt();
   return (nuevoEstado == 1);
}

void controlServo(String mensaje) { // Controlar modo del servo del radar --> CODE 4
   int posicion = mensaje.indexOf(":");
   if (posicion == -1) return;
   int valorRecibido = mensaje.substring(posicion + 1).toInt();

   if (valorRecibido == -1) {
      barrido = true;
      manual = false;
   }
   else if (valorRecibido == -2) {
      barrido = false;
      manual = true;
      asegurarServoConectado();
      miServo.write(anguloManual);
   }
   else if (valorRecibido >= 0 && valorRecibido <= 180) {
      barrido = false;
      manual = false;
      anguloFijo = valorRecibido;
      asegurarServoConectado();
      miServo.write(anguloFijo);
   }
}

void actualizarAnguloManual(String mensaje) { // Recibir ángulo del potenciómetro --> CODE 6
   int posicion = mensaje.indexOf(":");
   if (posicion == -1) return;
   int anguloRecibido = mensaje.substring(posicion + 1).toInt();
   anguloManual = constrain(anguloRecibido, 0, 180);
   if (manual == true) {
      asegurarServoConectado();
      miServo.write(anguloManual);
   }
}

void configurarOrbita(String mensaje) { // Actualizar radio e inclinación de la órbita --> CODE 5
   int primerSeparador = mensaje.indexOf(":");
   if (primerSeparador == -1) return;

   String parametros = mensaje.substring(primerSeparador + 1);
   int segundoSeparador = parametros.indexOf(":");
   if (segundoSeparador == -1) return;

   double nuevoRadio = parametros.substring(0, segundoSeparador).toFloat();
   double nuevaInclinacionGrados = parametros.substring(segundoSeparador + 1).toFloat();

   if (nuevoRadio > 0) {
      r = nuevoRadio;
      periodo_orbital_real = 2 * PI * sqrt(pow(r, 3) / (G * M));
   }

   inclinacionGrados = nuevaInclinacionGrados;
   inclinacionRad = inclinacionGrados * PI / 180.0;
}

// ==========================================
// SECCIÓN 7: FUNCIONES CHECKSUM (AL FINAL)
// ==========================================
void enviarConChecksum(String cuerpo) {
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