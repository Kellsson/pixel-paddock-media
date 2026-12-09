"""Rasterise the brand pixel SVGs 1:1 (integer rects, crisp edges) into png/ for the render engines.
Usage: python3 build_png.py   (needs rsvg-convert)"""
import os, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)); M = json.load(open(os.path.join(HERE, "manifest.json")))
for name, a in M["assets"].items():
    src = os.path.join(HERE, "svg", os.path.basename(a["svg"])); dst = os.path.join(HERE, "png", name + ".png")
    subprocess.run(["rsvg-convert", "-w", str(a["width"]), "-h", str(a["height"]), "-o", dst, src], check=True)
print("done", len(M["assets"]))
