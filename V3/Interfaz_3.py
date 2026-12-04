# ==========================================
# SECCIÓN 1: LIBRERÍAS Y CONFIGURACIÓN INICIAL
# ==========================================
import serial
from tkinter import *
import threading
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import messagebox
import time
import numpy as np
from collections import deque

device = 'COM11' 
mySerial = serial.Serial(device, 9600)
nuevaLinea = False
linea = ""
trozos = []

MEDIA_EN_SAT = False    

UMBRAL_TEMP = 30.0
UMBRAL_HUM = 80.0

# ==========================================
# SECCIÓN 2: HILO DE RECEPCIÓN SERIE
# ==========================================
def recepcion():
    global linea
    global nuevaLinea
    while True:
        if mySerial.in_waiting > 0:
            linea = mySerial.readline().decode('utf-8').rstrip()
            print(linea)
            nuevaLinea = True

def actualizar():
    global linea
    global nuevaLinea
    global trozos
    if nuevaLinea == True:
        trozos = linea.split(':')
        nuevaLinea = False

grafica_creada = False
canvas = None
ax = None
linea_grafica = None
linea_media = None

canvas_hum = None
ax_hum = None
linea_grafica_hum = None
linea_media_hum = None

canvas_radar = None
linea_rastro = None
linea_actual = None

# Variables para la gráfica de órbita (Código 5)
canvas_orbit = None
ax_orbit = None
linea_orbita = None
punto_orbita = None

# ==========================================
# SECCIÓN 3: INICIALIZACIÓN DE GRÁFICAS Y BUCLE VISUAL
# ==========================================
def AClick():
    global grafica_creada, canvas, ax, linea_grafica, linea_media
    global canvas_hum, ax_hum, linea_grafica_hum, linea_media_hum
    global canvas_radar, linea_rastro, linea_actual
    global canvas_orbit, ax_orbit, linea_orbita, punto_orbita
    
    IniciarButton.config(state=DISABLED)   
    threadRecepcion = threading.Thread(target=recepcion, daemon=True)
    threadRecepcion.start()
    
    if not grafica_creada:
        tituloInicio.grid_forget()          
        
        # Gráfica de Temperatura (Columnas 0-2)
        fig = Figure(figsize=(2.8, 3), dpi=100)
        canvas = FigureCanvasTkAgg(fig, master=window)
        canvas.get_tk_widget().grid(row=0, column=0, columnspan=3, padx=2, pady=8, sticky=N+S+E+W)   
        ax = fig.add_subplot(111)
        ax.set_xlim(0, 100)
        ax.set_ylim(10, 50)
        ax.set_xlabel("Tiempo", fontsize=8)
        ax.set_ylabel("Temp (°C)", fontsize=8)
        linea_grafica, = ax.plot([], [],color="#D01043", label="Temp (°C)")
        linea_media, = ax.plot([], [], color='#E090A5', linewidth=2, label="Media T")
        ax.legend(loc='upper left', fontsize='xx-small')

        # Gráfica de Humedad (Columnas 3-5)
        fig_hum = Figure(figsize=(2.8, 3), dpi=100)
        canvas_hum = FigureCanvasTkAgg(fig_hum, master=window)
        canvas_hum.get_tk_widget().grid(row=0, column=3, columnspan=3, padx=2, pady=8, sticky=N+S+E+W)   
        ax_hum = fig_hum.add_subplot(111)
        ax_hum.set_xlim(0, 100)
        ax_hum.set_ylim(0, 100)
        ax_hum.set_xlabel("Tiempo", fontsize=8)
        ax_hum.set_ylabel("Humedad (%)", fontsize=8)
        linea_grafica_hum, = ax_hum.plot([], [], color='#D01043', label="Hum (%)")
        linea_media_hum, = ax_hum.plot([], [], color='#E090A5', linewidth=2, label="Media H")
        ax_hum.legend(loc='upper left', fontsize='xx-small')

        # Gráfica Radar de Ultrasonido (Columnas 6-8)
        DIST_MAX = 50
        fig_radar = plt.Figure(figsize=(2.8, 3))
        ax_radar = fig_radar.add_subplot(111, projection='polar')
        ax_radar.set_title("Radar", fontsize=9)
        ax_radar.set_thetamin(0)
        ax_radar.set_thetamax(180)
        ax_radar.set_ylim(0, DIST_MAX)
        ax_radar.set_rlabel_position(0)
        ax_radar.set_thetagrids(range(0, 180, 45))
        ax_radar.set_yticks(range(0, DIST_MAX + 1, 25))
        ax_radar.grid(True, color='lightgray')

        linea_rastro, = ax_radar.plot([], [], color='#7B8FBF', linewidth=1.5)
        linea_actual, = ax_radar.plot([], [], color='#1A4CC2', linewidth=2, marker='o')

        canvas_radar = FigureCanvasTkAgg(fig_radar, master=window)
        canvas_radar.get_tk_widget().grid(row=0, column=6, columnspan=3, padx=2, pady=8, sticky=N+S+E+W)   

        # Gráfica Órbita XY (Columnas 9-11)[cite: 27]
        R_EARTH = 6371000
        fig_orbit = plt.Figure(figsize=(2.8, 3))
        ax_orbit = fig_orbit.add_subplot(111)
        ax_orbit.set_title("Órbita XY", fontsize=9)
        earth_circle = plt.Circle((0, 0), R_EARTH, color='orange', fill=False, label='Tierra')
        ax_orbit.add_artist(earth_circle)
        ax_orbit.set_xlim(-7e6, 7e6)
        ax_orbit.set_ylim(-7e6, 7e6)
        ax_orbit.set_aspect('equal', 'box')
        ax_orbit.set_xlabel('X (m)', fontsize=8)
        ax_orbit.set_ylabel('Y (m)', fontsize=8)
        linea_orbita, = ax_orbit.plot([], [], color='blue', linewidth=1, label='Órbita')
        punto_orbita = ax_orbit.scatter([], [], color='red', s=30, label='Satélite')
        ax_orbit.legend(loc='upper right', fontsize='xx-small')
        ax_orbit.grid(True)

        canvas_orbit = FigureCanvasTkAgg(fig_orbit, master=window)
        canvas_orbit.get_tk_widget().grid(row=0, column=9, columnspan=3, padx=2, pady=8, sticky=N+S+E+W)

        grafica_creada = True

    i = 0
    temperaturas = []
    humedades = []
    eje_x = []
    medias_x = []     
    medias_y = [] 
    medias_hum_x = []
    medias_hum_y = []

    ultimas_temp = deque(maxlen=10)
    ultimas_hum = deque(maxlen=10)

    # Listas para almacenar el rastro de la órbita (Código 5)
    x_orbit_vals = []
    y_orbit_vals = []

    ultima_alerta_temp = 0
    ultima_alerta_hum = 0
    INTERVALO_ALERTA = 100 

    MAX_RASTRO = 15
    angulos_radar = []
    distancias_radar = []

    def actualizar_radar(angulo_grados, distancia):
        angulo = np.radians(angulo_grados)
        angulos_radar.append(angulo)
        distancias_radar.append(distancia)
        del angulos_radar[:-MAX_RASTRO]
        del distancias_radar[:-MAX_RASTRO]

        linea_rastro.set_data(angulos_radar, distancias_radar)
        linea_actual.set_data([0, angulo], [0, distancia])
        canvas_radar.draw_idle()

    while True:
        if nuevaLinea == True:
            actualizar()
            if len(trozos) > 0:
                try:
                    codigo = int(trozos[0])
                except ValueError:
                    window.update()
                    continue

                if codigo == 0:
                    pass 

                elif codigo == 1:
                    try:
                        if len(trozos) >= 3:
                            temp_val = float(trozos[1])
                            hum_val = float(trozos[2])

                            eje_x.append(i)
                            temperaturas.append(temp_val)
                            humedades.append(hum_val)
                            
                            ultimas_temp.append(temp_val)
                            ultimas_hum.append(hum_val)

                            i = i + 1
                            
                            linea_grafica.set_data(eje_x, temperaturas)
                            ax.set_xlim(0, max(100, i))

                            linea_grafica_hum.set_data(eje_x, humedades)
                            ax_hum.set_xlim(0, max(100, i))

                            if not MEDIA_EN_SAT and len(ultimas_temp) > 0:                         
                                medias_x.append(i - 1)                               
                                medias_y.append(sum(ultimas_temp) / len(ultimas_temp))         
                                linea_media.set_data(medias_x, medias_y)             

                            if not MEDIA_EN_SAT and len(ultimas_hum) > 0:
                                medias_hum_x.append(i - 1)
                                medias_hum_y.append(sum(ultimas_hum) / len(ultimas_hum))
                                linea_media_hum.set_data(medias_hum_x, medias_hum_y)

                            canvas.draw()
                            canvas_hum.draw()

                            if temp_val > UMBRAL_TEMP:
                                if time.time() - ultima_alerta_temp >= INTERVALO_ALERTA:
                                    messagebox.showwarning("ALERTA", f"¡Temperatura máxima superada! ({temp_val} °C > {UMBRAL_TEMP} °C)")
                                    ultima_alerta_temp = time.time()    
                            else:
                                ultima_alerta_temp = 0                  
                
                            if hum_val > UMBRAL_HUM:
                                if time.time() - ultima_alerta_hum >= INTERVALO_ALERTA:
                                    messagebox.showwarning("ALERTA", f"¡Humedad máxima superada! ({hum_val} % > {UMBRAL_HUM} %)")
                                    ultima_alerta_hum = time.time()
                            else:
                                ultima_alerta_hum = 0

                    except (ValueError, IndexError):
                        pass

                elif codigo == 2:
                    if len(trozos) > 1:
                        err = trozos[1]
                        if err == '0':
                            messagebox.showwarning("Error", "Error con datos de temperatura y humedad")
                        elif err == 'T':
                            messagebox.showwarning("Error", "Error con datos de temperatura")
                        elif err == 'H':                                    
                            messagebox.showwarning("Error", "Error con datos de humedad")

                elif codigo == 3 and MEDIA_EN_SAT:                        
                    try:                                                     
                        mediaT = float(trozos[1])
                        mediaH = float(trozos[2])
                        
                        medias_x.append(max(i - 1, 0))                       
                        medias_y.append(mediaT)                               
                        linea_media.set_data(medias_x, medias_y)

                        medias_hum_x.append(max(i - 1, 0))
                        medias_hum_y.append(mediaH)
                        linea_media_hum.set_data(medias_hum_x, medias_hum_y)

                        canvas.draw()
                        canvas_hum.draw()
                    except (ValueError, IndexError):                         
                        pass                        

                elif codigo == 4:   
                    try:
                        angulo = float(trozos[1])       
                        distancia = float(trozos[2])
                        if 0 <= distancia <= 50:
                            actualizar_radar(angulo, distancia)
                    except (ValueError, IndexError):
                        pass

                elif codigo == 5: # Interpretación de la posición orbital (Código 5)
                    try:
                        x_pos = float(trozos[1])
                        y_pos = float(trozos[2])
                        
                        x_orbit_vals.append(x_pos)
                        y_orbit_vals.append(y_pos)
                        
                        # Mantener un rastro limitado de puntos en la órbita
                        if len(x_orbit_vals) > 150:
                            x_orbit_vals.pop(0)
                            y_orbit_vals.pop(0)
                            
                        linea_orbita.set_data(x_orbit_vals, y_orbit_vals)
                        punto_orbita.set_offsets([[x_pos, y_pos]])
                        canvas_orbit.draw_idle()
                    except (ValueError, IndexError):
                        pass

        window.update() 

# ==========================================
# SECCIÓN 4: ACCIONES Y COMANDOS DE INTERFAZ
# ==========================================
def BClick ():
    mySerial.write("2:0\n".encode('utf-8'))
    
def CClick ():
    mySerial.write("2:1\n".encode('utf-8'))

def MSClick():   
    global MEDIA_EN_SAT                      
    MEDIA_EN_SAT = True                      
    mySerial.write("3:1\n".encode('utf-8'))

def MPClick():  
    global MEDIA_EN_SAT                      
    MEDIA_EN_SAT = False                       
    mySerial.write("3:0\n".encode('utf-8'))
    
def DFClick():
    mySerial.write("4:-1\n".encode('utf-8')) 

def leer_numero(entrada, nombre):
    try:
        return float(entrada.get().replace(',', '.'))
    except ValueError:
        messagebox.showerror("Error", f"Introduce un número válido en: {nombre}")
        return None

def PeriodoTHClick():
    valor = leer_numero(entryPeriodoTH, "Periodo temp/hum")
    if valor is None: return
    if valor <= 0:
        messagebox.showerror("Error", "El periodo debe ser mayor que 0")
        return
    mySerial.write(f"1:{valor}\n".encode('utf-8')) 

def OrientacionClick():
    valor = leer_numero(entryOrientacion, "Orientación del sensor")
    if valor is None: return
    if valor < 0 or valor > 180:
        messagebox.showerror("Error", "La orientación debe estar entre 0 y 180 grados")
        return
    mySerial.write(f"4:{int(valor)}\n".encode('utf-8'))

def UmbralTempClick():
    global UMBRAL_TEMP
    valor = leer_numero(entryUmbralTemp, "Umbral Temperatura")
    if valor is None: return
    UMBRAL_TEMP = valor
    messagebox.showinfo("Configuración", f"Umbral de temperatura establecido a {UMBRAL_TEMP} °C")

def UmbralHumClick():
    global UMBRAL_HUM
    valor = leer_numero(entryUmbralHum, "Umbral Humedad")
    if valor is None: return
    UMBRAL_HUM = valor
    messagebox.showinfo("Configuración", f"Umbral de humedad establecido a {UMBRAL_HUM} %")

# ==========================================
# SECCIÓN 5: INTERFAZ GRÁFICA PRINCIPAL (TKINTER)
# ==========================================
window = Tk()
window.title("Estación de Control Terrestre (GCS)")
window.geometry("1200x750")   
window.minsize(1050, 700)     
window.rowconfigure(0, weight=1)                
window.rowconfigure(1, weight=0, minsize=90)    
window.rowconfigure(2, weight=0, minsize=80)    

for c in range(12):
    window.columnconfigure(c, weight=1, uniform="col")

tituloInicio = Label(window, text="Pulse INICIAR para mostrar gráficas", font=("Courier", 20, "italic"))
tituloInicio.grid(row=0, column=0, columnspan=12, padx=5, pady=5, sticky=N + S + E + W)

IniciarButton = Button(window, text="Iniciar", bg='#C6A846', fg="black", command=AClick, wraplength=120)
IniciarButton.grid(row=1, column=0, columnspan=2, padx=6, pady=8, sticky=N + S + E + W)
PararButton = Button(window, text="Parar", bg="#6E6C51", fg="black", command=BClick, wraplength=120)
PararButton.grid(row=1, column=2, columnspan=2, padx=6, pady=8, sticky=N + S + E + W)
ReanudarButton = Button(window, text="Reanudar", bg='#D0AFD8', fg="black", command=CClick, wraplength=120)
ReanudarButton.grid(row=1, column=4, columnspan=2, padx=6, pady=8, sticky=N + S + E + W)
DesfijarButton = Button(window, text="Desfijar Servomotor (Barrido)", bg='#7B8FBF', fg="black", command=DFClick, wraplength=120)
DesfijarButton.grid(row=1, column=6, columnspan=2, padx=6, pady=8, sticky=N + S + E + W)

MediaSATButton = Button(window, text="Calcular medias en SAT", bg='#E090A5', fg="black", command=MSClick, wraplength=120)
MediaSATButton.grid(row=1, column=8, columnspan=2, padx=6, pady=8, sticky=N + S + E + W)
MediaPYButton = Button(window, text="Calcular medias en estación", bg="#F1BDCB", fg="black", command=MPClick, wraplength=120)
MediaPYButton.grid(row=1, column=10, columnspan=2, padx=6, pady=8, sticky=N + S + E + W)

def crear_control(columna, columnspan, titulo, comando):
    marco = LabelFrame(window, text=titulo)
    marco.grid(row=2, column=columna, columnspan=columnspan, padx=4, pady=8, sticky=N + S + E + W)
    entrada = Entry(marco, width=6, justify=CENTER)
    entrada.pack(side=LEFT, padx=4, pady=8, expand=True)
    Button(marco, text="Aplicar", command=comando).pack(side=LEFT, padx=4, pady=8, expand=True)
    return entrada

entryPeriodoTH = crear_control(0, 3, "Periodo T/H (s)", PeriodoTHClick)
entryUmbralTemp = crear_control(3, 3, "Max Temp (°C)", UmbralTempClick)
entryUmbralHum = crear_control(6, 3, "Max Hum (%)", UmbralHumClick)
entryOrientacion = crear_control(9, 3, "Ángulo (0-180°)", OrientacionClick)

window.mainloop()