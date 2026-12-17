# MarLon-project-1 — Edge Impulse en Arduino Nano 33 BLE Sense (PlatformIO)

Proyecto de clasificación de imágenes con TinyML que corre en una placa **Arduino Nano 33 BLE Sense**, compilado y subido con **PlatformIO**.

## Origen del proyecto

Partimos de la carpeta de librería Arduino generada por **Edge Impulse** (`MarLon-project-1_inferencing`, exportada desde el proyecto *MarLon-project-1*, impulse #1). A partir de ella:

- La librería del modelo se copió a [lib/MarLon-project-1_inferencing/](lib/MarLon-project-1_inferencing/) (sin la carpeta `examples/`).
- [src/main.cpp](src/main.cpp) es un firmware propio que recibe imágenes por USB y las clasifica (sin cámara).
- Se creó [platformio.ini](platformio.ini) para la placa `nano33ble`.

## Modelo

| | |
|---|---|
| Sensor | Cámara |
| Entrada | Imagen 96×96 |
| Clases | `background`, `coin`, `hard_case`, `pen` |

## Hardware necesario

- Arduino Nano 33 BLE Sense.
- Cable USB. No hace falta cámara: las fotos se envían desde el PC.

## Estructura

```
platformio.ini                       configuración de PlatformIO
src/main.cpp                         firmware: recibe imagen por serie + inferencia
tools/send_images.py                 envía las fotos de images/ a la placa
images/                              fotos de prueba (jpg, png, bmp, webp)
lib/MarLon-project-1_inferencing/    librería del modelo exportada por Edge Impulse
```

## Uso

Abre esta carpeta en VS Code con la extensión PlatformIO, o usa la terminal:

```
pio run                  # compilar
pio run -t upload        # subir a la placa
pio device monitor       # monitor serie (115200)
```

## Probar con fotos

1. Pon tus fotos en [images/](images/) (puedes usar subcarpetas).
2. Sube el firmware (`pio run -t upload`) y cierra el monitor serie.
3. Ejecuta:
   ```
   pip install pyserial pillow
   python tools/send_images.py images
   ```
   Para cada foto imprime la clase ganadora, las probabilidades y el tiempo de inferencia en la placa.

Las fotos se ajustan a 96×96 con el lado largo a 96 y relleno negro, según el modelo (*fit longest axis*).

Si la placa no aparece como puerto, pulsa dos veces el botón de reset para entrar en modo bootloader.

## Actualizar el modelo

Si se vuelve a entrenar en Edge Impulse, se descarga la nueva librería Arduino y se reemplaza el contenido de `lib/MarLon-project-1_inferencing/`. Si cambia el nombre del proyecto, hay que actualizar el `#include` en `src/main.cpp`.
