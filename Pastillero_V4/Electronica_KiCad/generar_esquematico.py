"""Genera el esquemático KiCad 7 del Pastillero V4 (DoseMec).

Uso:  python generar_esquematico.py
Salida: Pastillero_V4_electronica.kicad_sch y .kicad_pro en esta carpeta.
Después:
  kicad-cli sch erc --severity-all -o erc.rpt Pastillero_V4_electronica.kicad_sch
  kicad-cli sch export pdf -o Pastillero_V4_electronica.pdf Pastillero_V4_electronica.kicad_sch

Los símbolos estándar se copian de las librerías oficiales de KiCad
(/usr/share/kicad/symbols). El ESP32 DevKit V1 (30 pines) es un símbolo propio
con el orden real de sus pines. Las conexiones se hacen con etiquetas de red
y símbolos de alimentación en el extremo de un tramo corto de cable, así cada
señal queda nombrada (BOTON, IN1...) y el ERC puede comprobarlas.
"""
import pathlib, uuid, math, json, re

HERE = pathlib.Path(__file__).resolve().parent
LIBDIR = pathlib.Path('/usr/share/kicad/symbols')
NAME = 'Pastillero_V4_electronica'
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, 'dosemec-pastillero-v4-electronica'))
_n = [0]


def uid():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'dosemec-v4-{_n[0]}'))


# ------------------------------------------------------------ S-expresiones
class Q(str):
    """Cadena que se escribe entre comillas."""


def parse(text):
    tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')
    pos, stack, cur = 0, [], []
    while True:
        m = tok.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur); cur = []
        elif m.group(2):
            done = cur; cur = stack.pop(); cur.append(done)
        elif m.group(3) is not None:
            cur.append(Q(m.group(3).replace('\\"', '"').replace('\\\\', '\\')))
        else:
            cur.append(m.group(4))
    return cur[0]


def dump(x, ind=0):
    if isinstance(x, list):
        simple = all(not isinstance(e, list) for e in x)
        if simple:
            return '(' + ' '.join(dump(e) for e in x) + ')'
        out = '('
        for k, e in enumerate(x):
            if isinstance(e, list):
                out += '\n' + '  ' * (ind + 1) + dump(e, ind + 1)
            else:
                out += ('' if k == 0 else ' ') + dump(e)
        return out + ')'
    if isinstance(x, Q):
        return '"' + x.replace('\\', '\\\\').replace('"', '\\"') + '"'
    if isinstance(x, float):
        return ('%.4f' % x).rstrip('0').rstrip('.')
    return str(x)


def find(node, key):
    return [e for e in node if isinstance(e, list) and e and e[0] == key]


_libcache = {}


def lib_symbol(lib, name):
    """Copia un símbolo de la librería oficial y resuelve 'extends'."""
    if lib not in _libcache:
        _libcache[lib] = parse((LIBDIR / f'{lib}.kicad_sym').read_text())
    syms = {e[1]: e for e in find(_libcache[lib], 'symbol')}
    s = syms[name]
    ext = find(s, 'extends')
    if ext:
        parent = syms[ext[0][1]]
        props = {p[1]: p for p in find(s, 'property')}
        new = ['symbol', Q(name)]
        for e in parent[2:]:
            if isinstance(e, list) and e[0] == 'property':
                new.append(props.pop(e[1], e))
            elif isinstance(e, list) and e[0] == 'symbol':
                sub = list(e); sub[1] = Q(e[1].replace(parent[1], name, 1)); new.append(sub)
            else:
                new.append(e)
        new[2:2] = list(props.values())
        s = new
    s = list(s)
    s[1] = Q(f'{lib}:{name}')
    return s


def pins_of(sym):
    """{número: (x, y, ángulo, nombre)} en coordenadas de símbolo."""
    out = {}

    def walk(n):
        for e in n:
            if isinstance(e, list):
                if e and e[0] == 'pin':
                    at = find(e, 'at')[0]
                    nm = find(e, 'name')[0][1]
                    num = find(e, 'number')[0][1]
                    out[str(num)] = (float(at[1]), float(at[2]), float(at[3]), str(nm))
                else:
                    walk(e)
    walk(sym)
    return out


# ------------------------------------------- símbolo propio: ESP32 DevKit V1
ESP_L = ['EN', 'GPIO36/VP', 'GPIO39/VN', 'GPIO34', 'GPIO35', 'GPIO32', 'GPIO33', 'GPIO25',
         'GPIO26', 'GPIO27', 'GPIO14', 'GPIO12', 'GPIO13', 'GND', 'VIN']
ESP_R = ['GPIO23', 'GPIO22', 'GPIO1/TX0', 'GPIO3/RX0', 'GPIO21', 'GPIO19', 'GPIO18', 'GPIO5',
         'GPIO17/TX2', 'GPIO16/RX2', 'GPIO4', 'GPIO2/LED', 'GPIO15', 'GND', '3V3']


def esp32_symbol():
    font = [['font', ['size', 1.27, 1.27]]]
    s = ['symbol', Q('DoseMec:ESP32_DevKit_V1_30p'), ['in_bom', 'yes'], ['on_board', 'yes'],
         ['property', Q('Reference'), Q('U'), ['at', 0, 22.86, 0], ['effects', *font]],
         ['property', Q('Value'), Q('ESP32_DevKit_V1'), ['at', 0, -22.86, 0], ['effects', *font]],
         ['property', Q('Footprint'), Q(''), ['at', 0, 0, 0], ['effects', *font, 'hide']],
         ['property', Q('Datasheet'), Q('https://www.espressif.com/en/products/devkits'), ['at', 0, 0, 0], ['effects', *font, 'hide']],
         ['property', Q('ki_description'), Q('Placa ESP32 DevKit V1 (ESP32-WROOM-32), 30 pines, regulador 3.3 V y USB integrados'), ['at', 0, 0, 0], ['effects', *font, 'hide']]]
    body = ['symbol', Q('ESP32_DevKit_V1_30p_0_1'),
            ['rectangle', ['start', -12.7, 20.32], ['end', 12.7, -20.32],
             ['stroke', ['width', 0.254], ['type', 'default']], ['fill', ['type', 'background']]]]
    pins = ['symbol', Q('ESP32_DevKit_V1_30p_1_1')]

    def typ(n):
        if n == 'VIN' or n == 'GND':
            return 'power_in'
        if n == '3V3':
            return 'power_out'
        if n == 'EN':
            return 'input'
        if n in ('GPIO34', 'GPIO35', 'GPIO36/VP', 'GPIO39/VN'):
            return 'input'
        return 'bidirectional'
    for i, n in enumerate(ESP_L):
        y = 17.78 - 2.54 * i
        pins.append(['pin', typ(n), 'line', ['at', -15.24, y, 0], ['length', 2.54],
                     ['name', Q(n), ['effects', *font]], ['number', Q(str(i + 1)), ['effects', *font]]])
    for i, n in enumerate(ESP_R):
        y = 17.78 - 2.54 * i
        pins.append(['pin', typ(n), 'line', ['at', 15.24, y, 180], ['length', 2.54],
                     ['name', Q(n), ['effects', *font]], ['number', Q(str(30 - i)), ['effects', *font]]])
    s += [body, pins]
    return s


# -------------------------------------------------------------- diseño
LIBS = {}
ITEMS = []        # elementos del esquemático (wire, label, symbol, no_connect, text...)
POWER_NETS = {'+5V', 'GND'}


def need(lib, name):
    key = f'{lib}:{name}'
    if key not in LIBS:
        LIBS[key] = esp32_symbol() if lib == 'DoseMec' else lib_symbol(lib, name)
    return LIBS[key]


def font(size=1.27, bold=False):
    f = ['font', ['size', size, size]]
    if bold:
        f.append('bold')
    return f


def place(lib, name, ref, value, x, y, nets, rot=0, footprint='', fields=None, dnp=False, ref_at=(0, -8.5), val_at=(0, 8.5)):
    """Coloca un símbolo y conecta sus pines.
    nets: {número de pin: red | None (sin conexión)}."""
    sym = need(lib, name)
    pins = pins_of(sym)
    lid = f'{lib}:{name}'
    s = ['symbol', ['lib_id', Q(lid)], ['at', x, y, rot], ['unit', 1],
         ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'yes' if dnp else 'no'], ['uuid', Q(uid())],
         ['property', Q('Reference'), Q(ref), ['at', x + ref_at[0], y + ref_at[1], 0], ['effects', font(1.4, True)]],
         ['property', Q('Value'), Q(value), ['at', x + val_at[0], y + val_at[1], 0], ['effects', font()]],
         ['property', Q('Footprint'), Q(footprint), ['at', x, y, 0], ['effects', font(), 'hide']],
         ['property', Q('Datasheet'), Q(''), ['at', x, y, 0], ['effects', font(), 'hide']]]
    for k, v in (fields or {}).items():
        s.append(['property', Q(k), Q(v), ['at', x, y, 0], ['effects', font(), 'hide']])
    for num in pins:
        s.append(['pin', Q(num), ['uuid', Q(uid())]])
    s.append(['instances', ['project', Q(NAME), ['path', Q('/' + ROOT_UUID), ['reference', Q(ref)], ['unit', 1]]]])
    ITEMS.append(s)
    c, sn = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    for num, (px, py, ang, _nm) in pins.items():
        # rotación del símbolo (antihoraria en coordenadas de símbolo, Y hacia arriba)
        rx, ry = px * c - py * sn, px * sn + py * c
        ex, ey = x + rx, y - ry                                   # Y del esquemático hacia abajo
        a = math.radians(ang + rot)
        dx, dy = -round(math.cos(a)), round(math.sin(a))          # hacia fuera del cuerpo
        net = nets.get(num, 'NC')
        if net is None or net == 'NC':
            ITEMS.append(['no_connect', ['at', ex, ey], ['uuid', Q(uid())]])
            continue
        L = 5.08
        tx, ty = ex + dx * L, ey + dy * L
        ITEMS.append(['wire', ['pts', ['xy', ex, ey], ['xy', tx, ty]],
                      ['stroke', ['width', 0], ['type', 'default']], ['uuid', Q(uid())]])
        attach(net, tx, ty, dx, dy)


def attach(net, x, y, dx=1, dy=0):
    if net in POWER_NETS:
        lid = 'power:' + net
        sym = need('power', net)
        rot = 0
        if net == 'GND':
            rot = {(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): 270}[(dx, dy)]
        else:
            rot = {(0, -1): 0, (0, 1): 180, (1, 0): 270, (-1, 0): 90}[(dx, dy)]
        ref = '#PWR0' + str(len([i for i in ITEMS if i[0] == 'symbol' and str(i[1][1]).startswith('power:')]) + 1).zfill(2)
        ITEMS.append(['symbol', ['lib_id', Q(lid)], ['at', x, y, rot], ['unit', 1], ['in_bom', 'yes'], ['on_board', 'yes'],
                      ['dnp', 'no'], ['uuid', Q(uid())],
                      ['property', Q('Reference'), Q(ref), ['at', x, y, 0], ['effects', font(), 'hide']],
                      ['property', Q('Value'), Q(net), ['at', x + (3 if dx >= 0 else -3), y + (3.2 if net == 'GND' and dy >= 0 else -3.2), 0], ['effects', font(1.2)]],
                      ['property', Q('Footprint'), Q(''), ['at', x, y, 0], ['effects', font(), 'hide']],
                      ['property', Q('Datasheet'), Q(''), ['at', x, y, 0], ['effects', font(), 'hide']],
                      ['pin', Q('1'), ['uuid', Q(uid())]],
                      ['instances', ['project', Q(NAME), ['path', Q('/' + ROOT_UUID), ['reference', Q(ref)], ['unit', 1]]]]])
    else:
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
        just = 'left' if ang in (0, 90) else 'right'
        ITEMS.append(['label', Q(net), ['at', x, y, ang], ['fields_autoplaced'],
                      ['effects', font(1.27), ['justify', just, 'bottom']], ['uuid', Q(uid())]])


def pwr_flag(net, x, y):
    need('power', 'PWR_FLAG')
    ref = f'#FLG0{sum(1 for i in ITEMS if i[0] == "symbol" and i[1][1] == "power:PWR_FLAG") + 1}'
    ITEMS.append(['symbol', ['lib_id', Q('power:PWR_FLAG')], ['at', x, y, 0], ['unit', 1], ['in_bom', 'yes'], ['on_board', 'yes'],
                  ['dnp', 'no'], ['uuid', Q(uid())],
                  ['property', Q('Reference'), Q(ref), ['at', x, y, 0], ['effects', font(), 'hide']],
                  ['property', Q('Value'), Q('PWR_FLAG'), ['at', x, y - 3.5, 0], ['effects', font(1.0)]],
                  ['property', Q('Footprint'), Q(''), ['at', x, y, 0], ['effects', font(), 'hide']],
                  ['property', Q('Datasheet'), Q(''), ['at', x, y, 0], ['effects', font(), 'hide']],
                  ['pin', Q('1'), ['uuid', Q(uid())]],
                  ['instances', ['project', Q(NAME), ['path', Q('/' + ROOT_UUID), ['reference', Q(ref)], ['unit', 1]]]]])
    ITEMS.append(['wire', ['pts', ['xy', x, y], ['xy', x, y + 5.08]], ['stroke', ['width', 0], ['type', 'default']], ['uuid', Q(uid())]])
    attach(net, x, y + 5.08, 0, 1)


def block(x0, y0, x1, y1, title):
    ITEMS.append(['rectangle', ['start', x0, y0], ['end', x1, y1],
                  ['stroke', ['width', 0.35], ['type', 'dash'], ['color', 31, 95, 139, 1]], ['fill', ['type', 'none']], ['uuid', Q(uid())]])
    ITEMS.append(['text', Q(title), ['at', x0 + 2, y0 + 5, 0], ['effects', font(2.2, True), ['justify', 'left', 'bottom']], ['uuid', Q(uid())]])


def note(x, y, txt, size=1.5):
    ITEMS.append(['text', Q(txt), ['at', x, y, 0], ['effects', font(size), ['justify', 'left', 'bottom']], ['uuid', Q(uid())]])


# ---------------------------------------------------------------- circuito
# 1) Alimentación: adaptador 5 V 2 A -> jack J1 -> diodo de polaridad D1 -> +5V.
block(12, 22, 132, 122, '1. ALIMENTACION (placa de distribucion)')
place('Connector', 'Barrel_Jack', 'J1', 'Jack DC 5.5x2.1 (5 V 2 A)', 30, 60, {'1': 'VIN_JACK', '2': 'GND'})
place('Device', 'D_Schottky', 'D1', 'SS34 (polaridad)', 72, 52, {'2': 'VIN_JACK', '1': '+5V'})
place('Device', 'C_Polarized', 'C1', '470uF 16V', 100, 70, {'1': '+5V', '2': 'GND'})
place('Device', 'C', 'C2', '100nF', 120, 70, {'1': '+5V', '2': 'GND'})
pwr_flag('VIN_JACK', 52, 85)
pwr_flag('+5V', 72, 85)
pwr_flag('GND', 92, 85)
note(16, 112, 'Adaptador externo 5 V / 2 A. Entra por el paso de cable de la pared derecha.')
note(16, 117, 'D1 protege contra polaridad invertida (caida ~0.4 V). C1 absorbe los picos del motor.')

# 2) Microcontrolador: ESP32 DevKit V1. JP1 separa VIN al programar por USB.
block(142, 22, 262, 172, '2. MICROCONTROLADOR')
place('Jumper', 'Jumper_2_Open', 'JP1', 'VIN ESP32 (quitar al programar por USB)', 175, 40, {'1': '+5V', '2': 'ESP_VIN'}, val_at=(0, 9))
pwr_flag('ESP_VIN', 200, 32)
esp_nets = {str(i + 1): None for i in range(15)}
esp_nets.update({str(30 - i): None for i in range(15)})
esp_nets['14'] = 'GND'           # GND (lado izquierdo)
esp_nets['15'] = 'ESP_VIN'       # VIN
esp_nets['17'] = 'GND'           # GND (lado derecho)
esp_nets['30'] = 'BOTON'         # GPIO23
esp_nets['26'] = 'BUZZER'        # GPIO21
esp_nets['25'] = 'IN4'           # GPIO19
esp_nets['24'] = 'IN3'           # GPIO18
esp_nets['22'] = 'IN2'           # GPIO17
esp_nets['21'] = 'IN1'           # GPIO16
place('DoseMec', 'ESP32_DevKit_V1_30p', 'U1', 'ESP32 DevKit V1 (WROOM-32)', 202, 100, esp_nets, ref_at=(0, -23), val_at=(0, 24),
      fields={'Nota': 'LED integrado en GPIO2; USB para programar y monitor serie 115200'})
note(146, 160, 'GPIO2 = LED integrado (se enciende mientras gira). USB = programacion y monitor serie.')
note(146, 165, '3V3 no se usa: el pulsador trabaja con el pull-up interno de GPIO23.')

# 3) Driver y motor: modulo ULN2003 + 28BYJ-48 (conector de 5 hilos con llave).
block(272, 22, 408, 122, '3. DRIVER Y MOTOR (modulo ULN2003)')
place('Transistor_Array', 'ULN2003A', 'U2', 'ULN2003A (modulo ULN2003)', 310, 70,
      {'1': 'IN1', '2': 'IN2', '3': 'IN3', '4': 'IN4', '5': None, '6': None, '7': None,
       '8': 'GND', '9': '+5V', '16': 'BOBINA_A', '15': 'BOBINA_B', '14': 'BOBINA_C', '13': 'BOBINA_D',
       '12': None, '11': None, '10': None}, ref_at=(-6, -15), val_at=(0, 30))
place('Motor', 'Stepper_Motor_unipolar_5pin', 'M1', '28BYJ-48 5 V', 378, 70,
      {'4': 'BOBINA_A', '5': 'BOBINA_C', '1': 'BOBINA_B', '2': 'BOBINA_D', '3': '+5V'}, ref_at=(10, -2), val_at=(0, 12))
note(276, 108, 'El modulo trae ULN2003A (con diodos de rueda libre a COM) y 4 LED de fase.')
note(276, 113, 'El motor se enchufa al conector de 5 pines del modulo (comun rojo a +5V).')
note(276, 118, 'IN1-IN4 aceptan logica de 3.3 V: VI(on) max 2.4 V a 200 mA.')

# 4) Entrada: pulsador 6x6 en la tapa de servicio, con conector J3 para quitar la tapa.
block(12, 132, 132, 202, '4. ENTRADA (pulsador en la tapa)')
place('Connector_Generic', 'Conn_01x02', 'J3', 'Conector 2 pines (tapa)', 40, 165, {'1': 'BOTON', '2': 'GND'})
place('Switch', 'SW_Push', 'SW1', 'Pulsador tactil 6x6', 95, 160, {'1': 'BOTON', '2': 'GND'})
note(16, 192, 'Activo en bajo: GPIO23 con pull-up interno; al pulsar se une a GND.')
note(16, 197, 'Antirrebote por software (15 ms). Cables por la esquina interior de la tapa.')

# 5) Salida: zumbador activo con transistor (opcional).
block(272, 132, 408, 202, '5. SALIDA (zumbador, opcional)')
place('Device', 'R', 'R1', '1k', 300, 170, {'1': 'BUZZER', '2': 'BZ_BASE'}, rot=90)
place('Transistor_BJT', 'PN2222A', 'Q1', 'PN2222A', 345, 170, {'2': 'BZ_BASE', '3': 'BZ_NEG', '1': 'GND'})
place('Device', 'Buzzer', 'BZ1', 'Zumbador activo 5 V', 385, 160, {'1': '+5V', '2': 'BZ_NEG'})
note(276, 192, 'GPIO21 en alto enciende el zumbador (Q1 en saturacion). Si no se usa,')
note(276, 197, 'pon PIN_BUZZER = -1 en el firmware y no montes R1, Q1 ni BZ1.')

note(12, 212, 'Pastillero V4 - firmware Firmware_ESP32/pastillero_esp32: IN1-IN4 = GPIO16-19, BOTON = GPIO23, BUZZER = GPIO21, LED = GPIO2.', 1.6)
note(12, 218, 'Todas las tierras son comunes (GND). Motor: ~240 mA al girar; ESP32: ~80 mA sin WiFi. Consumo total < 0.5 A; fuente de 2 A con margen.', 1.6)

# ---------------------------------------------------------------- archivo
sch = ['kicad_sch', ['version', 20230121], ['generator', 'eeschema'], ['uuid', Q(ROOT_UUID)], ['paper', Q('A3')],
       ['title_block', ['title', Q('Pastillero DoseMec V4 - Sistema electronico')], ['date', Q('2026-12-01')],
        ['rev', Q('V4.1')], ['company', Q('Equipo DOSEMEC - Prototipos Electromecanicos')],
        ['comment', 1, Q('ESP32 DevKit V1 + ULN2003 + 28BYJ-48 + pulsador 6x6')],
        ['comment', 2, Q('Generado con generar_esquematico.py (KiCad 7)')]],
       ['lib_symbols', *LIBS.values()], *ITEMS,
       ['sheet_instances', ['path', Q('/'), ['page', Q('1')]]]]
(HERE / f'{NAME}.kicad_sch').write_text(dump(sch) + '\n')
pro = {"meta": {"filename": f"{NAME}.kicad_pro", "version": 1}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
       "sheets": [[ROOT_UUID, ""]], "text_variables": {}}
(HERE / f'{NAME}.kicad_pro').write_text(json.dumps(pro, indent=2) + '\n')
print('OK', len(ITEMS), 'elementos;', len(LIBS), 'símbolos')
