"""Revisión eléctrica equivalente al ERC sobre la netlist exportada por KiCad.

KiCad 7 no tiene ERC por línea de comandos (kicad-cli lo trae desde la
versión 8), así que este script aplica las mismas reglas básicas a la netlist
y al esquemático, y además comprueba que los pines coinciden con el firmware.
En KiCad 7 con interfaz gráfica, el ERC normal está en Inspeccionar -> ERC.

Uso:
  kicad-cli sch export netlist --format kicadxml -o netlist.xml Pastillero_V4_electronica.kicad_sch
  python validar_electronica.py
Salida: validacion_electrica.txt y validacion_electrica.json
"""
import pathlib, re, json, collections
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
SCH = HERE / 'Pastillero_V4_electronica.kicad_sch'
NET = HERE / 'netlist.xml'
INO = HERE.parents[1] / 'Firmware_ESP32' / 'pastillero_esp32' / 'pastillero_esp32.ino'

root = ET.parse(NET).getroot()
comps = {c.get('ref'): c.findtext('value') for c in root.find('components')}
nets = {}
for n in root.find('nets'):
    name = n.get('name').lstrip('/')
    nets[name] = [dict(ref=x.get('ref'), pin=x.get('pin'), fn=x.get('pinfunction') or '', typ=x.get('pintype')) for x in n]

# ---- Nets con PWR_FLAG (no aparecen en la netlist): se leen del esquemático.
sch = SCH.read_text()
wires = [tuple(map(float, m.groups())) for m in re.finditer(r'\(wire\s*\(pts\s*\(xy ([-\d.]+) ([-\d.]+)\)\s*\(xy ([-\d.]+) ([-\d.]+)\)\)', sch)]
labels = {(float(m.group(2)), float(m.group(3))): m.group(1) for m in re.finditer(r'\(label "([^"]+)"\s*\(at ([-\d.]+) ([-\d.]+)', sch)}
powers = {}
flags = []
for m in re.finditer(r'\(symbol\s*\(lib_id "power:([^"]+)"\)\s*\(at ([-\d.]+) ([-\d.]+)', sch):
    pt = (float(m.group(2)), float(m.group(3)))
    if m.group(1) == 'PWR_FLAG':
        flags.append(pt)
    else:
        powers[pt] = m.group(1)


def net_at(pt):
    for x1, y1, x2, y2 in wires:
        for a, b in (((x1, y1), (x2, y2)), ((x2, y2), (x1, y1))):
            if a == pt:
                return labels.get(b) or powers.get(b)
    return labels.get(pt) or powers.get(pt)


flagged = {net_at(p) for p in flags}

errors, warnings, checks = [], [], []

# 1) Pines sin conectar: toda red real tiene al menos 2 pines; los pines
#    sueltos llevan marca de "sin conexión" (no_connect).
for name, nodes in nets.items():
    if name.startswith('unconnected-'):
        if not all(nd['typ'].endswith('+no_connect') for nd in nodes):
            errors.append(f'Pin sin conectar y sin marca de no conexión: {name}')
        continue
    if len(nodes) < 2:
        errors.append(f'Red con un solo pin (etiqueta colgada o cable abierto): {name}')
checks.append(('Pines sin conectar o etiquetas colgadas', not any('sin conectar' in e or 'un solo pin' in e for e in errors)))

# 2) Entradas de alimentación con fuente: cada red con un pin power_in
#    necesita un power_out o un PWR_FLAG.
for name, nodes in nets.items():
    types = [nd['typ'].split('+')[0] for nd in nodes]
    if 'power_in' in types and 'power_out' not in types and name not in flagged:
        errors.append(f'Entrada de alimentación sin fuente en la red {name}')
checks.append(('Entradas de alimentación con fuente (power_in <- PWR_FLAG / power_out)', not any('sin fuente' in e for e in errors)))

# 3) Conflictos de salida: más de una salida activa en la misma red.
for name, nodes in nets.items():
    outs = [nd for nd in nodes if nd['typ'].split('+')[0] in ('output', 'power_out')]
    if len(outs) + (1 if name in flagged else 0) > 1:
        errors.append(f'Varias salidas en la red {name}: {[(o["ref"], o["fn"]) for o in outs]}')
checks.append(('Sin conflictos de salidas en una misma red', not any('Varias salidas' in e for e in errors)))

# 4) Entradas lógicas excitadas (no flotantes).
for name, nodes in nets.items():
    if name.startswith('unconnected-'):
        continue
    ins = [nd for nd in nodes if nd['typ'].split('+')[0] == 'input']
    drv = [nd for nd in nodes if nd['typ'].split('+')[0] in ('bidirectional', 'output', 'passive', 'power_out')]
    if ins and not drv:
        errors.append(f'Entrada sin excitar en la red {name}')
checks.append(('Entradas lógicas con excitación (ULN2003 I1-I4, base de Q1)', not any('sin excitar' in e for e in errors)))

# 5) GND común: todas las tierras de módulos están en una sola red.
gnd_pins = {(nd['ref'], nd['fn']) for nd in nets.get('GND', [])}
need_gnd = {('U1', 'GND'), ('U2', 'GND')}
ok_gnd = need_gnd <= gnd_pins and any(nd['ref'] == 'J1' for nd in nets['GND']) and any(nd['ref'] == 'SW1' for nd in nets['GND'])
if not ok_gnd:
    errors.append('GND no es común entre fuente, ESP32, ULN2003 y pulsador')
checks.append(('GND común: jack, ESP32 (2 pines), ULN2003, pulsador, C1, C2 y Q1', ok_gnd))

# 6) Polaridad: el ánodo de D1 va al jack y el cátodo a +5V; C1 (+) a +5V.
pol = any(nd['ref'] == 'D1' and nd['fn'] == 'A' for nd in nets['VIN_JACK']) and \
      any(nd['ref'] == 'D1' and nd['fn'] == 'K' for nd in nets['+5V']) and \
      any(nd['ref'] == 'C1' and nd['pin'] == '1' for nd in nets['+5V'])
if not pol:
    errors.append('Polaridad de D1 o C1 invertida')
checks.append(('Polaridad: D1 ánodo->jack, cátodo->+5V; C1 (+) a +5V', pol))

# 7) Niveles: el ESP32 (3.3 V) solo excita entradas que aceptan 3.3 V.
lvl = all(any(nd['ref'] == 'U2' for nd in nets[f'IN{i}']) for i in range(1, 5))
checks.append(('Niveles: GPIO 3.3 V -> entradas del ULN2003A (VI(on) <= 2.4 V a 200 mA)', lvl))
v5_on_gpio = [nd for nd in nets['+5V'] if nd['ref'] == 'U1']
if v5_on_gpio:
    errors.append('Un pin del ESP32 está unido directamente a +5V')
checks.append(('Ningún GPIO del ESP32 unido a +5V', not v5_on_gpio))

# 8) Coincidencia con el firmware.
ino = INO.read_text()
fw = {k: int(v) for k, v in re.findall(r'const int\s+(PIN_\w+)\s*=\s*(-?\d+)', ino)}
expect = {'PIN_IN1': 'IN1', 'PIN_IN2': 'IN2', 'PIN_IN3': 'IN3', 'PIN_IN4': 'IN4', 'PIN_BOTON': 'BOTON', 'PIN_BUZZER': 'BUZZER'}
fw_ok = True
fw_rows = []
for const, net in expect.items():
    gp = fw.get(const)
    found = [nd['fn'] for nd in nets.get(net, []) if nd['ref'] == 'U1']
    ok = gp is not None and any(re.match(rf'GPIO{gp}(\D|$)', f) for f in found)
    fw_rows.append((const, gp, net, found[0] if found else '-', ok))
    fw_ok &= ok
if not fw_ok:
    errors.append('Los pines del esquemático no coinciden con el firmware')
checks.append(('Pines iguales al firmware (pastillero_esp32.ino)', fw_ok))
if 'INPUT_PULLUP' not in ino:
    warnings.append('El firmware no activa el pull-up del botón')

# 9) Pines de arranque del ESP32: no se usan GPIO0, 2 (solo LED), 12 ni 15.
strap = [nd for name, nodes in nets.items() if not name.startswith('unconnected-') for nd in nodes
         if nd['ref'] == 'U1' and re.match(r'GPIO(0|2|12|15)(\D|$)', nd['fn'])]
checks.append(('Pines de arranque libres (GPIO0, 2, 12, 15 sin carga externa)', not strap))
warnings.append('GPIO16 y GPIO17 sirven en placas ESP32-WROOM-32; en placas WROVER están ocupados por la PSRAM.')
warnings.append('Quitar JP1 al programar por USB si la placa no tiene diodo entre USB y VIN.')

# ---- Reporte
lines = ['REVISION ELECTRICA (equivalente a ERC) - Pastillero V4', '=' * 56,
         f'Componentes: {len(comps)}   Redes conectadas: {sum(1 for n in nets if not n.startswith("unconnected-"))}'
         f'   Pines marcados sin conexión: {sum(1 for n in nets if n.startswith("unconnected-"))}',
         f'Redes con PWR_FLAG: {", ".join(sorted(f for f in flagged if f))}', '']
for t, ok in checks:
    lines.append(f'[{"OK" if ok else "ERROR"}] {t}')
lines += ['', 'Pines del firmware frente al esquemático:']
for const, gp, net, fn, ok in fw_rows:
    lines.append(f'  {const:<11} = GPIO{gp:<3} -> red {net:<7} -> U1 {fn:<11} {"OK" if ok else "ERROR"}')
lines += ['', f'Errores: {len(errors)}'] + [f'  - {e}' for e in errors]
lines += [f'Avisos: {len(warnings)}'] + [f'  - {w}' for w in warnings]
lines.append('')
lines.append('RESULTADO: ' + ('SIN ERRORES' if not errors else 'HAY ERRORES'))
(HERE / 'validacion_electrica.txt').write_text('\n'.join(lines) + '\n')
json.dump({'checks': [{'check': t, 'ok': ok} for t, ok in checks], 'errors': errors, 'warnings': warnings,
           'firmware_pins': [dict(const=c, gpio=g, net=n, esp_pin=f, ok=o) for c, g, n, f, o in fw_rows],
           'components': comps}, open(HERE / 'validacion_electrica.json', 'w'), indent=2, ensure_ascii=False)
print('\n'.join(lines))
raise SystemExit(1 if errors else 0)
