#!/usr/bin/env python3
"""Envía las imágenes de una carpeta a la placa y muestra la clasificación.

Uso:  python tools/send_images.py [carpeta] [--port /dev/cu.usbmodemXXXX]
Las imágenes se ajustan a 96x96 (lado largo a 96, relleno negro), como
indica el modelo (resize mode: fit longest axis).
"""
import argparse, glob, os, sys, time
import serial
from serial.tools import list_ports
from PIL import Image, ImageOps

SIZE = 96
EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def find_port():
    for p in list_ports.comports():
        if "usbmodem" in p.device or "ttyACM" in p.device:
            return p.device
    sys.exit("No se encontró la placa. Conéctala o usa --port.")


def to_bytes(path):
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    img.thumbnail((SIZE, SIZE), Image.BILINEAR)
    canvas = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
    canvas.paste(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
    return canvas.tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default="images")
    ap.add_argument("--port")
    a = ap.parse_args()

    files = sorted(f for f in glob.glob(os.path.join(a.folder, "**", "*"), recursive=True)
                   if f.lower().endswith(EXTS))
    if not files:
        sys.exit(f"No hay imágenes en '{a.folder}'.")

    ser = serial.Serial(a.port or find_port(), 115200, timeout=10)
    time.sleep(2)
    ser.reset_input_buffer()

    for f in files:
        ser.write(b"IMG!" + to_bytes(f))
        while True:
            line = ser.readline().decode(errors="replace").strip()
            if not line:
                print(f"{f}: sin respuesta de la placa"); break
            if line.startswith(("RESULT", "ERROR")):
                if line.startswith("RESULT"):
                    parts = line.split()[1:-1]
                    scores = {k: float(v) for k, v in (p.split("=") for p in parts)}
                    best = max(scores, key=scores.get)
                    ms = line.split("time_ms=")[1]
                    print(f"{f}: {best} ({scores[best]:.0%})  {scores}  {ms} ms")
                else:
                    print(f"{f}: {line}")
                break


if __name__ == "__main__":
    main()
