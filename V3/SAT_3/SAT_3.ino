// ==========================================
// SECCIÓN 1: SENSORES Y ACTUADORES (SAT)
// ==========================================
#include <DHT.h>
#define DHTPIN 2
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

#include <Servo.h>
Servo miServo;
const int pinServo = 9;
int anguloActual = 0;
int direccionSweep = 1;
int anguloFijo = 0;
bool sweep = true;

const int trigPin = 6;
const int echoPin = 7;
int led = 13;

// ==========================================
// SECCIÓN 2: VARIABLES Y CONTROL DE DATOS
// ==========================================
#include <SoftwareSerial.h>
SoftwareSerial mySerial(10, 11);
#include <string.h>
#include <stdbool.h>
bool enviando = true;
bool medias = true;

float listaTemp[10];
int contadorTemp = 0;
float listaHum[10];
int contadorHum = 0;

unsigned long T_UltimoEnvio = 0;
unsigned long IntervaloEnvio = 3000;

unsigned long T_UltimoHeartbeat = 0;
const long IntervaloHeartbeat = 3000;

unsigned long T_UltimoEncendidoLED = 0;
bool EncendidoLED = false;

unsigned long T_UltimoRadar = 0;
unsigned long IntervaloRadar = 500;

unsigned long T_UltimoServo = 0;
unsigned long IntervaloServo = 30;

// Variables y constantes para el simulador orbital (Código 5)
const double G = 6.6743e-11;
const double M = 5.97219e24;
const double R_EARTH = 6371000;
const double ALTITUDE = 400000;
const unsigned long MILLIS_BETWEEN_UPDATES = 1000;
const double TIME_COMPRESSION = 90.0;

unsigned long nextUpdate = 0;
double real_orbital_period = 0;
double r = 0;

// ==========================================
// SECCIÓN 3: SETUP DEL SATÉLITE
// ==========================================
void setup() {
   Serial.begin(9600);
   mySerial.begin(9600);
   Serial.setTimeout(50);
   Serial.setTimeout(50);   

   dht.begin();
   pinMode(led, OUTPUT);

   miServo.attach(pinServo);
   anguloActual = 0;
   miServo.write(anguloActual);

   pinMode(trigPin, OUTPUT);
   pinMode(echoPin, INPUT);

   // Inicialización del simulador orbital
   nextUpdate = MILLIS_BETWEEN_UPDATES;
   r = R_EARTH + ALTITUDE;
   real_orbital_period = 2 * PI * sqrt(pow(r, 3) / (G * M));
}

// ==========================================
// SECCIÓN 4: BUCLE PRINCIPAL DEL SATÉLITE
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

         if(codigo == 1){ 
            IntervaloEnvio = modificarIntervalo(cuerpo);
         }
         else if(codigo == 2){ 
            enviando = pararReanudar(cuerpo);
         }
         else if(codigo == 3){ 
            medias = mediaTempHum(cuerpo);
         }
         else if(codigo == 4){ 
            anguloFijo = fijarAngulo(cuerpo);
         }
      }
   }

   if(T_Actual - T_UltimoHeartbeat >= IntervaloHeartbeat){ 
      T_UltimoHeartbeat = T_Actual;
      heartbeat();
   }

   if(T_Actual > nextUpdate) {
      simular_orbita(T_Actual, 0, 0);
      nextUpdate = T_Actual + MILLIS_BETWEEN_UPDATES;
   }

   if(T_Actual - T_UltimoEnvio >= IntervaloEnvio){ 
      T_UltimoEnvio = T_Actual;
      float t = dht.readTemperature();
      float h = dht.readHumidity();

      if(!isnan(t)){
         if(contadorTemp < 10){
            listaTemp[contadorTemp] = t;
            contadorTemp++;
         }
         else{
            for(int i = 0; i < 9; i++){
               listaTemp[i] = listaTemp[i+1];
            }
            listaTemp[9] = t;
         }
      }
      if(!isnan(h)){
         if(contadorHum < 10){
            listaHum[contadorHum] = h;
            contadorHum++;
         }
         else{
            for(int i = 0; i < 9; i++){
               listaHum[i] = listaHum[i+1];
            }
            listaHum[9] = h;
         }
      }
      
      if(enviando == true){
         enviarTempHum(T_Actual, t, h);
      }
      if((medias == true) && (enviando == true)){
         enviarMediaTempHum(listaTemp, contadorTemp, listaHum, contadorHum);
      }
   }

   if(sweep == true){ 
      if(T_Actual - T_UltimoServo >= 30){
         T_UltimoServo = T_Actual;
         anguloActual += direccionSweep;

         if(anguloActual >= 180){
            anguloActual = 180;
            direccionSweep = -1;
         }
         else if(anguloActual <= 0){
            anguloActual = 0;
            direccionSweep = 1;
         }
         miServo.write(anguloActual);
      }

      if(T_Actual - T_UltimoRadar >= IntervaloRadar){
         T_UltimoRadar = T_Actual;
         enviarAngDist(anguloActual);
      }
   }
   else if(sweep == false){ 
      miServo.attach(pinServo);
      miServo.write(anguloFijo);

      if(T_Actual - T_UltimoRadar >= IntervaloRadar){
         T_UltimoRadar = T_Actual;
         enviarAngDist(anguloFijo);
      }
   }
}

// ==========================================
// SECCIÓN 5: FUNCIONES DE ENVÍO
// ==========================================
void heartbeat(){ 
   enviarConChecksum("0");
}

void enviarTempHum(unsigned long T_Actual, float t, float h){ 
   if(isnan(h) && isnan(t)){
      enviarConChecksum("2:0");
   }
   else if(isnan(t)){
      enviarConChecksum("2:T");
   }
   else if(isnan(h)){
      enviarConChecksum("2:H");
   }
   else{
      digitalWrite(led, HIGH);
      T_UltimoEncendidoLED = T_Actual;
      EncendidoLED = true;
      String cuerpo = "1:" + String(t, 2) + ":" + String(h, 2);
      enviarConChecksum(cuerpo);     
   }  
}

void enviarMediaTempHum(float listaTemp[], int contadorTemp, float listaHum[], int contadorHum) {
  float mediaTemp = -1;
  float mediaHum = -1;

  if (contadorTemp > 0) {
    float sumaTemp = 0;
    for (int i = 0; i < contadorTemp; i++) {
      sumaTemp += listaTemp[i];
    }
    mediaTemp = sumaTemp / contadorTemp;
  }

  if (contadorHum > 0) {
    float sumaHum = 0;
    for (int i = 0; i < contadorHum; i++) {
      sumaHum += listaHum[i];
    }
    mediaHum = sumaHum / contadorHum;
  }

  String cuerpo = "3:" + String(mediaTemp, 2) + ":" + String(mediaHum, 2);
  enviarConChecksum(cuerpo);
}

void enviarAngDist(int angulo){
   digitalWrite(trigPin, LOW);
   delayMicroseconds(2);
   digitalWrite(trigPin, HIGH);
   delayMicroseconds(10);
   digitalWrite(trigPin, LOW);

   long duracion = pulseIn(echoPin, HIGH, 30000);
   float distancia = duracion * 0.034 / 2.0;

   String cuerpo = "4:" + String(angulo) + ":" + String(distancia, 2);
   enviarConChecksum(cuerpo);
}

void simular_orbita(unsigned long millisVal, double inclination, int ecef) {
   double time_sim = (millisVal / 1000.0) * TIME_COMPRESSION;
   double angle = 2 * PI * (time_sim / real_orbital_period);
   double x = r * cos(angle);
   double y = r * sin(angle) * cos(inclination);

   String cuerpo = "5:" + String(x, 2) + ":" + String(y, 2);
   enviarConChecksum(cuerpo);
}

// ==========================================
// SECCIÓN 6: FUNCIONES DE RECEPCIÓN
// ==========================================
float modificarIntervalo(String mensaje){
   int posicion = mensaje.indexOf(":");
   float nuevoIntervalo = mensaje.substring(posicion + 1).toFloat() * 1000;
   return nuevoIntervalo;
}

bool pararReanudar(String mensaje){
   int posicion = mensaje.indexOf(":");
   int nuevoEstado = mensaje.substring(posicion + 1).toInt();
   return (nuevoEstado == 1);
}

bool mediaTempHum(String mensaje){
   int posicion = mensaje.indexOf(":");
   int nuevoEstado = mensaje.substring(posicion + 1).toInt();
   return (nuevoEstado == 1);
}

int fijarAngulo(String mensaje){
   int posicion = mensaje.indexOf(":");
   int anguloRecibido = mensaje.substring(posicion + 1).toInt();

   if(anguloRecibido == -1){
      sweep = true;
   }
   else{
      sweep = false;
      miServo.attach(pinServo);
      miServo.write(anguloRecibido);
   }
   return anguloRecibido;
}

// ==========================================
// SECCIÓN 7: FUNCIONES DE CHECKSUM (AL FINAL)
// ==========================================
void enviarConChecksum(String cuerpo){
   byte checksum = 0;
   for (unsigned int i = 0; i < cuerpo.length(); i++) {
      checksum += (byte)cuerpo[i];
   }
   miServo.detach();
   miServo.attach(pinServo);
   miServo.detach();
   
   mySerial.print(cuerpo);
   mySerial.print(":");
   mySerial.println(checksum);
   
   miServo.attach(pinServo);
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