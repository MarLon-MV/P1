# MarLon-project-1 — Edge Impulse en Arduino Nano 33 BLE Sense (PlatformIO)

Proyecto de clasificación de imágenes con TinyML que corre en una placa **Arduino Nano 33 BLE Sense**, compilado y subido con **PlatformIO**.

## Origen del proyecto

Partimos de la carpeta de librería Arduino generada por **Edge Impulse** (`MarLon-project-1_inferencing`, exportada desde el proyecto *MarLon-project-1*, impulse #1). A partir de ella:

- La librería del modelo se copió a [lib/MarLon-project-1_inferencing/](lib/MarLon-project-1_inferencing/) (sin la carpeta `examples/`).
- El ejemplo `examples/nano_ble33_sense/nano_ble33_sense_camera` se adaptó a [src/main.cpp](src/main.cpp) para PlatformIO. Los cambios fueron:
  - Se añadió `#include <Arduino.h>`.
  - Se añadieron los prototipos de función, que el IDE de Arduino genera solo y PlatformIO no.
- Se creó [platformio.ini](platformio.ini) para la placa `nano33ble`.

## Modelo

| | |
|---|---|
| Sensor | Cámara |
| Entrada | Imagen 96×96 |
| Clases | `background`, `coin`, `hard_case`, `pen` |

## Hardware necesario

- Arduino Nano 33 BLE Sense.
- Módulo de cámara **OV7675**. La placa no trae cámara integrada y sin ella el sketch falla al iniciar.

## Estructura

```
platformio.ini                       configuración de PlatformIO
src/main.cpp                         captura de la cámara + inferencia
lib/MarLon-project-1_inferencing/    librería del modelo exportada por Edge Impulse
```

## Uso

Abre esta carpeta en VS Code con la extensión PlatformIO, o usa la terminal:

```
pio run                  # compilar
pio run -t upload        # subir a la placa
pio device monitor       # monitor serie (115200)
```

Si la placa no aparece como puerto, pulsa dos veces el botón de reset para entrar en modo bootloader.

## Actualizar el modelo

Si se vuelve a entrenar en Edge Impulse, se descarga la nueva librería Arduino y se reemplaza el contenido de `lib/MarLon-project-1_inferencing/`. Si cambia el nombre del proyecto, hay que actualizar el `#include` en `src/main.cpp`.
