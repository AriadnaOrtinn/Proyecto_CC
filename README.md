# Proyecto CC // Sistema de Comunicación Satelital // Grupo 11📡🛰️
Este es el proyecto de Ciencias de la Computación del Grupo 11 formado por Simón Ferrándiz, Alba Segarra y Ariadna Ortin.
Consiste en un sistema de comunicación entre un satélite (SAT) y una estación de tierra (GCS, siglas de Ground Control Station) usando dos placas de Arduino (una por cada componente) y una interfaz para la estación de tierra desarrollada en Python.

<img width="1600" height="1183" alt="unnamed" src="https://github.com/user-attachments/assets/9a6e4b8e-1814-4459-8d81-a956321286d0" />


## Índice
- Caracterísitcas de la versión: 3.0
- Arquitectura del sistema
- Hardware usado
- Conexiones del hardware
- Scripts y tests unitarios
- Protocolo de codificación de los mensajes
- Recorrido por las versiones documentado en vídeos
- Uso de la inteligencia artifical (IA)


## Caracterísitcas de la versión: 3.0
### Datos SAT --> GCS (Interfaz gráfica de Python)
- Heartbeat.
- Temperatura y humedad.
- Medias de temperatura y humedad.
- Ángulo y distancia.
- Posición X e Y.
- Errores de lectura de los sensores.

### Datos GCS (Interfaz gráfica de Python)--> SAT
- Modificar el periodo de envío de temperatura y humedad, incluyendo sus medias.
- Parar o reanudar el envío de temperatura y humedad, incluyendo sus medias.
- Calcular la media en el SAT y enviarla, o no (en este caso las calcula la GCS).
- Fijar un ángulo del radar o hacer barridos.

### Interfaz gráfica de Python
- Gráfico cartesiano 2D de temperatura con dos valores sobre el mismo, uno para la temperatura, y otro para su media.
- Gráfico cartesiano 2D de humedad con dos valores sobre el mismo, uno para la temperatura, y otro para su media.
- Gráfico polar 2D de ángulo y distancia.
- Gráfico cartesiano 2D de la órbita del satélite, que incluye la trayectoria que sigue este, y la superfñicie de la Tierra.
- Botones para el control de envío de datos (Iniciar, Parar, Reanudar, Modificar periodo de envío).
- Botones para el control del servomotor del radar (Fijar ángulo, Desfijar ángulo (hacer barridos)).
- Botones para modificar los valores de temperatura y humedad a partir de los cuales se alertará al usuario en caso de que se superen.

### Sistema de verificación por CHECKSUM
Ambos códigos de arduino incluyen dos funciones extra:
La primera función (enviarConChecksum) se llama cada vez que se va a enviar un mensaje. Suma los bytes del mensaje que va a enviar, y este valor lo añade al final.
La segunda función (verificarChecksum) se llama cada vez que se recibe un mensaje. Suma los bytes del mensaje que le ha llegado, y comprueba que coincide con el valor al final del mensaje recibido, que es el checksum creado por el que envió el mensaje.

### Simulación de una órbita circular en el SAT
El código del SAT incluye nuevas constantes y una función (simular_orbita) donde se simula en un plano cartesiano XY un movimiento circular uniforme.

## Qué nos ha faltado
Esta versión incluye todo lo que se nos pedía, salvo el registro de eventos en distintos ficheros de texto (.txt), dado a que junto con las complicaciones que hemos tenido con el LoRa, el tiempo se nos ha quedado corto.
Así que, dicho registro de eventos será programado e incluido en la próxima versión, junto con las nuevas adiciones extra.

## Arquitectura del sistema


## Hardware usado
### SAT
- Placa Arduino UNO
- Protoboard de ELEGOO
- Sensor de temperatura y humedad DHT11
- Sensor de ultrasonidos HC-SR04
- Servomotor SG90
- LED
- Módulo de comunicación LoRA
- Antena LoRa
- Cables de protoboard

### GCS
- Placa Arduino UNO
- Protoboard de ELEGOO
- LED
- Módulo de comunicación LoRa
- Antena LoRa
- Cables de protoboard


## Conexiones del hardware
### SAT
  Sensor de temperatura y humedad DHT11:
  - VCC --> 5V
  - GND --> GND
  - DATA --> Pin 2

  Sensor de ultrasonidos HC-SR04
  - VCC --> 5V
  - GND --> GND
  - TRIG --> Pin 6
  - ECHO --> Pin 7

  Servomotor SG90
  - VCC --> 5V
  - GND --> GND
  - SIGNAL --> Pin 9

  LED Indicador
  - Ánodo (Extremo largo, positivo +) --> Pin 13
  - Cátodo (Extremo corto, negativo -) --> GND

  Módulo de comunicación LoRa
  - GND --> GND
  - VCC --> 5V
  - EN --> GND
  - RXD --> Pin 11 (Pin 11 --> 10kΩ --> RXD --> 10kΩ + 10kΩ --> GND)
  - TXD --> Pin 10

### GCS
 LED Indicador
  - Ánodo (Extremo largo, positivo +) --> Pin 13
  - Cátodo (Extremo corto, negativo -) --> GND

  Módulo de comunicación LoRa
  - GND --> GND
  - VCC --> 5V
  - EN --> GND
  - RXD --> Pin 11 (Pin 11 --> 10kΩ --> RXD --> 10kΩ + 10kΩ --> GND)
  - TXD --> Pin 10


## Scripts y tests unitarios
### SAT
- SAT_3.ino

### GCS
- GCS_3.ino
- Interfaz_3.py

### Tests Unitarios
- UNIT_COMMS_SAT.ino
- UNIT_COMMS_GCS.ino
- UNIT_DHT11.ino
- UNIT_LED.ino
- UNIT_RADAR.ino
- UNIT_RADAR_SWEEP.ino
- UNIT_SERVO.ino


## Protocolo de codificación de los mensajes
<img width="759" height="898" alt="Captura de pantalla 2026-12-17 184638" src="https://github.com/user-attachments/assets/cb3f0755-88cb-4238-b602-0c4b3f06b6e5" />



## Recorrido por las versiones documentado en vídeos
- [Vídeo de la versión 1](https://youtu.be/EAymErKZG9A?si=buH1tQA3QK20ozV5)
- [Vídeo de la versión 2](https://youtu.be/waNqrN2JaJw?si=5WFZBkNw5Bl8qWMY)
- [Vídeo de la versión 3](https://www.youtube.com/watch?v=DOME02hsSDQ)


## Uso de la inteligencia artifical (IA)
En este proyecto, se ha hecho un uso de la inteligencia artificial como herramienta para diversas tareas:
- Organizar ideas: desde qué queremos que haga el SAT y la GCS, hasta buscar el protocolo de codificación de mensajes más intuitivo para el prograamdor/a.
- Estructurar, ordenar, revisar y optimizar los códigos más largos y propensos al desorden.
- Añadir comentarios a los códigos para seccionarlos y facilitar su lectura, comprensión y modificación.
- Buscar e implementar soluciones para los problemas causados por las funciones de distintas librerías de arduino pisándose las unas a las otras.
- Aprender sobre lo que no aparecía de forma explícita en la guía del proyecto, además de usarla como asistenta de programación.


