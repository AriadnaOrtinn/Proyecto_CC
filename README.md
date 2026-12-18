# Proyecto CC // Sistema de Comunicación Satelital // Grupo 11📡🛰️
Este es el proyecto de Ciencias de la Computación del Grupo 11 formado por Simón Ferrándiz, Alba Segarra y Ariadna Ortin.
Consiste en un sistema de comunicación entre un satélite (SAT) y una estación de tierra (GCS, siglas de Ground Control Station) usando dos placas de Arduino (una por cada componente) y una interfaz para la estación de tierra desarrollada en Python.

<img width="1600" height="1183" alt="unnamed" src="https://github.com/user-attachments/assets/9a6e4b8e-1814-4459-8d81-a956321286d0" />


## Índice ℹ️
- Caracterísitcas de la versión definitiva
- Arquitectura del sistema
- Hardware usado
- Conexiones del hardware
- Scripts y tests unitarios
- Protocolo de codificación de los mensajes
- Recorrido por las versiones documentado en vídeos
- Uso de la inteligencia artifical (IA)


## Caracterísitcas de la versión definitiva: lo que envia/recibe cada componente del sistema satelital, la interfaz de usuario, y otras funciones ⭐
### Datos SAT --> GCS (Interfaz gráfica de Python)
- Heartbeat.
- Temperatura y humedad.
- Medias de temperatura y humedad.
- Ángulo y distancia.
- Posición XYZ.
- Errores de lectura de los sensores de distancia, temperatura y humedad.

### Datos GCS (salen de la interfaz gráfica de Python) --> SAT
- Modificar el periodo de envío de telemetría: temperatura, humedad, medias, ángulo del servomotor del radar, distancia detectada por el radar y posición XYZ en el espacio.
- Parar o reanudar el envío de telemetría.
- Elegir dónde se realizan los cálculos de las medias de temperatura y humedad: o bien en el satélite o en la estación de tierra.
- Opción de fijar un ángulo del servomotor del radar, controlarlo manualmente mediante un potenciómetro, o que haga un barrido automático.
- Modificar los parámetros orbitales básicos: radio de la órbita e inclinación.

### Interfaz gráfica de Python
- Gráfico cartesiano 2D de temperatura con dos valores sobre el mismo, uno para la temperatura, y otro para su media.
- Gráfico cartesiano 2D de humedad con dos valores sobre el mismo, uno para la temperatura, y otro para su media.
- Gráfico polar 3D de ángulo y distancia que representa los datos del radar y su servomotor.
- Gráfico cartesiano 3D de la órbita del satélite, que incluye la trayectoria que sigue este, y la Tierra.
- Gráfico cartesiando 2D de latitud y longitud, representando el gorundtrack del satélite en su órbita actual.
- Botones para el control de envío de datos (Iniciar, parar, reanudar y modificar periodo de envío).
- Botones para el control del servomotor del radar (Fijar ángulo, control mediante potenciómetro o hacer barridos).
- Ventanas para modificar los valores de temperatura y humedad a partir de los cuales se alertará al usuario en caso de que se superen.
- Ventana para modificar los parámetros orbitáles esenciales de una órbita circular alrededor de la tierra: radio respecto al centro del cuerpo e inclinación.
- Ventana para que el controlador pueda añadir sus observaciones.
- Pop-ups para avisar sobre errores de lectura de los sensores, fallos en la comunicación cuando se dejan de recibir heartbeats, o temperaturas/humedades que superan el límite establecido por el usuario.
- Sistema de logging en tres ficheros distintos, según la ocasión del evento: "alarmas.txt" para avisos sobre fallos de lectura en los sensores, temperaturas/humedades que superan el límite establecido por el usuario, o fallos en la comunicación, "observaciones.txt" para las observaciones del controlador, y "comandos.txt" para registrar qué y cuándo se tocan cosas en la interfaz, desde botones hasta modificaciones de valores.

### Aspectos extra en la placa de la GCS
- LED Verde: se enciende cada vez que se reciben datos de telemetría: temperatura, humedad, medias, ángulo del servomotor del radar, distancia detectada por el radar y posición XYZ en el espacio. También está en el SAT, y se enciende cada vez que se envían estos datos.
- LED Blanco: se enciende cada vez que se recibe el heartbeat. También está en el SAT, y aquí se enciende cada vez que se envían el heartbeat.
- LED Amarillo: se enciende cada vez que se envían órdenes al satélite: parar/reanudar el envío de telemetría, modificar periodo de envío de telemetría y modificar la posición del servomotor.
- LED Rojo: se enciende cada vez que se reciben datos que indican errores de lectura en el sensor de temperatura y humedad o en el radar.
- LED Azul: se mantiene encendido siempre y cuando haya comunicación establecida entre el SAT y la GCS. El criterio para dicha una comunicación establecida consiste en haber recibido un heartbeat (que se envía cada dos segundos y medio) en los últimos 5 segundos.
- Buzzer pasivo: suena a la vez que se enciende el LED rojo, es decir, cuando se reciben datos que indican errores de lectura en el sensor de temperatura y humedad o en el radar.

### Sistema de verificación por CHECKSUM
Ambos códigos de arduino incluyen dos funciones extra para verificar que los datos llegan correctamente y no son corruptoss.
La primera función (enviarConChecksum) se llama cada vez que se va a enviar un mensaje. Suma los bytes del mensaje que va a enviar, y este valor lo añade al final.
La segunda función (verificarChecksum) se llama cada vez que se recibe un mensaje. Suma los bytes del mensaje que le ha llegado, y comprueba que coincide con el valor al final del mensaje recibido, que es el checksum creado por el que envió el mensaje.

### Comunicación inalámbrica mediante radio LoRa (Long Range) y codificación de los mensajes en binario
El sistema satelital incluye módulos de comunicación LoRa con sus respectivas antenas, uno para cada componente del sistema. Este sitema permite la comunicación inalámbrica a larga distancia de los dos componentes, consumiendo una cantidad relativamente baja de potencia, cosa que permite que el resto de funciones de cada componente siga funcionando correctamente. Además, para no saturar la radio, se ha añadido un protocolo de codificación en binario antes de enviar un mensaje: una vez añadido el checksum al final del mensaje, este se codifica entero en binario y se envía. El receptor lo decodificará, revisará el checksum y lo ejecutará.

## Arquitectura del sistema


## Hardware usado 💻
### SAT
- Placa Arduino MEGA2560 R3
- Protoboard de ELEGOO
- Sensor de temperatura y humedad DHT11
- Sensor de ultrasonidos HC-SR04
- Servomotor SG90
- x3 LEDs: Blanco, Verde, Amarillo
- Resistencias: x3 10kOhm, x3 220Ohm
- Módulo de comunicación LoRA
- Antena LoRa
- Cables de protoboard de tipo "jumper"

### GCS
- Placa Arduino MEGA2560 R3
- Protoboard de ELEGOO
- x5 LEDs: Blanco, Verde, Amarillo, Rojo, Azul
- Resistencias: x3 10kΩ, x5 220Ω
- Buzzer pasivo
- Potenciómetro
- Módulo de comunicación LoRa
- Antena LoRa
- Cables de protoboard de tipo "jumper"


## Conexiones del hardware 🖲️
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

  LED Verde
  - Ánodo (Extremo largo, positivo +) --> Pin 13
  - Cátodo (Extremo corto, negativo -) --> GND

  LED Blanco
  - Ánodo (Extremo largo, positivo +) --> Pin 12
  - Cátodo (Extremo corto, negativo -) --> GND

  LED Amarillo
  - Ánodo (Extremo largo, positivo +) --> Pin 5
  - Cátodo (Extremo corto, negativo -) --> GND

  Módulo de comunicación LoRa
  - GND --> GND
  - VCC --> 5V
  - EN --> GND
  - RXD --> Pin 11 (Pin 11 --> 10kΩ --> RXD --> 10kΩ + 10kΩ --> GND)
  - TXD --> Pin 10

### GCS
 LED Verde
  - Ánodo (Extremo largo, positivo +) --> Pin 13
  - Cátodo (Extremo corto, negativo -) --> GND

  LED Blanco
  - Ánodo (Extremo largo, positivo +) --> Pin 7
  - Cátodo (Extremo corto, negativo -) --> GND

  LED Amarillo
  - Ánodo (Extremo largo, positivo +) --> Pin 6
  - Cátodo (Extremo corto, negativo -) --> GND

  LED Rojo
  - Ánodo (Extremo largo, positivo +) --> Pin 5
  - Cátodo (Extremo corto, negativo -) --> GND

  LED Azul
  - Ánodo (Extremo largo, positivo +) --> Pin 12
  - Cátodo (Extremo corto, negativo -) --> GND

  Potenciómetro
  - Patas de corriente (orden indiferente) --> 5V, GND
  - Pata de lectura --> Pin A0

  Buzzer
  - Ánodo (Extremo largo, positivo +) --> Pin 3
  - Cátodo (Extremo corto, negativo -) --> GND

  Módulo de comunicación LoRa
  - GND --> GND
  - VCC --> 5V
  - EN --> GND
  - RXD --> Pin 11 (Pin 11 --> 10kΩ --> RXD --> 10kΩ + 10kΩ --> GND)
  - TXD --> Pin 10


## Scripts y tests unitarios (C++ y Python) 🐍
### SAT
- SAT_4.ino

### GCS
- GCS_4.ino
- Interfaz_4.py

### Tests Unitarios
- UNIT_COMMS_SAT.ino
- UNIT_COMMS_GCS.ino
- UNIT_DHT11.ino
- UNIT_LED.ino
- UNIT_RADAR.ino
- UNIT_RADAR_SWEEP.ino
- UNIT_SERVO.ino


## Protocolo de codificación de los mensajes 📋
<img width="759" height="898" alt="Captura de pantalla 2026-12-17 184638" src="https://github.com/user-attachments/assets/cb3f0755-88cb-4238-b602-0c4b3f06b6e5" />



## Recorrido por las versiones documentado en vídeos 🎞️
- [Vídeo de la versión 1](https://youtu.be/EAymErKZG9A?si=buH1tQA3QK20ozV5)
- [Vídeo de la versión 2](https://youtu.be/waNqrN2JaJw?si=5WFZBkNw5Bl8qWMY)
- [Vídeo de la versión 3](https://www.youtube.com/watch?v=DOME02hsSDQ)
- [Vídeo de la versión 4 (FINAL)](link)


## Uso de la inteligencia artifical (IA) 🤖
En este proyecto, se ha hecho un uso de la inteligencia artificial como herramienta para diversas tareas:
- Organizar ideas: desde qué queremos que haga el SAT y la GCS, hasta buscar el protocolo de codificación de mensajes más intuitivo para el prograamdor/a.
- Estructurar, ordenar, revisar y optimizar los códigos más largos y propensos al desorden.
- Añadir comentarios a los códigos para seccionarlos y facilitar su lectura, comprensión y modificación.
- Buscar e implementar soluciones para los problemas causados por las funciones de distintas librerías de arduino pisándose las unas a las otras.
- Aprender sobre lo que no aparecía de forma explícita en la guía del proyecto, además de usarla como asistenta de programación.


