# Proyecto CC // Sistema de Comunicación Satelital // Grupo 11 📡🛰️

Este es el proyecto de **Ciencias de la Computación** del **Grupo 11**, formado por **Simón Ferrándiz**, **Alba Segarra** y **Ariadna Ortin**[cite: 6].

Consiste en un sistema de comunicación entre un satélite (**SAT**) y una estación de tierra (**GCS**, siglas de *Ground Control Station*) utilizando dos placas de Arduino (una para cada componente) y una interfaz gráfica para la estación de tierra desarrollada en **Python**[cite: 6].

---

## Índice ℹ️

- [Características de la versión definitiva](#características-de-la-versión-definitiva)
- [Arquitectura del sistema](#arquitectura-del-sistema)
- [Hardware usado](#hardware-usado)
- [Conexiones del hardware](#conexiones-del-hardware)
- [Scripts y tests unitarios](#scripts-y-tests-unitarios)
- [Protocolo de codificación de los mensajes](#protocolo-de-codificación-de-los-mensajes)
- [Recorrido por las versiones documentado en vídeos](#recorrido-por-las-versiones-documentado-en-vídeos)
- [Uso de la inteligencia artificial (IA)](#uso-de-la-inteligencia-artificial-ia)

---

## Características de la versión definitiva ⭐

### Datos SAT → GCS (Interfaz gráfica de Python)
- *Heartbeat* (latido periódico del satélite)[cite: 8, 10].
- Temperatura y humedad[cite: 8].
- Medias de temperatura y humedad[cite: 8].
- Ángulo del servomotor y distancia detectada por el radar[cite: 8, 9].
- Posición orbital 3D (`X`, `Y`, `Z`)[cite: 8, 9, 16].
- Errores de lectura de los sensores de distancia, temperatura y humedad[cite: 8].

### Datos GCS (Interfaz gráfica de Python) → SAT
- Modificar el periodo de envío de telemetría (temperatura, humedad, medias, radar y posición orbital)[cite: 8].
- Parar o reanudar el envío de telemetría[cite: 8].
- Elegir dónde se realizan los cálculos de las medias de temperatura y humedad: en el satélite o en la estación de tierra[cite: 8, 9].
- Controlar el servomotor del radar: fijar un ángulo, controlarlo manualmente mediante potenciómetro o activar el barrido automático[cite: 9, 16].
- Modificar los parámetros orbitales básicos de una órbita circular alrededor de la Tierra: radio e inclinación[cite: 9, 16].
- Pausar temporalmente el envío de *heartbeats* durante un número de segundos indicado o reanudarlos[cite: 8, 10].

### Interfaz gráfica de Python
- Gráfico cartesiano 2D de temperatura con la serie actual y su media[cite: 9].
- Gráfico cartesiano 2D de humedad con la serie actual y su media[cite: 9].
- Gráfico polar 2D de ángulo y distancia para representar los datos del radar y su servomotor[cite: 9].
- Gráfico cartesiano 3D de la órbita del satélite, con su trayectoria y la Tierra[cite: 9].
- Gráfico cartesiano 2D de latitud y longitud (*groundtrack*) del satélite en su órbita actual[cite: 9].
- Botones y controles para iniciar, parar o reanudar el envío de datos, modificar el periodo y controlar el contador/pausa de *heartbeats*[cite: 8, 9].
- Botones y campos para controlar el servomotor del radar (fijar ángulo, modo manual con potenciómetro o barrido)[cite: 9].
- Campos para modificar los umbrales de alerta de temperatura y humedad[cite: 9].
- Campos para modificar el radio y la inclinación de la órbita[cite: 9].
- Campo para que el controlador registre observaciones[cite: 9].
- Ventanas emergentes (*pop-ups*) para avisar de errores de lectura en los sensores, pérdida/recuperación de comunicación por *heartbeat* o superación de umbrales de temperatura o humedad[cite: 9].
- Sistema de *logging* en tres archivos:
  - `alarmas.txt`: fallos de lectura en sensores, superación de umbrales de temperatura o humedad, y fallos o recuperaciones de comunicación[cite: 9].
  - `observaciones.txt`: observaciones introducidas por el controlador[cite: 9].
  - `comandos.txt`: registro con marca de tiempo de las acciones y comandos enviados desde la interfaz[cite: 9].

### Aspectos extra en la placa de la GCS y el SAT
- **LED Verde:** se enciende al enviar datos de telemetría (en el SAT) y al recibirlos (en la GCS)[cite: 9, 10].
- **LED Blanco:** se enciende al enviar el *heartbeat* (en el SAT) y al recibirlo (en la GCS)[cite: 10].
- **LED Amarillo:** se enciende al recibir órdenes en el SAT y al enviarlas desde la GCS[cite: 10].
- **LED Rojo:** se enciende en la GCS al recibir errores de lectura del sensor de temperatura/humedad o del radar[cite: 10].
- **LED Azul:** permanece encendido en la GCS mientras haya comunicación activa con el SAT (criterio: haber recibido un *heartbeat*, enviado cada 2,5 s, en los últimos 5 s)[cite: 10].
- **Buzzer pasivo:** suena en la GCS a la vez que se enciende el LED rojo ante errores de lectura[cite: 10].

### Sistema de verificación por CHECKSUM y enlace de comunicación
- **Verificación por *checksum*:** `enviarConChecksum` suma los bytes del cuerpo del mensaje y añade el resultado al final; `verificarChecksum` recalcula la suma al recibirlo y comprueba que coincide para descartar mensajes corruptos[cite: 10].
- **Enlace de comunicación:** el montaje incorpora módulos LoRa con antena para enlace inalámbrico de largo alcance y bajo consumo, además de la comunicación serie entre placas y la interfaz Python[cite: 6, 10]. *(Nota: indicad aquí si en la versión final el transporte activo es UART/serie directo o LoRa/codificación binaria).*

---

## Arquitectura del sistema 💻

El sistema se divide en tres partes conectadas:
1. **Satélite (SAT):** adquiere temperatura y humedad (DHT11), mide distancia con el sensor de ultrasonidos (HC-SR04) moviendo el servomotor (SG90), simula la posición orbital 3D, emite el *heartbeat* periódico y gestiona los comandos recibidos[cite: 8, 9, 10, 11].
2. **Estación de tierra (GCS - Arduino):** actúa como enlace entre el SAT y el ordenador, gestiona los LEDs indicadores y el *buzzer*, lee el potenciómetro en modo manual y vigila el estado de comunicación mediante los *heartbeats*[cite: 2, 10, 11].
3. **Interfaz gráfica (GCS - Python / Tkinter / Matplotlib):** muestra la telemetría en tiempo real, dibuja las gráficas, gestiona alertas y *logs*, y envía las órdenes del operador[cite: 6, 9].

---

## Hardware usado 🖲️

### SAT
- Placa Arduino MEGA 2560 R3[cite: 11]
- Protoboard de ELEGOO[cite: 11]
- Sensor de temperatura y humedad DHT11[cite: 11]
- Sensor de ultrasonidos HC-SR04[cite: 11]
- Servomotor SG90[cite: 11]
- 3× LEDs: Blanco, Verde, Amarillo[cite: 11]
- Resistencias: 3× 10 kΩ, 3× 220 Ω[cite: 11]
- Módulo de comunicación LoRa + antena LoRa[cite: 11]
- Cables *jumper*[cite: 12]

### GCS
- Placa Arduino MEGA 2560 R3[cite: 11]
- Protoboard de ELEGOO[cite: 11]
- 5× LEDs: Blanco, Verde, Amarillo, Rojo, Azul[cite: 11]
- Resistencias: 3× 10 kΩ, 5× 220 Ω[cite: 11]
- Buzzer pasivo[cite: 11]
- Potenciómetro[cite: 11]
- Módulo de comunicación LoRa + antena LoRa[cite: 11]
- Cables *jumper*[cite: 12]

---

## Conexiones del hardware

### SAT
- **Sensor DHT11:** `VCC` → `5V`, `GND` → `GND`, `DATA` → `Pin 2`[cite: 12]
- **Sensor HC-SR04:** `VCC` → `5V`, `GND` → `GND`, `TRIG` → `Pin 6`, `ECHO` → `Pin 7`[cite: 12]
- **Servomotor SG90:** `VCC` → `5V`, `GND` → `GND`, `SIGNAL` → `Pin 9`[cite: 12]
- **LED Verde:** Ánodo → `Pin 13`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 12]
- **LED Blanco:** Ánodo → `Pin 12`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 13]
- **LED Amarillo:** Ánodo → `Pin 5`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 13]
- **Módulo LoRa:** `GND` → `GND`, `VCC` → `5V`, `EN` → `GND`, `RXD` → divisor resistivo desde `Pin 11` (`Pin 11` → `10 kΩ` → `RXD` y `10 kΩ` a `GND`), `TXD` → `Pin 10`[cite: 13]

### GCS
- **LED Verde:** Ánodo → `Pin 13`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 13]
- **LED Blanco:** Ánodo → `Pin 7`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 13]
- **LED Amarillo:** Ánodo → `Pin 6`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 13]
- **LED Rojo:** Ánodo → `Pin 5`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 14]
- **LED Azul:** Ánodo → `Pin 12`, Cátodo → `GND` (con resistencia de 220 Ω)[cite: 11, 14]
- **Potenciómetro:** extremos a `5V` y `GND`, pata central (lectura) → `Pin A0`[cite: 14]
- **Buzzer pasivo:** Ánodo → `Pin 3`, Cátodo → `GND`[cite: 14]
- **Módulo LoRa:** `GND` → `GND`, `VCC` → `5V`, `EN` → `GND`, `RXD` → divisor resistivo desde `Pin 11` (`Pin 11` → `10 kΩ` → `RXD` y `10 kΩ` a `GND`), `TXD` → `Pin 10`[cite: 14]

---

## Scripts y tests unitarios 🐍

### SAT
- `SAT_4.ino` (o `SAT_4_Alba.ino` en la rama/versión de trabajo)[cite: 1, 15]

### GCS
- `GCS_4.ino` (o `GCS_4_Alba.ino` en la rama/versión de trabajo)[cite: 2, 15]
- `Interfaz_4.py` (o `Interfaz_4_Alba.py` en la rama/versión de trabajo)[cite: 3, 15]

### Tests unitarios
- `UNIT_COMMS_SAT.ino`[cite: 15]
- `UNIT_COMMS_GCS.ino`[cite: 15]
- `UNIT_DHT11.ino`[cite: 15]
- `UNIT_LED.ino`[cite: 15]
- `UNIT_RADAR.ino`[cite: 15]
- `UNIT_RADAR_SWEEP.ino`[cite: 15]
- `UNIT_SERVO.ino`[cite: 15]

---

## Protocolo de codificación de los mensajes 📋

Los mensajes se transmiten en texto con campos separados por `:` y terminan con el *checksum* tras el último `:`[cite: 1, 2, 16].

| Código | SAT → GCS (Python) | GCS (Python) → SAT | Estado / Alerta en GCS |
| :---: | :--- | :--- | :--- |
| **0** | `0` (*heartbeat*) | — | Sin *heartbeat* en 5 s: `0:0` / Recuperado: `0:1` |
| **1** | `1:T:H` (temperatura y humedad) | `1:P` (periodo de envío en s) | — |
| **2** | `2:0` (DHT11), `2:T` (temp), `2:H` (hum), `2:R` (radar) | `2:0` (parar envío), `2:1` (reanudar) | LED rojo + *buzzer* + alarma |
| **3** | `3:MT:MH` (o `3:-1:-1` si no hay datos) | `3:0` (media en GCS), `3:1` (media en SAT) | — |
| **4** | `4:θ:d` (ángulo y distancia radar) | `4:θ` (fijar), `4:-1` (barrido), `4:-2` (manual) | — |
| **5** | `5:X:Y:Z` (posición orbital 3D) | `5:R:i` (radio e inclinación) | — |
| **6** | `6:θ_servo` (ángulo potenciómetro) | `6:θ_servo` (ángulo manual) | — |
| **7** | — | `7:s` (pausar *s* segundos), `7:0` (reanudar) | — |

---

## Recorrido por las versiones documentado en vídeos 🎞️

- **Vídeo de la versión 1:** [Añadir enlace]
- **Vídeo de la versión 2:** [Añadir enlace]
- **Vídeo de la versión 3:** [Añadir enlace]
- **Vídeo de la versión 4 (FINAL):** [Añadir enlace]

---

## Declaración de uso de la inteligencia artificial (IA) 🤖

En este proyecto se ha utilizado la inteligencia artificial como herramienta de apoyo para estructurar código, proponer soluciones a incidencias de programación, revisar la redacción de la documentación y organizar las pruebas. Todo el código y el montaje físico han sido revisados, integrados y probados por los integrantes del grupo.
