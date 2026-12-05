"""Track preview without race data: python3 preview.py <track_dir> <out_dir> [x,y,r ...]
Builds the top-view world for a track-database entry and saves the full art (+ optional crops around world points)."""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "shorts", "engine"))
from topview import World, PPM
from PIL import Image
td, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
T = json.load(open(f"{td}/track.json"))
STYLE = {k: (tuple(v) if isinstance(v, list) else v) for k, v in T.get("render_style", {}).items()}
C = np.loadtxt(f"{td}/centreline.csv", delimiter=",", skiprows=1)[:, 1:3]
w = World(C, 0, half=T.get("half", 7.0), biome="parking", objects=f"{td}/objects_osm.json", samples=None, style=STYLE)
np.save(f"{out}/art_meta.npy", np.array([w.x0, w.y1]))
im = Image.fromarray(w.A); im.save(f"{out}/art.png")
im.resize((w.w // 4, w.h // 4), Image.NEAREST).save(f"{out}/full_small.png")
for k, a in enumerate(sys.argv[3:]):
    x, y, r = map(float, a.split(",")); q = w.to_art(np.array([x, y]))
    box = tuple(int(v) for v in (q[0] - r * PPM, q[1] - r * PPM, q[0] + r * PPM, q[1] + r * PPM))
    im.crop(box).save(f"{out}/crop{k}.png")
print(w.w, w.h, w.x0, w.y1)
