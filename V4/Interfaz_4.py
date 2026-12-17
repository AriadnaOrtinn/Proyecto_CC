# ==========================================
# SECCIÓN 1: LIBRERÍAS Y CONFIGURACIÓN INICIAL
# ==========================================
import os
import sys
import time
import queue
import threading
from collections import deque
from datetime import datetime

# Comunicación serie e interfaz gráfica
import serial
from tkinter import *
from tkinter import messagebox

# Cálculo numérico y gráficas Matplotlib
import numpy as np
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Ruta absoluta de la carpeta donde se encuentra este script
CARPETA_ACTUAL = os.path.dirname(os.path.abspath(__file__))
RUTA_TIERRA_JPG = os.path.join(CARPETA_ACTUAL, "tierra.jpg")

# Configuración del puerto serie
device = 'COM5'
try:
    mySerial = serial.Serial(device, 9600, timeout=1)
except serial.SerialException as e:
    root_tmp = Tk()
    root_tmp.withdraw()
    messagebox.showerror(
        "Error de puerto serie",
        f"No se pudo abrir el puerto {device}.\n"
        f"Cierra el Monitor Serie de Arduino u otros programas que usen {device} y vuelve a intentarlo.\n\n"
        f"Detalle: {e}"
    )
    root_tmp.destroy()
    sys.exit(1)

cola_lineas = queue.Queue()
nuevaLinea = False
linea = ""
trozos = []

# Flags y umbrales iniciales de telemetría
MEDIA_EN_SAT = False
MODO_MANUAL_SERVO = False
ultimo_angulo_manual_ui = None
UMBRAL_TEMP = 30.0
UMBRAL_HUM = 80.0

# Parámetros orbitales actuales en GCS y banderas para limpiar gráficas
LIMITE_BASE_GRID = 7e6
MARGEN_GRID = 1e6
limite_actual_grid = LIMITE_BASE_GRID
reiniciar_trayectoria_orbita = False
reiniciar_graficas_th = False

# Variables globales de estado de las gráficas
grafica_creada = False
canvas = None
ax = None
linea_grafica = None
linea_media = None
linea_max_temp = None

canvas_hum = None
ax_hum = None
linea_grafica_hum = None
linea_media_hum = None
linea_max_hum = None

canvas_radar = None
linea_rastro = None
linea_actual = None

canvas_orbit = None
ax_orbit = None
linea_orbita_frente = None
linea_orbita_trasera = None
punto_orbita_frente = None
punto_orbita_trasera = None
estado_camara_orbita = {
    "arrastrando": False,
    "x_prev": 0,
    "y_prev": 0,
    "elev": 20.0,
    "azim": 45.0
}

canvas_gt = None
ax_gt = None
linea_gt = None
punto_gt = None


# ==========================================
# SECCIÓN 2: FUNCIONES DE LOGGING, SERIE Y VISTAS
# ==========================================
def inicializar_logs():
    for nombre_archivo in ("comandos.txt", "alarmas.txt", "observaciones.txt"):
        ruta_completa = os.path.join(CARPETA_ACTUAL, nombre_archivo)
        with open(ruta_completa, "w", encoding="utf-8") as f:
            pass

inicializar_logs()

def registrar_log(nombre_archivo, mensaje):
    ruta_completa = os.path.join(CARPETA_ACTUAL, nombre_archivo)
    tiempo_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(ruta_completa, "a", encoding="utf-8") as f:
        f.write(f"{mensaje} - {tiempo_actual}\n")

def recepcion():
    global linea
    global nuevaLinea
    while True:
        try:
            if mySerial.is_open and mySerial.in_waiting > 0:
                linea_recibida = mySerial.readline().decode('utf-8', errors='replace').rstrip()
                if linea_recibida:
                    print(linea_recibida)
                    cola_lineas.put(linea_recibida)
                    linea = linea_recibida
                    nuevaLinea = True
        except serial.SerialException:
            break

def actualizar():
    global linea
    global nuevaLinea
    global trozos
    if not cola_lineas.empty():
        linea = cola_lineas.get()
        trozos = linea.split(':')
        nuevaLinea = cola_lineas.empty()
        return True
    nuevaLinea = False
    return False

def set_datos_3d(artista, xs, ys, zs):
    artista.set_data_3d(
        np.asarray(xs, dtype=float),
        np.asarray(ys, dtype=float),
        np.asarray(zs, dtype=float)
    )

def xyz_a_lat_lon(x_val, y_val, z_val):
    radio = np.sqrt(x_val**2 + y_val**2 + z_val**2)
    if radio == 0:
        return 0.0, 0.0
    lat_deg = np.degrees(np.arcsin(np.clip(z_val / radio, -1.0, 1.0)))
    lon_deg = np.degrees(np.arctan2(y_val, x_val))
    return lat_deg, lon_deg

def configurar_mapa_gt(ax_2d):
    ax_2d.set_facecolor('#EDF3F8')
    tiene_imagen = False
    if os.path.exists(RUTA_TIERRA_JPG):
        try:
            imagen_tierra = plt.imread(RUTA_TIERRA_JPG)
            ax_2d.imshow(
                imagen_tierra,
                extent=[-180, 180, -90, 90],
                aspect='auto',
                zorder=0
            )
            tiene_imagen = True
        except Exception as e:
            print(f"Aviso: no se pudo cargar {RUTA_TIERRA_JPG}: {e}")

    for lat_deg in (-60, -30, 0, 30, 60):
        ax_2d.axhline(
            lat_deg,
            color='#F8FAFC' if tiene_imagen else ('#52657A' if lat_deg == 0 else '#C2D0DF'),
            linewidth=0.9 if lat_deg == 0 else 0.5,
            linestyle='-' if lat_deg == 0 else ':',
            alpha=0.65,
            zorder=1
        )
    for lon_deg in range(-180, 181, 30):
        ax_2d.axvline(
            lon_deg,
            color='#F8FAFC' if tiene_imagen else '#C2D0DF',
            linewidth=0.5,
            linestyle=':',
            alpha=0.55,
            zorder=1
        )

def construir_textura_esfera_tierra(u_vals, v_vals):
    """Construye un array RGBA/RGB alineado con la malla (len(u), len(v)) a partir de tierra.jpg."""
    if not os.path.exists(RUTA_TIERRA_JPG):
        return None
    try:
        img = plt.imread(RUTA_TIERRA_JPG)
        img_arr = np.asarray(img)
        if img_arr.dtype == np.uint8:
            img_norm = img_arr.astype(np.float32) / 255.0
        else:
            img_norm = img_arr.astype(np.float32)
            if img_norm.max() > 1.0:
                img_norm = img_norm / 255.0
        img_norm = np.clip(img_norm, 0.0, 1.0)

        if img_norm.ndim == 2:
            img_norm = np.stack([img_norm] * 3, axis=-1)
        elif img_norm.shape[2] > 3:
            img_norm = img_norm[:, :, :3]

        alto_img, ancho_img, _ = img_norm.shape
        # u en [-pi, pi] -> columna [0, ancho_img - 1]
        lon_norm = (u_vals + np.pi) / (2.0 * np.pi)
        cols = np.clip(np.round(lon_norm * (ancho_img - 1)).astype(int), 0, ancho_img - 1)

        # v en [0, pi] (0 = polo norte arriba en imagen, pi = polo sur abajo en imagen)
        lat_norm = v_vals / np.pi
        rows = np.clip(np.round(lat_norm * (alto_img - 1)).astype(int), 0, alto_img - 1)

        # indexado avanzado para obtener forma (len(u), len(v), 3)
        textura = img_norm[rows[None, :], cols[:, None]]
        return textura
    except Exception as e:
        print(f"Aviso: no se pudo aplicar {RUTA_TIERRA_JPG} en la esfera 3D: {e}")
        return None

def vector_camara_3d(elev_deg, azim_deg):
    elev = np.radians(elev_deg)
    azim = np.radians(azim_deg)
    vx = np.cos(elev) * np.cos(azim)
    vy = np.cos(elev) * np.sin(azim)
    vz = np.sin(elev)
    v = np.array([vx, vy, vz], dtype=float)
    norma = np.linalg.norm(v)
    return v / norma if norma > 0 else np.array([1.0, 0.0, 0.0])

def esta_oculto_por_esfera(punto_xyz, dir_camara, radio_esfera=6371000.0):
    p = np.array(punto_xyz, dtype=float)
    d = dir_camara
    t_proj = -np.dot(p, d)
    if t_proj <= 0:
        return False
    punto_mas_cercano = p + t_proj * d
    return np.linalg.norm(punto_mas_cercano) < radio_esfera

def separar_frente_y_trasera_3d(xs, ys, zs, radio_esfera=6371000.0):
    if not xs:
        return [], [], [], [], [], []
    dir_cam = vector_camara_3d(estado_camara_orbita["elev"], estado_camara_orbita["azim"])
    fx, fy, fz = [], [], []
    bx, by, bz = [], [], []

    for px, py, pz in zip(xs, ys, zs):
        if np.isnan(px) or np.isnan(py) or np.isnan(pz):
            fx.append(np.nan); fy.append(np.nan); fz.append(np.nan)
            bx.append(np.nan); by.append(np.nan); bz.append(np.nan)
            continue
        if esta_oculto_por_esfera((px, py, pz), dir_cam, radio_esfera):
            bx.append(px); by.append(py); bz.append(pz)
            fx.append(np.nan); fy.append(np.nan); fz.append(np.nan)
        else:
            fx.append(px); fy.append(py); fz.append(pz)
            bx.append(np.nan); by.append(np.nan); bz.append(np.nan)

    return fx, fy, fz, bx, by, bz

def interpolar_arco_3d(p1, p2, num_puntos=20):
    v1 = np.array(p1, dtype=float)
    v2 = np.array(p2, dtype=float)
    r1 = np.linalg.norm(v1)
    r2 = np.linalg.norm(v2)

    if r1 == 0 or r2 == 0:
        return [p2[0]], [p2[1]], [p2[2]]

    u1 = v1 / r1
    u2 = v2 / r2
    dot = np.clip(np.dot(u1, u2), -1.0, 1.0)
    omega = np.arccos(dot)

    if omega < 1e-6:
        return [p2[0]], [p2[1]], [p2[2]]

    sin_omega = np.sin(omega)
    t_vals = np.linspace(0, 1, num_puntos)[1:]
    xs, ys, zs = [], [], []

    for t in t_vals:
        direccion = (np.sin((1 - t) * omega) * u1 + np.sin(t * omega) * u2) / sin_omega
        radio = (1 - t) * r1 + t * r2
        punto = direccion * radio
        xs.append(punto[0])
        ys.append(punto[1])
        zs.append(punto[2])

    return xs, ys, zs

def actualizar_grid_orbita(ax_3d, radio_orbita=0.0):
    global limite_actual_grid
    limite_actual_grid = max(LIMITE_BASE_GRID, float(radio_orbita) + MARGEN_GRID)
    ax_3d.set_xlim(-limite_actual_grid, limite_actual_grid)
    ax_3d.set_ylim(-limite_actual_grid, limite_actual_grid)
    ax_3d.set_zlim(-limite_actual_grid, limite_actual_grid)

def configurar_camara_orbita(ax_3d, canvas_3d):
    ax_3d.disable_mouse_rotation()
    ax_3d.view_init(elev=estado_camara_orbita["elev"], azim=estado_camara_orbita["azim"], roll=0)

    def al_pulsar(evento):
        if evento.inaxes == ax_3d and evento.button == 1:
            estado_camara_orbita["arrastrando"] = True
            estado_camara_orbita["x_prev"] = evento.x
            estado_camara_orbita["y_prev"] = evento.y

    def al_soltar(evento):
        if evento.button == 1:
            estado_camara_orbita["arrastrando"] = False

    def al_mover(evento):
        if not estado_camara_orbita["arrastrando"] or evento.x is None or evento.y is None:
            return

        dx = evento.x - estado_camara_orbita["x_prev"]
        dy = evento.y - estado_camara_orbita["y_prev"]
        estado_camara_orbita["x_prev"] = evento.x
        estado_camara_orbita["y_prev"] = evento.y

        estado_camara_orbita["azim"] = (estado_camara_orbita["azim"] - dx * 0.5) % 360
        estado_camara_orbita["elev"] = np.clip(estado_camara_orbita["elev"] - dy * 0.5, -89.0, 89.0)

        ax_3d.view_init(elev=estado_camara_orbita["elev"], azim=estado_camara_orbita["azim"], roll=0)
        ax_3d.set_xlim(-limite_actual_grid, limite_actual_grid)
        ax_3d.set_ylim(-limite_actual_grid, limite_actual_grid)
        ax_3d.set_zlim(-limite_actual_grid, limite_actual_grid)
        canvas_3d.draw_idle()

    canvas_3d.mpl_connect("button_press_event", al_pulsar)
    canvas_3d.mpl_connect("button_release_event", al_soltar)
    canvas_3d.mpl_connect("motion_notify_event", al_mover)

def mostrar_grafica(opcion):
    if not grafica_creada:
        return

    graficas = {
        "Temperatura": canvas,
        "Humedad": canvas_hum,
        "Radar": canvas_radar,
        "Órbita 3D": canvas_orbit,
        "Groundtrack": canvas_gt
    }

    for lienzo in graficas.values():
        lienzo.get_tk_widget().grid_remove()

    if opcion == "Todas":
        window.rowconfigure(1, weight=1, minsize=140)
        window.rowconfigure(2, weight=1, minsize=140)
        posiciones_todas = [
            (canvas, 1, 0, 4),
            (canvas_hum, 1, 4, 4),
            (canvas_radar, 1, 8, 4),
            (canvas_orbit, 2, 0, 6),
            (canvas_gt, 2, 6, 6),
        ]
        for lienzo, fila, col, span in posiciones_todas:
            eje = lienzo.figure.axes[0]
            eje.title.set_fontsize(10)
            leyenda = eje.get_legend()
            if leyenda is not None:
                for texto in leyenda.get_texts():
                    texto.set_fontsize(8.5)
            lienzo.get_tk_widget().grid(
                row=fila, rowspan=1, column=col, columnspan=span,
                padx=2, pady=4, sticky=N+S+E+W)
            lienzo.draw_idle()
    else:
        window.rowconfigure(1, weight=1, minsize=140)
        window.rowconfigure(2, weight=1, minsize=140)
        lienzo = graficas[opcion]
        eje = lienzo.figure.axes[0]
        eje.title.set_fontsize(14)
        leyenda = eje.get_legend()
        if leyenda is not None:
            for texto in leyenda.get_texts():
                texto.set_fontsize(10.5)
        lienzo.get_tk_widget().grid(
            row=1, rowspan=2, column=0, columnspan=12,
            padx=8, pady=8, sticky=N+S+E+W)
        lienzo.draw_idle()


# ==========================================
# SECCIÓN 3: INICIALIZACIÓN DE GRÁFICAS Y BUCLE VISUAL
# ==========================================
def AClick():
    global grafica_creada, canvas, ax, linea_grafica, linea_media, linea_max_temp
    global canvas_hum, ax_hum, linea_grafica_hum, linea_media_hum, linea_max_hum
    global canvas_radar, linea_rastro, linea_actual
    global canvas_orbit, ax_orbit
    global linea_orbita_frente, linea_orbita_trasera, punto_orbita_frente, punto_orbita_trasera
    global canvas_gt, ax_gt, linea_gt, punto_gt
    global reiniciar_trayectoria_orbita, reiniciar_graficas_th, ultimo_angulo_manual_ui

    IniciarButton.config(state=DISABLED)
    registrar_log("comandos.txt", "Interfaz iniciada: Recepción de datos activada")
    threadRecepcion = threading.Thread(target=recepcion, daemon=True)
    threadRecepcion.start()

    if not grafica_creada:
        tituloInicio.grid_forget()

        # 1. Gráfica de Temperatura
        fig = Figure(figsize=(2.8, 2.4), dpi=100)
        canvas = FigureCanvasTkAgg(fig, master=window)
        ax = fig.add_subplot(111)
        ax.set_title("Temperatura", fontsize=10)
        ax.set_xlim(0, 100)
        ax.set_ylim(10, 50)
        ax.set_xlabel("Tiempo", fontsize=8)
        ax.set_ylabel("Temp (°C)", fontsize=8)
        linea_grafica, = ax.plot([], [], color="#D01043", label="Temp (°C)")
        linea_media, = ax.plot([], [], color='#E090A5', linewidth=2, label="Media T")
        linea_max_temp = ax.axhline(UMBRAL_TEMP, color='black', linestyle='--', linewidth=1.2, label="Max Temp")
        ax.legend(loc='upper left', fontsize='small')

        # 2. Gráfica de Humedad
        fig_hum = Figure(figsize=(2.8, 2.4), dpi=100)
        canvas_hum = FigureCanvasTkAgg(fig_hum, master=window)
        ax_hum = fig_hum.add_subplot(111)
        ax_hum.set_title("Humedad", fontsize=10)
        ax_hum.set_xlim(0, 100)
        ax_hum.set_ylim(0, 100)
        ax_hum.set_xlabel("Tiempo", fontsize=8)
        ax_hum.set_ylabel("Humedad (%)", fontsize=8)
        linea_grafica_hum, = ax_hum.plot([], [], color='#D01043', label="Hum (%)")
        linea_media_hum, = ax_hum.plot([], [], color='#E090A5', linewidth=2, label="Media H")
        linea_max_hum = ax_hum.axhline(UMBRAL_HUM, color='black', linestyle='--', linewidth=1.2, label="Max Hum")
        ax_hum.legend(loc='upper left', fontsize='small')

        # 3. Gráfica Radar de Ultrasonido
        DIST_MAX = 50
        fig_radar = plt.Figure(figsize=(2.8, 2.4))
        ax_radar = fig_radar.add_subplot(111, projection='polar')
        ax_radar.set_title("Radar", fontsize=10)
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

        # 4. Gráfica Órbita 3D
        R_TIERRA = 6371000.0
        fig_orbit = plt.Figure(figsize=(4.2, 2.6))
        ax_orbit = fig_orbit.add_subplot(111, projection='3d')
        ax_orbit.set_title("Órbita 3D", fontsize=10)

        u = np.linspace(-np.pi, np.pi, 140)
        v = np.linspace(0, np.pi, 70)
        x = R_TIERRA * np.outer(np.cos(u), np.sin(v))
        y = R_TIERRA * np.outer(np.sin(u), np.sin(v))
        z = R_TIERRA * np.outer(np.ones(len(u)), np.cos(v))

        textura_tierra = construir_textura_esfera_tierra(u, v)
        if textura_tierra is not None:
            ax_orbit.plot_surface(
                x, y, z,
                facecolors=textura_tierra,
                rstride=1, cstride=1,
                shade=False, antialiased=False,
                zorder=1
            )
        else:
            ax_orbit.plot_surface(x, y, z, color='#7B8FBF', alpha=0.55, zorder=1)

        ax_orbit.plot(R_TIERRA * np.cos(u), R_TIERRA * np.sin(u), np.zeros_like(u), color='black', linewidth=0.8, zorder=2)

        actualizar_grid_orbita(ax_orbit, 0.0)
        ax_orbit.set_box_aspect((1, 1, 1))
        ax_orbit.set_xlabel('X (m)', fontsize=8)
        ax_orbit.set_ylabel('Y (m)', fontsize=8)
        ax_orbit.set_zlabel('Z (m)', fontsize=8)

        # Tramo trasero tenue y punteado; tramo delantero más grueso y de naranja vivo para resaltar
        linea_orbita_trasera, = ax_orbit.plot(
            [], [], [], color='#FF6A00', linewidth=1.5, linestyle=':', alpha=1.0, zorder=2
        )
        punto_orbita_trasera, = ax_orbit.plot(
            [], [], [], color='#FF2A00', marker='o', markersize=6, linestyle='None', alpha=0.5, zorder=3
        )
        linea_orbita_frente, = ax_orbit.plot(
            [], [], [], color='#FF5500', linewidth=2.0, linestyle='-', alpha=1.0, label='Órbita', zorder=8
        )
        punto_orbita_frente, = ax_orbit.plot(
            [], [], [], color='#FF2A00', marker='o', markersize=8,
            markeredgecolor='#4A1200', markeredgewidth=1.0, linestyle='None',
            alpha=1.0, label='Satélite', zorder=10
        )
        ax_orbit.legend(loc='upper right', fontsize='small')
        ax_orbit.grid(True)

        canvas_orbit = FigureCanvasTkAgg(fig_orbit, master=window)
        configurar_camara_orbita(ax_orbit, canvas_orbit)

        # 5. Gráfica Groundtrack (Latitud / Longitud con tierra.jpg)
        fig_gt = Figure(figsize=(4.2, 2.6), dpi=100)
        canvas_gt = FigureCanvasTkAgg(fig_gt, master=window)
        ax_gt = fig_gt.add_subplot(111)
        ax_gt.set_title("Groundtrack", fontsize=10)
        configurar_mapa_gt(ax_gt)
        ax_gt.set_xlim(-180, 180)
        ax_gt.set_ylim(-90, 90)
        ax_gt.set_xlabel("Longitud (°)", fontsize=8)
        ax_gt.set_ylabel("Latitud (°)", fontsize=8)
        ax_gt.set_xticks(range(-180, 181, 60))
        ax_gt.set_yticks(range(-90, 91, 30))

        linea_gt, = ax_gt.plot([], [], color='#FF6A00', linewidth=1.8, label='Trayectoria', zorder=4)
        punto_gt, = ax_gt.plot([], [], color='red', marker='o', markersize=6, linestyle='None', label='Satélite', zorder=5)
        ax_gt.legend(loc='upper left', fontsize='small')

        grafica_creada = True
        for boton in botones_indice:
            boton.config(state=NORMAL)
        mostrar_grafica(vista_grafica.get())

    # ===== LISTAS Y VARIABLES DE ALMACENAMIENTO DE DATOS =====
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

    x_orbit_vals = []
    y_orbit_vals = []
    z_orbit_vals = []
    ultima_pos_real = None
    MAX_PUNTOS_ORBITA = 1500
    R_TIERRA = 6371000.0

    lons_gt = []
    lats_gt = []
    ultima_lon_gt = None
    MAX_PUNTOS_GT = 1500

    ultima_alerta_temp = 0
    ultima_alerta_hum = 0
    INTERVALO_ALERTA = 100
    estado_com_actual = None
    ultima_alerta_com = 0
    INTERVALO_ALERTA_COM = 10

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

    # ===== BUCLE PRINCIPAL DE PROCESAMIENTO DE TELEMETRÍA =====
    while window.winfo_exists():
        if reiniciar_graficas_th and grafica_creada:
            i = 0
            temperaturas.clear()
            humedades.clear()
            eje_x.clear()
            medias_x.clear()
            medias_y.clear()
            medias_hum_x.clear()
            medias_hum_y.clear()
            ultimas_temp.clear()
            ultimas_hum.clear()

            linea_grafica.set_data([], [])
            linea_media.set_data([], [])
            ax.set_xlim(0, 100)
            canvas.draw_idle()

            linea_grafica_hum.set_data([], [])
            linea_media_hum.set_data([], [])
            ax_hum.set_xlim(0, 100)
            canvas_hum.draw_idle()

            reiniciar_graficas_th = False

        if reiniciar_trayectoria_orbita and grafica_creada:
            x_orbit_vals.clear()
            y_orbit_vals.clear()
            z_orbit_vals.clear()
            ultima_pos_real = None
            set_datos_3d(linea_orbita_frente, [], [], [])
            set_datos_3d(linea_orbita_trasera, [], [], [])
            set_datos_3d(punto_orbita_frente, [], [], [])
            set_datos_3d(punto_orbita_trasera, [], [], [])
            canvas_orbit.draw_idle()

            lons_gt.clear()
            lats_gt.clear()
            ultima_lon_gt = None
            linea_gt.set_data([], [])
            punto_gt.set_data([], [])
            canvas_gt.draw_idle()

            reiniciar_trayectoria_orbita = False

        if actualizar():
            if len(trozos) > 0:
                try:
                    codigo = int(trozos[0])
                except ValueError:
                    window.update()
                    continue

                if codigo == 0:
                    if len(trozos) > 1:
                        subestado = trozos[1]
                        if subestado == '0':
                            if estado_com_actual != '0' or (time.time() - ultima_alerta_com >= INTERVALO_ALERTA_COM):
                                msg_alarma = "¡ALERTA! Pérdida de comunicación con el satélite (0:0)"
                                registrar_log("alarmas.txt", msg_alarma)
                                messagebox.showwarning("ALARMA COMUNICACIÓN", msg_alarma)
                                estado_com_actual = '0'
                                ultima_alerta_com = time.time()
                        elif subestado == '1':
                            if estado_com_actual == '0':
                                msg_info = "Comunicación recuperada con el satélite (0:1)"
                                registrar_log("alarmas.txt", msg_info)
                                messagebox.showinfo("COMUNICACIÓN OK", msg_info)
                            estado_com_actual = '1'
                            ultima_alerta_com = 0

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
                            i += 1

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
                                    msg_t = f"¡Temperatura máxima superada! ({temp_val} °C > {UMBRAL_TEMP} °C)"
                                    messagebox.showwarning("ALERTA", msg_t)
                                    registrar_log("alarmas.txt", msg_t)
                                    ultima_alerta_temp = time.time()
                            else:
                                ultima_alerta_temp = 0

                            if hum_val > UMBRAL_HUM:
                                if time.time() - ultima_alerta_hum >= INTERVALO_ALERTA:
                                    msg_h = f"¡Humedad máxima superada! ({hum_val} % > {UMBRAL_HUM} %)"
                                    messagebox.showwarning("ALERTA", msg_h)
                                    registrar_log("alarmas.txt", msg_h)
                                    ultima_alerta_hum = time.time()
                            else:
                                ultima_alerta_hum = 0
                    except (ValueError, IndexError):
                        pass

                elif codigo == 2:
                    if len(trozos) > 1:
                        err = trozos[1]
                        if err == '0':
                            msg_err = "Error con datos de temperatura y humedad"
                            messagebox.showwarning("Error", msg_err)
                            registrar_log("alarmas.txt", msg_err)
                        elif err == 'T':
                            msg_err = "Error con datos de temperatura"
                            messagebox.showwarning("Error", msg_err)
                            registrar_log("alarmas.txt", msg_err)
                        elif err == 'H':
                            msg_err = "Error con datos de humedad"
                            messagebox.showwarning("Error", msg_err)
                            registrar_log("alarmas.txt", msg_err)
                        elif err == 'R':
                            msg_err = "Error o lectura nula en sensor de ultrasonidos (Radar)"
                            messagebox.showwarning("Error", msg_err)
                            registrar_log("alarmas.txt", msg_err)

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

                elif codigo == 5:
                    try:
                        x_pos = float(trozos[1])
                        y_pos = float(trozos[2])
                        z_pos = float(trozos[3]) if len(trozos) > 3 else 0.0
                        pos_actual = (x_pos, y_pos, z_pos)

                        radio_actual = np.linalg.norm(pos_actual)
                        actualizar_grid_orbita(ax_orbit, radio_actual)

                        if ultima_pos_real is None:
                            x_orbit_vals.append(x_pos)
                            y_orbit_vals.append(y_pos)
                            z_orbit_vals.append(z_pos)
                            puntos_arco_3d = [pos_actual]
                        else:
                            arco_x, arco_y, arco_z = interpolar_arco_3d(ultima_pos_real, pos_actual, num_puntos=20)
                            x_orbit_vals.extend(arco_x)
                            y_orbit_vals.extend(arco_y)
                            z_orbit_vals.extend(arco_z)
                            puntos_arco_3d = list(zip(arco_x, arco_y, arco_z))

                        ultima_pos_real = pos_actual

                        if len(x_orbit_vals) > MAX_PUNTOS_ORBITA:
                            exceso = len(x_orbit_vals) - MAX_PUNTOS_ORBITA
                            del x_orbit_vals[:exceso]
                            del y_orbit_vals[:exceso]
                            del z_orbit_vals[:exceso]

                        fx, fy, fz, bx, by, bz = separar_frente_y_trasera_3d(
                            x_orbit_vals, y_orbit_vals, z_orbit_vals, R_TIERRA
                        )
                        set_datos_3d(linea_orbita_frente, fx, fy, fz)
                        set_datos_3d(linea_orbita_trasera, bx, by, bz)

                        dir_cam = vector_camara_3d(estado_camara_orbita["elev"], estado_camara_orbita["azim"])
                        if esta_oculto_por_esfera(pos_actual, dir_cam, R_TIERRA):
                            set_datos_3d(punto_orbita_trasera, [x_pos], [y_pos], [z_pos])
                            set_datos_3d(punto_orbita_frente, [], [], [])
                        else:
                            set_datos_3d(punto_orbita_frente, [x_pos], [y_pos], [z_pos])
                            set_datos_3d(punto_orbita_trasera, [], [], [])

                        canvas_orbit.draw_idle()

                        for px, py, pz in puntos_arco_3d:
                            lat_p, lon_p = xyz_a_lat_lon(px, py, pz)
                            if ultima_lon_gt is not None and abs(lon_p - ultima_lon_gt) > 180.0:
                                lons_gt.append(np.nan)
                                lats_gt.append(np.nan)
                            lons_gt.append(lon_p)
                            lats_gt.append(lat_p)
                            ultima_lon_gt = lon_p

                        if len(lons_gt) > MAX_PUNTOS_GT:
                            exceso_gt = len(lons_gt) - MAX_PUNTOS_GT
                            del lons_gt[:exceso_gt]
                            del lats_gt[:exceso_gt]

                        lat_act, lon_act = xyz_a_lat_lon(x_pos, y_pos, z_pos)
                        linea_gt.set_data(lons_gt, lats_gt)
                        punto_gt.set_data([lon_act], [lat_act])
                        canvas_gt.draw_idle()
                    except (ValueError, IndexError):
                        pass

                elif codigo == 6:
                    try:
                        if len(trozos) >= 2:
                            ang_pot = int(float(trozos[1]))
                            if 0 <= ang_pot <= 180 and ang_pot != ultimo_angulo_manual_ui:
                                ultimo_angulo_manual_ui = ang_pot
                                registrar_log("comandos.txt", f"Potenciómetro manual GCS: {ang_pot}° (6:{ang_pot})")
                    except (ValueError, IndexError):
                        pass

        try:
            window.update()
        except TclError:
            break


# ==========================================
# SECCIÓN 4: ACCIONES Y COMANDOS DE INTERFAZ
# ==========================================
def BClick():
    mySerial.write("2:0\n".encode('utf-8'))
    registrar_log("comandos.txt", "Comando enviado: Parar telemetría (2:0)")

def CClick():
    mySerial.write("2:1\n".encode('utf-8'))
    registrar_log("comandos.txt", "Comando enviado: Reanudar telemetría (2:1)")

def MSClick():
    global MEDIA_EN_SAT
    MEDIA_EN_SAT = True
    mySerial.write("3:1\n".encode('utf-8'))
    registrar_log("comandos.txt", "Comando enviado: Calcular medias en SAT (3:1)")

def MPClick():
    global MEDIA_EN_SAT
    MEDIA_EN_SAT = False
    mySerial.write("3:0\n".encode('utf-8'))
    registrar_log("comandos.txt", "Comando enviado: Calcular medias en estación (3:0)")

def DFClick():
    global MODO_MANUAL_SERVO
    MODO_MANUAL_SERVO = False
    mySerial.write("4:-1\n".encode('utf-8'))
    registrar_log("comandos.txt", "Comando enviado: Desfijar servomotor / Barrido radar (4:-1)")

def ManualServoClick():
    global MODO_MANUAL_SERVO, ultimo_angulo_manual_ui
    MODO_MANUAL_SERVO = True
    ultimo_angulo_manual_ui = None
    mySerial.write("4:-2\n".encode('utf-8'))
    registrar_log("comandos.txt", "Comando enviado: Modo manual servomotor con potenciómetro (4:-2)")

def ResetTHClick():
    global reiniciar_graficas_th
    reiniciar_graficas_th = True
    registrar_log("comandos.txt", "Interfaz: Reset de gráficas de Temperatura y Humedad")

def leer_numero(entrada, nombre):
    try:
        return float(entrada.get().replace(',', '.'))
    except ValueError:
        messagebox.showerror("Error", f"Introduce un número válido en: {nombre}")
        return None

def PeriodoTHClick():
    valor = leer_numero(entryPeriodoTH, "Periodo envío")
    if valor is None: return
    if valor <= 0:
        messagebox.showerror("Error", "El periodo debe ser mayor que 0")
        return
    mySerial.write(f"1:{valor}\n".encode('utf-8'))
    registrar_log("comandos.txt", f"Comando enviado: Modificar periodo a {valor}s (1:{valor})")

def OrientacionClick():
    global MODO_MANUAL_SERVO
    valor = leer_numero(entryOrientacion, "Orientación del sensor")
    if valor is None: return
    if valor < 0 or valor > 180:
        messagebox.showerror("Error", "La orientación debe estar entre 0 y 180 grados")
        return
    MODO_MANUAL_SERVO = False
    mySerial.write(f"4:{int(valor)}\n".encode('utf-8'))
    registrar_log("comandos.txt", f"Comando enviado: Fijar orientación radar a {int(valor)}° (4:{int(valor)})")

def OrbitaClick():
    global reiniciar_trayectoria_orbita
    radio = leer_numero(entryRadioOrbita, "Radio órbita")
    if radio is None: return
    if radio <= 0:
        messagebox.showerror("Error", "El radio debe ser mayor que 0")
        return

    inclinacion = leer_numero(entryInclinacionOrbita, "Inclinación órbita")
    if inclinacion is None: return
    if inclinacion < -180 or inclinacion > 180:
        messagebox.showerror("Error", "La inclinación debe estar entre -180 y 180 grados")
        return

    reiniciar_trayectoria_orbita = True
    if grafica_creada and ax_orbit is not None:
        actualizar_grid_orbita(ax_orbit, radio)

    mySerial.write(f"5:{radio}:{inclinacion}\n".encode('utf-8'))
    registrar_log("comandos.txt", f"Comando enviado: Modificar órbita a radio={radio}m, inclinación={inclinacion}° (5:{radio}:{inclinacion})")

def UmbralTempClick():
    global UMBRAL_TEMP
    valor = leer_numero(entryUmbralTemp, "Umbral Temperatura")
    if valor is None: return
    UMBRAL_TEMP = valor
    if grafica_creada and linea_max_temp is not None and canvas is not None:
        linea_max_temp.set_ydata([UMBRAL_TEMP, UMBRAL_TEMP])
        canvas.draw_idle()
    messagebox.showinfo("Configuración", f"Umbral de temperatura establecido a {UMBRAL_TEMP} °C")
    registrar_log("comandos.txt", f"Configuración usuario: Umbral de temperatura establecido a {UMBRAL_TEMP} °C")

def UmbralHumClick():
    global UMBRAL_HUM
    valor = leer_numero(entryUmbralHum, "Umbral Humedad")
    if valor is None: return
    UMBRAL_HUM = valor
    if grafica_creada and linea_max_hum is not None and canvas_hum is not None:
        linea_max_hum.set_ydata([UMBRAL_HUM, UMBRAL_HUM])
        canvas_hum.draw_idle()
    messagebox.showinfo("Configuración", f"Umbral de humedad establecido a {UMBRAL_HUM} %")
    registrar_log("comandos.txt", f"Configuración usuario: Umbral de humedad establecido a {UMBRAL_HUM} %")

def ObservacionClick():
    obs = entryObservacion.get().strip()
    if obs:
        registrar_log("observaciones.txt", f"Observación de GCS: {obs}")
        messagebox.showinfo("Registro", "Observación registrada correctamente en observaciones.txt")
        entryObservacion.delete(0, END)
    else:
        messagebox.showwarning("Aviso", "El campo de observación está vacío")


# ==========================================
# SECCIÓN 5: INTERFAZ GRÁFICA PRINCIPAL (TKINTER)
# ==========================================
window = Tk()
window.title("Estación de Control Terrestre (GCS)")
window.geometry("1200x880")
window.minsize(1050, 820)

def al_cerrar_ventana():
    try:
        if mySerial.is_open:
            mySerial.close()
    except Exception:
        pass
    window.destroy()

window.protocol("WM_DELETE_WINDOW", al_cerrar_ventana)

window.rowconfigure(0, weight=0, minsize=42)
window.rowconfigure(1, weight=1, minsize=140)
window.rowconfigure(2, weight=1, minsize=140)
window.rowconfigure(3, weight=0, minsize=72)
window.rowconfigure(4, weight=0, minsize=68)
window.rowconfigure(5, weight=0, minsize=64)

for c in range(12):
    window.columnconfigure(c, weight=1, uniform="col")

marco_indice = Frame(window)
marco_indice.grid(row=0, column=0, columnspan=12, padx=6, pady=(6, 0), sticky=E+W)

vista_grafica = StringVar(value="Todas")
botones_indice = []
for nombre in ("Todas", "Temperatura", "Humedad", "Radar", "Órbita 3D", "Groundtrack"):
    boton = Radiobutton(
        marco_indice, text=nombre, variable=vista_grafica,
        value=nombre, indicatoron=False, selectcolor='#C6A846',
        font=("Arial", 10, "bold"), padx=10, pady=6,
        command=lambda: mostrar_grafica(vista_grafica.get()),
        state=DISABLED)
    boton.pack(side=LEFT, fill=X, expand=True, padx=2)
    botones_indice.append(boton)

tituloInicio = Label(window, text="Pulse INICIAR para mostrar gráficas", font=("Courier", 20, "italic"))
tituloInicio.grid(row=1, rowspan=2, column=0, columnspan=12, padx=5, pady=5, sticky=N + S + E + W)

IniciarButton = Button(window, text="Iniciar", bg='#C6A846', fg="black", command=AClick, wraplength=110)
IniciarButton.grid(row=3, column=0, columnspan=2, padx=4, pady=6, sticky=N + S + E + W)

PararButton = Button(window, text="Parar", bg="#6E6C51", fg="black", command=BClick, wraplength=110)
PararButton.grid(row=3, column=2, columnspan=2, padx=4, pady=6, sticky=N + S + E + W)

ReanudarButton = Button(window, text="Reanudar", bg='#D0AFD8', fg="black", command=CClick, wraplength=110)
ReanudarButton.grid(row=3, column=4, columnspan=2, padx=4, pady=6, sticky=N + S + E + W)

DesfijarButton = Button(window, text="Barrido Radar", bg='#7B8FBF', fg="black", command=DFClick, wraplength=110)
DesfijarButton.grid(row=3, column=6, columnspan=2, padx=4, pady=6, sticky=N + S + E + W)

ManualServoButton = Button(window, text="Modo Manual", bg='#F5B041', fg="black", command=ManualServoClick, wraplength=110)
ManualServoButton.grid(row=3, column=8, columnspan=1, padx=4, pady=6, sticky=N + S + E + W)

MediaSATButton = Button(window, text="Medias SAT", bg='#E090A5', fg="black", command=MSClick, wraplength=110)
MediaSATButton.grid(row=3, column=9, columnspan=2, padx=4, pady=6, sticky=N + S + E + W)

MediaPYButton = Button(window, text="Medias GCS", bg="#F1BDCB", fg="black", command=MPClick, wraplength=110)
MediaPYButton.grid(row=3, column=11, columnspan=1, padx=4, pady=6, sticky=N + S + E + W)

def crear_control(columna, columnspan, titulo, comando):
    marco = LabelFrame(window, text=titulo)
    marco.grid(row=4, column=columna, columnspan=columnspan, padx=4, pady=6, sticky=N + S + E + W)
    entrada = Entry(marco, width=6, justify=CENTER)
    entrada.pack(side=LEFT, padx=4, pady=6, expand=True)
    Button(marco, text="Aplicar", command=comando).pack(side=LEFT, padx=4, pady=6, expand=True)
    return entrada

entryPeriodoTH = crear_control(0, 3, "Periodo T/H (s)", PeriodoTHClick)
entryUmbralTemp = crear_control(3, 3, "Max Temp (°C)", UmbralTempClick)
entryUmbralHum = crear_control(6, 3, "Max Hum (%)", UmbralHumClick)
entryOrientacion = crear_control(9, 3, "Ángulo (0-180°)", OrientacionClick)

entryUmbralTemp.insert(0, str(UMBRAL_TEMP))
entryUmbralHum.insert(0, str(UMBRAL_HUM))

marcoObservacion = LabelFrame(window, text="Observaciones del Controlador (GCS)")
marcoObservacion.grid(row=5, column=0, columnspan=7, padx=4, pady=4, sticky=N + S + E + W)

entryObservacion = Entry(marcoObservacion, font=("Arial", 11))
entryObservacion.pack(side=LEFT, fill=X, expand=True, padx=8, pady=4)

Button(marcoObservacion, text="Registrar Observación", bg="#C6A846", fg="black", font=("Arial", 9, "bold"), command=ObservacionClick).pack(side=RIGHT, padx=8, pady=4)

marcoOrbita = LabelFrame(window, text="Órbita")
marcoOrbita.grid(row=5, column=7, columnspan=3, padx=4, pady=4, sticky=N + S + E + W)

Label(marcoOrbita, text="R:", font=("Arial", 9)).pack(side=LEFT, padx=(4, 1), pady=4)
entryRadioOrbita = Entry(marcoOrbita, width=6, justify=CENTER)
entryRadioOrbita.pack(side=LEFT, padx=1, pady=4)

Label(marcoOrbita, text="Inc:", font=("Arial", 9)).pack(side=LEFT, padx=(4, 1), pady=4)
entryInclinacionOrbita = Entry(marcoOrbita, width=4, justify=CENTER)
entryInclinacionOrbita.pack(side=LEFT, padx=1, pady=4)

Button(marcoOrbita, text="Aplicar", command=OrbitaClick).pack(side=RIGHT, padx=4, pady=4)

ResetTHButton = Button(
    window, text="Reset T/H", bg="#E5E7EB", fg="black",
    font=("Arial", 9, "bold"), command=ResetTHClick, wraplength=105
)
ResetTHButton.grid(row=5, column=10, columnspan=2, padx=4, pady=4, sticky=N + S + E + W)

window.mainloop()