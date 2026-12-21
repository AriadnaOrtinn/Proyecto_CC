# Proyecto CC // Sistema de Comunicación Satelital // Grupo 11 📡🛰️

Este es el proyecto de **Ciencias de la Computación** del **Grupo 11**, formado por **Simón Ferrándiz**, **Alba Segarra** y **Ariadna Ortín**.

Consiste en un sistema de comunicación entre un satélite (**SAT**) y una estación de tierra (**GCS**, siglas de *Ground Control Station*) utilizando dos placas de Arduino (una para cada componente) y una interfaz gráfica para la estación de tierra desarrollada en **Python**.

<img width="1600" height="1183" alt="WhatsApp Image 2026-12-19 at 14 43 41" src="https://github.com/user-attachments/assets/4dca1e73-3e9e-4cae-88ae-acfb87e9baf2" />

---

## Índice ℹ️

- [Características de la versión definitiva](#caracteristicas-version-definitiva)
- [Arquitectura del sistema](#arquitectura-sistema)
- [Hardware usado](#hardware-usado)
- [Conexiones del hardware](#conexiones-hardware)
- [Estructura del repositorio, scripts y tests unitarios](#estructura-repositorio-scripts-tests)
- [Requisitos y puesta en marcha](#requisitos-puesta-en-marcha)
- [Protocolo de codificación de los mensajes](#protocolo-mensajes)
- [Resolución de problemas frecuentes](#resolucion-problemas)
- [Recorrido por las versiones documentado en vídeos](#videos-versiones)
- [Declaración de uso de la inteligencia artificial (IA)](#declaracion-ia)

---

<a id="caracteristicas-version-definitiva"></a>
## Características de la versión definitiva ⭐

### Datos SAT → GCS (Interfaz gráfica de Python)
- *Heartbeat* (latido periódico del satélite).
- Temperatura y humedad.
- Medias de temperatura y humedad.
- Ángulo del servomotor y distancia detectada por el radar.
- Posición orbital 3D (`X`, `Y`, `Z`).
- Errores de lectura de los sensores de distancia, temperatura y humedad.

### Datos GCS (Interfaz gráfica de Python) → SAT
- Modificar el periodo de envío de telemetría (temperatura, humedad, medias, radar y posición orbital).
- Parar o reanudar el envío de telemetría.
- Elegir dónde se realizan los cálculos de las medias de temperatura y humedad: en el satélite o en la estación de tierra.
- Controlar el servomotor del radar: fijar un ángulo, controlarlo manualmente mediante potenciómetro o activar el barrido automático.
- Modificar los parámetros orbitales básicos de una órbita circular alrededor de la Tierra: radio e inclinación.
- Pausar temporalmente el envío de *heartbeats* durante un número de segundos indicado o reanudarlos.

### Interfaz gráfica de Python
- Gráfico cartesiano 2D de temperatura con la serie actual y su media.
- Gráfico cartesiano 2D de humedad con la serie actual y su media.
- Gráfico polar 2D de ángulo y distancia para representar los datos del radar y su servomotor.
- Gráfico cartesiano 3D de la órbita del satélite, con su trayectoria y la Tierra.
- Gráfico cartesiano 2D de latitud y longitud (*groundtrack*) del satélite en su órbita actual.
- Botones y controles para iniciar, parar o reanudar el envío de datos, modificar el periodo y controlar el contador/pausa de *heartbeats*.
- Botones y campos para controlar el servomotor del radar (fijar ángulo, modo manual con potenciómetro o barrido).
- Campos para modificar los umbrales de alerta de temperatura y humedad.
- Campos para modificar el radio y la inclinación de la órbita.
- Campo para que el controlador registre observaciones.
- Ventanas emergentes (*pop-ups*) para avisar de errores de lectura en los sensores, pérdida/recuperación de comunicación por *heartbeat* o superación de umbrales de temperatura o humedad.
- Sistema de *logging* en tres archivos:
  - `alarmas.txt`: fallos de lectura en sensores, superación de umbrales de temperatura o humedad, y fallos o recuperaciones de comunicación.
  - `observaciones.txt`: observaciones introducidas por el controlador.
  - `comandos.txt`: registro con marca de tiempo de las acciones y comandos enviados desde la interfaz.
- Una interfaz idéntica en otro fichero (`Interfaz_4_PREVIEW.py`) para poder previsualizarla y ver sus gráficos sin necesidad de conectar los arduinos.

### Aspectos extra en la placa de la GCS y el SAT
- **LED Verde:** se enciende al enviar datos de telemetría (en el SAT) y al recibirlos (en la GCS).
- **LED Blanco:** se enciende al enviar el *heartbeat* (en el SAT) y al recibirlo (en la GCS).
- **LED Amarillo:** se enciende al recibir órdenes en el SAT y al enviarlas desde la GCS.
- **LED Rojo:** se enciende en la GCS al recibir errores de lectura del sensor de temperatura/humedad o del radar.
- **LED Azul:** permanece encendido en la GCS mientras haya comunicación activa con el SAT (criterio: haber recibido un *heartbeat*, enviado cada 2,5 s, en los últimos 5 s).
- **Buzzer pasivo:** suena en la GCS a la vez que se enciende el LED rojo ante errores de lectura.

### Sistema de verificación por CHECKSUM y enlace de comunicación
- **Verificación por *checksum*:** `enviarConChecksum` suma los bytes del cuerpo del mensaje y añade el resultado al final; `verificarChecksum` recalcula la suma al recibirlo y comprueba que coincide para descartar mensajes corruptos.
- **Enlace de comunicación:** el montaje incorpora módulos LoRa con antena para enlace inalámbrico de largo alcance y bajo consumo, además de la comunicación serie entre placas y la interfaz Python. Si se utiliza LoRa, deben emplearse las versiones `SAT_FINAL_BINARY.ino` y `GCS_FINAL_BINARY.ino` (que codifican los mensajes en binario para no saturar el LoRa); si no se usa LoRa, pueden emplearse también las versiones normales `SAT_FINAL.ino` y `GCS_FINAL.ino`.
- También existen versiones por turnos por si la comunicación no funciona del todo bien: `GCS_FINAL_TURNS.ino` y `SAT_FINAL_TURNS.ino`

---

<a id="arquitectura-sistema"></a>
## Arquitectura del sistema 💻

El sistema se divide en tres partes conectadas:
1. **Satélite (SAT):** adquiere temperatura y humedad (DHT11), mide distancia con el sensor de ultrasonidos (HC-SR04) moviendo el servomotor (SG90), simula la posición orbital 3D, emite el *heartbeat* periódico y gestiona los comandos recibidos.
2. **Estación de tierra (GCS - Arduino):** actúa como enlace entre el SAT y el ordenador, gestiona los LEDs indicadores y el *buzzer*, lee el potenciómetro en modo manual y vigila el estado de comunicación mediante los *heartbeats*.
3. **Interfaz gráfica (GCS - Python / Tkinter / Matplotlib):** muestra la telemetría en tiempo real, dibuja las gráficas, gestiona alertas y *logs*, y envía las órdenes del operador.

---

<a id="hardware-usado"></a>
## Hardware usado 🖲️

### SAT
- Placa Arduino MEGA 2560 R3
- Protoboard de ELEGOO
- Sensor de temperatura y humedad DHT11
- Sensor de ultrasonidos HC-SR04
- Servomotor SG90
- 3× LEDs: Blanco, Verde, Amarillo
- Resistencias: 3× 10 kΩ, 3× 220 Ω
- Módulo de comunicación LoRa + antena LoRa
- Cables *jumper*

### GCS
- Placa Arduino MEGA 2560 R3
- Protoboard de ELEGOO
- 5× LEDs: Blanco, Verde, Amarillo, Rojo, Azul
- Resistencias: 3× 10 kΩ, 5× 220 Ω
- Buzzer pasivo
- Potenciómetro
- Módulo de comunicación LoRa + antena LoRa
- Cables *jumper*

---

<a id="conexiones-hardware"></a>
## Conexiones del hardware 🔌

### SAT
- **Sensor DHT11:** `VCC` → `5V`, `GND` → `GND`, `DATA` → `Pin 2`
- **Sensor HC-SR04:** `VCC` → `5V`, `GND` → `GND`, `TRIG` → `Pin 6`, `ECHO` → `Pin 7`
- **Servomotor SG90:** `VCC` → `5V`, `GND` → `GND`, `SIGNAL` → `Pin 9`
- **LED Verde:** Ánodo → `Pin 13`, Cátodo → `GND` (con resistencia de 220 Ω)
- **LED Blanco:** Ánodo → `Pin 12`, Cátodo → `GND` (con resistencia de 220 Ω)
- **LED Amarillo:** Ánodo → `Pin 5`, Cátodo → `GND` (con resistencia de 220 Ω)
- **Módulo LoRa:** `GND` → `GND`, `VCC` → `5V`, `EN` → `GND`, `RXD` → divisor resistivo desde `Pin 11` (`Pin 11` → `10 kΩ` → `RXD` y `10 kΩ` a `GND`), `TXD` → `Pin 10`

### GCS
- **LED Verde:** Ánodo → `Pin 13`, Cátodo → `GND` (con resistencia de 220 Ω)
- **LED Blanco:** Ánodo → `Pin 7`, Cátodo → `GND` (con resistencia de 220 Ω)
- **LED Amarillo:** Ánodo → `Pin 6`, Cátodo → `GND` (con resistencia de 220 Ω)
- **LED Rojo:** Ánodo → `Pin 5`, Cátodo → `GND` (con resistencia de 220 Ω)
- **LED Azul:** Ánodo → `Pin 12`, Cátodo → `GND` (con resistencia de 220 Ω)
- **Potenciómetro:** extremos a `5V` y `GND`, pata central (lectura) → `Pin A0`
- **Buzzer pasivo:** Ánodo → `Pin 3`, Cátodo → `GND`
- **Módulo LoRa:** `GND` → `GND`, `VCC` → `5V`, `EN` → `GND`, `RXD` → divisor resistivo desde `Pin 11` (`Pin 11` → `10 kΩ` → `RXD` y `10 kΩ` a `GND`), `TXD` → `Pin 10`

---

<a id="estructura-repositorio-scripts-tests"></a>
## Estructura del repositorio, scripts y tests unitarios 🐍

```text
Proyecto_CC/
├── README.md
├── SAT_FINAL.ino              # Código principal del satélite (sin codificación binaria para LoRa)
├── SAT_FINAL_BINARY.ino       # Código principal del satélite con codificación en binario (para LoRa)
├── GCS_FINAL.ino              # Código principal de la estación de tierra (sin codificación binaria para LoRa)
├── GCS_FINAL_BINARY.ino       # Código principal de la estación de tierra con codificación en binario (para LoRa)
├── Interfaz_4.py              # Interfaz gráfica en Python
├── tierra.jpg                 # Textura/mapa usado en Órbita 3D y Groundtrack
├── UNIT/                      # Tests unitarios para pruebas por módulo de hardware y comunicaciones
│   ├── UNIT_COMMS_SAT.ino
│   ├── UNIT_COMMS_GCS.ino
│   ├── UNIT_DHT11.ino
│   ├── UNIT_LED.ino
│   ├── UNIT_RADAR.ino
│   ├── UNIT_RADAR_SWEEP.ino
│   └── UNIT_SERVO.ino
├── alarmas.txt                # Generados al ejecutar la interfaz
├── observaciones.txt
└── comandos.txt
```

---

<a id="requisitos-puesta-en-marcha"></a>
## Requisitos y puesta en marcha

### Librerías necesarias
- **Arduino IDE:** `DHT sensor library` (Adafruit), `Servo` y `SoftwareSerial` (además de las librerías del módulo LoRa si se emplean).
- **Python 3:** `pyserial`, `numpy` y `matplotlib` (`tkinter` suele venir incluido con la instalación estándar de Python).

```bash
pip install pyserial numpy matplotlib
```

### Pasos para ejecutar el sistema
1. Carga el código del satélite en la placa Arduino del SAT y el de la estación de tierra en la placa de la GCS:
   - **Con LoRa:** usa `SAT_FINAL_BINARY.ino` en el SAT y `GCS_FINAL_BINARY.ino` en la GCS.
   - **Sin LoRa:** puedes usar `SAT_FINAL.ino` y `GCS_FINAL.ino` (o también las versiones `*_BINARY.ino` si aplican).
2. Cierra el Monitor Serie del Arduino IDE antes de ejecutar la interfaz para evitar que el puerto serie quede bloqueado.
3. Revisa el puerto serie configurado en el script de Python (por ejemplo `COM11` en Windows o `/dev/ttyUSB...` en Linux/macOS) y la presencia de `tierra.jpg` en la misma carpeta.
4. Ejecuta la interfaz gráfica y pulsa **Iniciar**:

```bash
python Interfaz_4.py
```

---

<a id="protocolo-mensajes"></a>
## Protocolo de codificación de los mensajes 📋

Los mensajes se transmiten en texto con campos separados por `:` y terminan con el *checksum* tras el último `:`.

| Código | SAT → GCS (Python) | GCS (Python) → SAT | Estado / Alerta en GCS |
| :---: | :--- | :--- | :--- |
| **0** | `0` (*heartbeat*) | — | Sin *heartbeat* en 5 s: `0:0` / Recuperado: `0:1` |
| **1** | `1:T:H` (temperatura y humedad) | `1:P` (periodo de envío en s) | — |
| **2** | `2:0` (DHT11), `2:T` (temp), `2:H` (hum), `2:R` (radar) | `2:0` (parar envío), `2:1` (reanudar) | LED rojo + *buzzer* + alarma |
| **3** | `3:MT:MH` (o `3:-1:-1` si no hay datos) | `3:0` (media en GCS), `3:1` (media en SAT) | — |
| **4** | `4:θ:d` (ángulo y distancia radar) | `4:θ` (fijar), `4:-1` (barrido), `4:-2` (manual) | — |
| **5** | `5:X:Y:Z` (posición orbital 3D) | `5:R:i` (radio e inclinación) | — |
| **6** | — | `6:θ_servo` (ángulo manual) | — |

Una vez montado el/los mensaje/s, como se ha especificado antes, se pasan a binario para no saturar el LoRa (en las versiones `*_BINARY.ino`).

---

<a id="resolucion-problemas"></a>
## Resolución de problemas frecuentes

- **Error al abrir el puerto serie en Python:** suele ocurrir porque el Monitor Serie del Arduino IDE está abierto o el puerto (`COM...` / `/dev/...`) es distinto al configurado en el script. Cierra otras conexiones al puerto y comprueba el nombre asignado por el sistema operativo.
- **Errores de lectura en DHT11 o radar (`2:T`, `2:H`, `2:0`, `2:R`):** revisa las conexiones `5V`/`GND`/señal, el tiempo de estabilización del DHT11 o posibles obstáculos/fuera de rango (`0–50 cm`) en el sensor de ultrasonidos.

---

<a id="videos-versiones"></a>
## Recorrido por las versiones documentado en vídeos 🎞️

- [**Vídeo de la versión 1**](https://www.youtube.com/watch?v=EAymErKZG9A)
- [**Vídeo de la versión 2**](https://www.youtube.com/watch?v=waNqrN2JaJw)
- [**Vídeo de la versión 3**](https://www.youtube.com/watch?v=DOME02hsSDQ)
- [**Vídeo de la versión 4 (FINAL)**](https://youtu.be/GWU01zIA7Bo?si=WS952xlUpAO4NcYC)

---

<a id="declaracion-ia"></a>
## Declaración de uso de la inteligencia artificial (IA) 🤖

En este proyecto se ha utilizado la inteligencia artificial como herramienta de apoyo para estructurar código, proponer soluciones a incidencias de programación, revisar la redacción de la documentación y organizar las pruebas. Todo el código y el montaje físico han sido revisados, integrados y probados por los integrantes del grupo.
