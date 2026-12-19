#!/usr/bin/env python3
"""Sends the images in a folder to the board and prints the classification.

Usage: python tools/send_images.py [folder] [--port /dev/cu.usbmodemXXXX]
Images are resized to 96x96 according to --mode (fit: longest side to 96 with black
padding; crop: center crop; squash: stretch).
"""
import argparse
import glob
import os
import sys
import time
import serial
from serial.tools import list_ports
from PIL import Image, ImageOps

SIZE = 96
CHUNK = 192  # must match the firmware
PIECE = 32   # max size of each USB write
EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def find_port():
    for p in list_ports.comports():
        if "usbmodem" in p.device or "ttyACM" in p.device:
            return p.device
    sys.exit("Board not found. Connect it or use --port.")


def to_bytes(path, mode="fit"):
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if mode == "crop":      # center crop, short side to 96
        img = ImageOps.fit(img, (SIZE, SIZE), Image.BILINEAR)
        return img.tobytes()
    if mode == "squash":    # stretch to 96x96, ignoring aspect ratio
        return img.resize((SIZE, SIZE), Image.BILINEAR).tobytes()
    img.thumbnail((SIZE, SIZE), Image.BILINEAR)  # fit: letterbox negro
    canvas = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
    canvas.paste(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
    return canvas.tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default="images")
    ap.add_argument("--port")
    ap.add_argument("--mode", choices=["fit", "crop", "squash"], default="fit",
                    help="fit=black letterbox (default), crop=center crop, squash=stretch")
    a = ap.parse_args()

    files = sorted(f for f in glob.glob(os.path.join(a.folder, "**", "*"), recursive=True)
                   if f.lower().endswith(EXTS))
    if not files:
        sys.exit(f"No images in '{a.folder}'.")

    port = a.port or find_port()
    print(f"Connecting to {port} ...")
    ser = serial.Serial(port, 115200, timeout=2, write_timeout=10)
    time.sleep(2)
    ser.reset_input_buffer()

    stats = {}
    print(f"\nMode: {a.mode}   (✓ = correct, ✗ = wrong; the percentages are how likely the model thinks each class is)\n")
    header_done = False
    for f in files:
        try:
            ser.write(b"IMG!")
            data = to_bytes(f, a.mode)
            for i in range(0, len(data), CHUNK):
                chunk = data[i:i + CHUNK]
                # The board drops data on USB packets of 64 bytes or more: send in 32-byte pieces
                for j in range(0, len(chunk), PIECE):
                    ser.write(chunk[j:j + PIECE])
                    time.sleep(0.002)
                if ser.read(1) != b"k":
                    raise TimeoutError
        except (serial.SerialTimeoutException, TimeoutError):
            print(
                f"{f}: the board is not acknowledging data (is the right firmware loaded?)")
            break
        line, deadline, timing = "", time.time() + 15, ""
        while time.time() < deadline:
            line = ser.readline().decode(errors="replace").strip()
            if line.startswith("TIMING"):
                timing = line[len("TIMING "):]
            if line.startswith(("RESULT", "ERROR")):
                break
        if line.startswith("RESULT"):
            parts = line.split()[1:-1]
            scores = {k: float(v) for k, v in (p.split("=") for p in parts)}
            best = max(scores, key=scores.get)
            true = os.path.basename(f).rsplit("_", 1)[0]
            ok, n = stats.get(true, (0, 0))
            stats[true] = (ok + (best == true), n + 1)
            nn = dict(t.split("=") for t in timing.split()).get("nn_ms", "0")
            if not header_done:
                header_done = True
                cols = "".join(f"{c:>11}" for c in scores)
                print(f"    {'image':<18}{cols}   inf. time")
                print("    " + "-" * (18 + 11 * len(scores) + 12))
            row = "".join(f"{v:>10.0%} " for v in scores.values())
            print(f" {'✓' if best == true else '✗'}  {os.path.basename(f):<18}"
                  f"{row}  {nn} ms", flush=True)
        elif line.startswith("ERROR"):
            print(f"{f}: {line}")
        else:
            print(f"{f}: no response from the board. Is this project's firmware uploaded "
                  f"and the serial monitor closed?")
            break

    print("\nResults per class:")
    total_ok = total_n = 0
    for k, (ok, n) in sorted(stats.items()):
        total_ok, total_n = total_ok + ok, total_n + n
        print(f"  {k:<10} {ok:>2}/{n:<2}  {'█' * ok}{'░' * (n - ok)}  {ok / n:.0%}")
    if total_n:
        print(
            f"  {'TOTAL':<10} {total_ok:>2}/{total_n:<2}  {total_ok / total_n:.0%}")


if __name__ == "__main__":
    main()
