"""Figuras del entregable electrónico: diagrama de bloques y distribución física.

Uso: python figuras_electronica.py   (necesita graphviz 'dot' y matplotlib)
Salida: diagrama_bloques.png y distribucion_fisica.png en esta carpeta.
Las posiciones de la distribución física salen del CAD de Pastillero_V4
(carcasa 01, bancada 10, rampa 16 y referencias del ESP32, ULN2003 y motor).
"""
import pathlib, subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

HERE = pathlib.Path(__file__).resolve().parent
RED, BLUE, GRAY, GREEN, ORANGE = '#c0392b', '#1f5f8b', '#7f8c8d', '#1d7a4f', '#d68910'

# ------------------------------------------------------- diagrama de bloques
DOT = f'''
digraph G {{
  graph [rankdir=TB, fontname="Liberation Sans", fontsize=11, nodesep=0.5, ranksep=0.45, pad=0.2, bgcolor="white"];
  node  [shape=box, style="rounded,filled", fontname="Liberation Sans", fontsize=11, fillcolor="#f2f4f7", color="#5b6470", penwidth=1.2, margin="0.15,0.08"];
  edge  [fontname="Liberation Sans", fontsize=9, penwidth=1.6, arrowsize=0.7];

  adap [label="Adaptador externo\\n5 V / 2 A", fillcolor="#fdecea", color="{RED}"];
  dist [label="Placa de distribucion\\nJ1 jack 5.5x2.1 · D1 SS34\\nC1 470 uF · C2 100 nF · JP1", fillcolor="#fdecea", color="{RED}"];
  pc   [label="PC (USB)\\nprogramacion y\\nmonitor serie 115200", style="rounded,dashed", fillcolor="white"];
  esp  [label="ESP32 DevKit V1\\n(WROOM-32)\\nlogica 3.3 V\\nLED integrado GPIO2", fillcolor="#e8f1f8", color="{BLUE}", penwidth=1.8];
  btn  [label="Pulsador 6x6 (tapa)\\nconector J3 en linea", fillcolor="#e8f6ee", color="{GREEN}"];
  uln  [label="Modulo ULN2003\\n(ULN2003A + LED)", fillcolor="#fdf2e3", color="{ORANGE}"];
  mot  [label="Motor 28BYJ-48\\n5 V · 4075.77\\nmedios pasos/vuelta", fillcolor="#fdf2e3", color="{ORANGE}"];
  rot  [label="Rotor de 12 cavidades\\n30° por pulsacion\\n= 1 pastilla", shape=box, style="rounded,dashed", fillcolor="white", color="{GRAY}"];
  bz   [label="Zumbador activo\\n+ Q1 PN2222A, R1 1k\\n(opcional)", style="rounded,filled,dashed", fillcolor="#fbfbfb"];

  adap -> dist [label="5 V", color="{RED}", fontcolor="{RED}"];
  dist -> esp  [label="+5V -> JP1 -> VIN", color="{RED}", fontcolor="{RED}"];
  dist -> uln  [label="+5V (+) / GND (-)", color="{RED}", fontcolor="{RED}"];
  dist -> bz   [label="+5V", color="{RED}", fontcolor="{RED}", style=dashed];
  pc   -> esp  [label="USB", style=dashed, color="{GRAY}", dir=both];
  btn  -> esp  [label="BOTON -> GPIO23\\n(pull-up interno)", color="{GREEN}", fontcolor="{GREEN}"];
  esp  -> uln  [label="IN1-IN4\\nGPIO16, 17, 18, 19", color="{BLUE}", fontcolor="{BLUE}"];
  esp  -> bz   [label="GPIO21", color="{BLUE}", fontcolor="{BLUE}", style=dashed];
  uln  -> mot  [label="4 fases + comun\\nconector 5 pines", color="{ORANGE}", fontcolor="{ORANGE}"];
  mot  -> rot  [label="eje D5\\n(prisionero M3)", color="{GRAY}", fontcolor="{GRAY}", style=dashed];

  {{rank=same; adap; pc;}}
  {{rank=same; dist; btn;}}
  {{rank=same; uln; bz;}}
}}
'''
(HERE / 'diagrama_bloques.dot').write_text(DOT)
subprocess.run(['dot', '-Tpng', '-Gdpi=170', '-o', str(HERE / 'diagrama_bloques.png'), str(HERE / 'diagrama_bloques.dot')], check=True)

# ------------------------------------------------------- distribución física
fig, ax = plt.subplots(figsize=(9.2, 8.6), dpi=170)
ax.set_aspect('equal'); ax.axis('off')
C = 39.244


def rect(x0, x1, y0, y1, fc, ec, label=None, ls='-', lw=1.4, alpha=1, fs=8.5, tc='#1b1f24', z=2, la=None):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=ec, lw=lw, ls=ls, alpha=alpha, zorder=z))
    if label:
        lx, ly = la if la else ((x0 + x1) / 2, (y0 + y1) / 2)
        ax.text(lx, ly, label, ha='center', va='center', fontsize=fs, color=tc, zorder=z + 5, linespacing=1.15)


# Carcasa (vista en planta, desde arriba; frente = abajo, -Y)
ax.add_patch(FancyBboxPatch((-62.5, -62.5), 125, 125, boxstyle='round,pad=0,rounding_size=4', fc='#f4f5f7', ec='#5b6470', lw=2.2, zorder=1))
ax.add_patch(Rectangle((-60.5, -60.5), 121, 121, fc='white', ec='#9aa1aa', lw=0.8, zorder=1))
for sx in (-1, 1):
    for sy in (-1, 1):
        ax.add_patch(Circle((sx * C, sy * C), 4.2, fc='#d5d9df', ec='#5b6470', lw=1, zorder=3))
ax.text(-C, C + 6.5, 'columna', ha='center', fontsize=6.5, color='#5b6470')
# Rampa (frente) y bolsillo exterior
rect(-23.5, 23.5, -92, -21.5, '#dbe8f5', '#3f7fbf', 'Rampa 16\n(bolsillo fuera\nde la caja)', fs=8, la=(0, -50))
ax.text(0, -99, 'FRENTE (ventana de salida)', ha='center', fontsize=8.5, color='#5b6470')
# Bancada 10 y motor 28BYJ-48 (cuerpo Ø28 en (0, 8), eje en (0, 0))
rect(-25.5, 25.5, -21, 21, '#e7efe1', '#7c9a5a', None, z=2)
ax.add_patch(Circle((0, 8), 14, fc='#c9d1d9', ec='#3a4652', lw=1.4, zorder=4))
ax.add_patch(Circle((0, 0), 2.5, fc='#3a4652', ec='#3a4652', zorder=5))
rect(-7.75, 7.75, 18, 25, '#8a96a6', '#3a4652', None, z=5)
ax.text(0, 9.5, 'M1 28BYJ-48\n(sobre bancada 10)', ha='center', va='center', fontsize=7.5, zorder=8)
ax.text(0, -15.5, 'eje bajo el centro del rotor', ha='center', fontsize=6.5, color='#3a4652', zorder=8)
# ULN2003 (piso, izquierda)
rect(-58, -26, -12, 23, '#fdf2e3', ORANGE, 'U2\nmodulo\nULN2003', fs=8)
ax.text(-42, 18, 'IN1-IN4', ha='center', fontsize=6.5, color=ORANGE)
# Plataforma y ESP32 (derecha)
rect(24, 59, -32.5, 32.5, '#eef0f3', '#9aa1aa', None, ls='--', lw=1, z=1)
rect(27.5, 55.5, -26, 26, '#e8f1f8', BLUE, 'U1\nESP32\nDevKit V1\n(plataforma)', fs=8, z=3)
rect(32, 51, -26, -20, '#8a96a6', '#3a4652', None, z=4)
ax.text(41.5, -29.5, 'USB', ha='center', fontsize=6.5, color='#3a4652')
# Paso de cable (+X)
rect(59, 66, -7, 7, '#ffffff', RED, None, lw=1.6, z=4)
ax.text(70, 0, 'paso de\ncable\n(z = 17)', ha='left', va='center', fontsize=7.5, color=RED)
# Placa de distribución (perfboard 50 x 20) al fondo
rect(-28, 22, 35, 55, '#fdecea', RED, 'Placa de distribucion (perfboard 50x20)\nJ1 jack · D1 · C1 · C2 · JP1 · R1 · Q1 · BZ1', fs=7.2, z=3)
# Pulsador en la tapa de servicio (arriba, esquina frontal derecha)
ax.add_patch(Rectangle((43, -49), 6, 6, fc='white', ec=GREEN, lw=1.6, ls='--', zorder=6))
ax.text(46, -55, 'SW1 en la tapa 21\n(arriba)', ha='center', va='top', fontsize=7, color=GREEN, zorder=8)
# Zumbador
ax.add_patch(Circle((12, 47.5), 0.01, zorder=1))

# Cableado (trayectorias principales)
def path(pts, color, lw=2.2, ls='-', label=None):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=9, solid_capstyle='round')


path([(65, 0), (57.5, 0), (57.5, 41), (22, 45)], RED)                          # adaptador 5 V -> J1 (por el paso de cable)
path([(-20, 35), (-36, 31), (-46, 23)], RED)                                     # +5V/GND -> ULN2003
path([(14, 35), (24, 31), (41, 26)], RED, ls='--')                               # +5V (JP1) -> VIN / GND del ESP32
path([(30, 24), (26, 28.5), (-22, 28.5), (-30, 23)], BLUE)                       # IN1-IN4 (GPIO16-19)
path([(46, 26), (40, 33), (18, 37)], BLUE, ls='--', lw=1.6)                      # GPIO21 -> R1/Q1 (zumbador)
path([(-4, 25), (-14, 26.5), (-26, 19)], ORANGE)                                 # motor -> ULN2003 (conector 5 pines)
path([(46, -43), (53, -36), (53, -26)], GREEN, ls='--')                          # pulsador -> J3 -> GPIO23 / GND

ax.text(61, 13, 'adaptador\n5 V / 2 A', fontsize=7, color=RED, ha='left')
ax.text(-1, 30.2, 'IN1-IN4 (GPIO16-19)', fontsize=7, color=BLUE, ha='center', zorder=10,
        bbox=dict(fc='white', ec='none', pad=0.5))
ax.text(-47, 31, '+5V / GND', fontsize=7, color=RED, zorder=10)
ax.text(-22, 9, 'cable motor\n5 hilos', fontsize=6.5, color=ORANGE, zorder=10)
ax.text(56, -38, 'J3 -> GPIO23\ny GND', fontsize=7, color=GREEN, zorder=10)
ax.text(24, 39.5, 'GPIO21', fontsize=6.5, color=BLUE, zorder=10)
ax.text(28, 31.8, 'VIN', fontsize=6.5, color=RED, zorder=10)

ax.set_xlim(-75, 92); ax.set_ylim(-104, 70)
ax.plot([-60, -40], [-100, -100], color='#1b1f24', lw=2)
ax.text(-50, -97.5, '20 mm', ha='center', fontsize=7)
ax.text(-62.5, 66, 'Vista en planta (desde arriba) de la carcasa 01 sin tapas, reserva ni placa 02. Medidas reales del CAD (mm).',
        fontsize=7.8, color='#1b1f24')
plt.tight_layout()
plt.savefig(HERE / 'distribucion_fisica.png', facecolor='white')
print('OK diagrama_bloques.png y distribucion_fisica.png')
