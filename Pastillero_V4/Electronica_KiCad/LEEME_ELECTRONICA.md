# Electrónica del Pastillero V4 (KiCad)

Esquemático, lista de materiales, distribución física y verificación eléctrica del montaje fijo dentro de la carcasa. El documento para entregar está en [`Entregables/Entregable_Diseno_Electronico_DoseMec.pdf`](../../Entregables/Entregable_Diseno_Electronico_DoseMec.pdf).

| Archivo | Qué es |
|---|---|
| `Pastillero_V4_electronica.kicad_sch` / `.kicad_pro` | Esquemático editable. Se abre con KiCad 7 u 8 |
| `Pastillero_V4_electronica.pdf` / `.svg` | Esquemático exportado (hoja A3, con cajetín) |
| `BOM_electronica.csv` | Lista de materiales (C01 a C12) |
| `diagrama_bloques.png` | Diagrama de bloques |
| `distribucion_fisica.png` | Dónde va cada módulo dentro de la carcasa, con las medidas del CAD |
| `netlist.xml` | Netlist exportada por KiCad |
| `validacion_electrica.txt` / `.json` | Resultado de la verificación eléctrica: 0 errores |
| `generar_esquematico.py` | Genera el esquemático a partir de las librerías oficiales de KiCad |
| `validar_electronica.py` | Verificación equivalente al ERC sobre la netlist; también compara los pines con el firmware |
| `figuras_electronica.py` | Genera el diagrama de bloques y el plano de distribución |

## Resumen del circuito

- **Alimentación:**
  - Un adaptador de 5 V / 2 A entra por el paso de cable de la pared derecha y llega al jack J1 de la placa de distribución.
  - El diodo D1 (SS34) protege contra polaridad invertida, y C1 (470 µF) y C2 (100 nF) absorben los picos del motor. Del diodo sale el riel +5V.
  - El riel +5V alimenta el módulo ULN2003, el zumbador y, a través del jumper JP1, el VIN del ESP32. Todas las tierras son comunes.
- **Control:** ESP32 DevKit V1 con estos pines:

  | Señal | Pin del ESP32 |
  |---|---|
  | IN1–IN4 del ULN2003 | GPIO16, 17, 18 y 19 |
  | Botón (pull-up interno) | GPIO23 |
  | Zumbador, a través de R1 y Q1 | GPIO21 |
  | LED integrado | GPIO2 |

  Son los mismos pines que usa `Firmware_ESP32/pastillero_esp32`.
- **Motor:** el 28BYJ-48 se enchufa al conector de 5 pines del módulo ULN2003.
- **Botón:** pulsador táctil de 6 × 6 mm en la tapa de servicio. Lleva el conector J3 para poder quitar la tapa.

Para programar por USB, quita JP1 si tu placa no tiene un diodo entre el USB y el pin VIN.

## Regenerar

Necesita KiCad 7 o posterior (`apt install kicad kicad-symbols`) y graphviz.

```
python generar_esquematico.py
kicad-cli sch export pdf -o Pastillero_V4_electronica.pdf Pastillero_V4_electronica.kicad_sch
kicad-cli sch export svg -o . Pastillero_V4_electronica.kicad_sch
kicad-cli sch export netlist --format kicadxml -o netlist.xml Pastillero_V4_electronica.kicad_sch
python validar_electronica.py
python figuras_electronica.py
```

KiCad 7 no tiene ERC por línea de comandos; `kicad-cli sch erc` existe desde KiCad 8. Por eso `validar_electronica.py` aplica esas reglas a la netlist. Al abrir el esquemático en KiCad se puede correr también el ERC normal: **Inspeccionar → Verificador de reglas eléctricas**.
