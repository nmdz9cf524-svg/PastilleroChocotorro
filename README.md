# Pastillero Chocotorro

Dispensador de pastillas con botón: disco con 12 cavidades, cono repartidor, motor 28BYJ-48 y ESP32. Cada pulsación gira el disco 30° y entrega una pastilla.

| Carpeta | Contenido |
|---|---|
| [`Pastillero_V4/`](Pastillero_V4/LEEME_V4.md) | **Versión actual del diseño 3D.** Placas listas para imprimir en [`Pastillero_V4/Impresion_255x255/`](Pastillero_V4/Impresion_255x255/LEEME_IMPRESION.md), guía animada de ensamble y simulación del botón en `Pastillero_V4/Guia_visual/`. |
| [`Pastillero_V3/`](Pastillero_V3/LEEME_PRIMERO.txt) | Versión anterior (STL, STEP, guía PDF y código CAD). V4 reutiliza su cono y parte de su geometría. |
| [`Firmware_ESP32/`](Firmware_ESP32/LEEME_FIRMWARE.md) | Sketch de Arduino para el ESP32: cada pulsación del botón gira el disco 30° y entrega una pastilla. |
| [`Pastillero_V4/Electronica_KiCad/`](Pastillero_V4/Electronica_KiCad/LEEME_ELECTRONICA.md) | Esquemático en KiCad, lista de materiales, distribución física y verificación eléctrica. |
| `Entregables/` | Documentos del curso en PDF: entregable final de avance y entregable de diseño electrónico. |
| `Guia_visual/` | Guía de ensamble en HTML y video tutorial del ESP32 (V3). |

Prototipo sin validación física. No lo uses como único medio para administrar medicación.
