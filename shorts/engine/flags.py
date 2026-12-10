"""Pixel flags (12x8 art px, simplified) for the 2026 calendar countries.
flag(country, scale=3) -> RGBA PIL image with a 1-art-px dark outline. Country names as in Jolpica (Location.country).
"""
import numpy as np
from PIL import Image

R, Wh, G, Bl, Y, K = (218, 37, 41), (240, 236, 226), (0, 140, 69), (0, 56, 147), (252, 209, 22), (20, 18, 15)
NAVY, MAROON, BROWN = (1, 33, 105), (138, 21, 56), (120, 80, 40)

def _h(*cols, w=None):                       # horizontal bands (weights optional)
    w = w or [1] * len(cols); a = np.zeros((8, 12, 3), np.uint8); edges = np.round(np.cumsum([0] + w) / sum(w) * 8).astype(int)
    for c, y0, y1 in zip(cols, edges[:-1], edges[1:]): a[y0:y1] = c
    return a

def _v(*cols, w=None):                       # vertical bands
    w = w or [1] * len(cols); a = np.zeros((8, 12, 3), np.uint8); edges = np.round(np.cumsum([0] + w) / sum(w) * 12).astype(int)
    for c, x0, x1 in zip(cols, edges[:-1], edges[1:]): a[:, x0:x1] = c
    return a

def _px(a, pts, c):
    for x, y in pts: a[y, x] = c
    return a

def _uk(a=None, w=12, h=8):
    a = np.zeros((h, w, 3), np.uint8) if a is None else a; a[:] = NAVY
    for x in range(w):                                   # diagonals
        y = int(round(x * (h - 1) / (w - 1))); a[y, x] = Wh; a[h - 1 - y, x] = Wh
    a[h // 2 - 1:h // 2 + 1, :] = Wh; a[:, w // 2 - 1:w // 2 + 1] = Wh
    a[h // 2 - 1:h // 2 + 1, :][:, :] = R; a[:, w // 2 - 1:w // 2 + 1] = R
    return a

def _usa():
    a = _h(*([R, Wh] * 4)); a[:4, :5] = NAVY
    return _px(a, [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)], Wh)

def _japan():
    a = _h(Wh); return _px(a, [(x, y) for y in range(2, 6) for x in range(4, 8) if not ((x in (4, 7)) and (y in (2, 5)))], R)

def _brazil():
    a = _h(G); dia = [(x, y) for y in range(1, 7) for x in range(1, 11) if abs(x - 5.5) / 5 + abs(y - 3.5) / 3 <= 1]
    _px(a, dia, Y); return _px(a, [(5, 3), (6, 3), (5, 4), (6, 4), (4, 3), (7, 4)], Bl)

DESIGNS = {
    "Australia": lambda: _px(_uk(_h(NAVY)) if False else (lambda a: (a.__setitem__((slice(0, 4), slice(0, 6)), _uk(w=6, h=4)), a)[1])(_h(NAVY)),
                             [(8, 2), (10, 4), (8, 6), (3, 6), (9, 5)], Wh),
    "China": lambda: _px(_h(R), [(2, 2), (1, 3), (2, 3), (3, 3), (2, 4), (4, 1), (5, 2), (5, 4), (4, 5)], Y),
    "Japan": _japan,
    "USA": _usa,
    "Canada": lambda: _px(_v(R, Wh, R, w=[1, 2, 1]), [(5, 2), (6, 2), (4, 3), (5, 3), (6, 3), (7, 3), (5, 4), (6, 4), (5, 5), (6, 5), (6, 6) if False else (5, 6)], R),
    "Monaco": lambda: _h(R, Wh),
    "Spain": lambda: _h(R, Y, R, w=[1, 2, 1]),
    "Austria": lambda: _h(R, Wh, R),
    "UK": lambda: _uk(),
    "Belgium": lambda: _v(K, Y, R),
    "Hungary": lambda: _h(R, Wh, G),
    "Netherlands": lambda: _h(R, Wh, Bl),
    "Italy": lambda: _v(G, Wh, R),
    "Azerbaijan": lambda: _px(_h((0, 181, 226), R, G), [(5, 3), (5, 4), (6, 3) if False else (6, 2), (6, 5), (7, 3)], Wh),
    "Malaysia": lambda: _px((lambda a: (a.__setitem__((slice(0, 4), slice(0, 6)), NAVY), a)[1])(_h(*([R, Wh] * 4))), [(2, 1), (1, 2), (2, 2) if False else (3, 2), (2, 3), (4, 1)], Y),
    "Singapore": lambda: _px(_h(R, Wh), [(2, 1), (1, 2), (2, 3), (4, 1), (5, 2), (4, 3)], Wh),
    "Mexico": lambda: _px(_v(G, Wh, R), [(5, 3), (6, 3), (5, 4), (6, 4)], BROWN),
    "Brazil": _brazil,
    "Qatar": lambda: _px(_v(Wh, MAROON, w=[1, 2]), [(4, 1), (4, 3), (4, 5), (4, 7)], Wh),
    "UAE": lambda: (lambda a: (a.__setitem__((slice(None), slice(0, 3)), R), a)[1])(_h(G, Wh, K)),
}

def flag(country, scale=3, dim=False):
    a = DESIGNS.get(country, lambda: _h((90, 84, 72)))().astype(float)
    if dim: a = a * 0.35 + np.array([20, 18, 15]) * 0.65
    im = Image.fromarray(a.astype(np.uint8)).resize((12 * scale, 8 * scale), Image.NEAREST)
    out = Image.new("RGBA", (12 * scale + 2 * scale, 8 * scale + 2 * scale), (88, 80, 66, 255)); out.paste(im, (scale, scale))
    return out

if __name__ == "__main__":
    names = list(DESIGNS); sheet = Image.new("RGB", (len(names) * 60, 60), (20, 18, 15))
    for i, n in enumerate(names): f = flag(n, 4); sheet.paste(f, (i * 60 + 2, 14), f)
    sheet.save("/tmp/flags.png"); print(len(names))


# ---- large flags as a world background (track maps): stripes from the 12x8 design, plus a pixel emblem where the flag has one ----
WORLD = {"Mexico": lambda: _v(G, Wh, R)}


def _brazil_world(nx, ny):
    """Brazil at world scale: green, yellow diamond (vertices 1.7/20 of the width and height from the edges), blue disc with a white band and a few stars"""
    g = np.zeros((ny, nx, 3)); g[:] = (0, 156, 59)
    yy, xx = np.mgrid[0:ny, 0:nx] + 0.5; cx, cy = nx / 2, ny / 2
    mx, my = nx * 1.7 / 20, ny * 1.7 / 14
    g[np.abs(xx - cx) / (cx - mx) + np.abs(yy - cy) / (cy - my) <= 1] = (255, 223, 0)
    r = min(nx, ny) * 3.5 / 14; d = np.hypot(xx - cx, yy - cy); disc = d <= r
    g[disc] = (0, 39, 118)
    band = disc & (np.abs(np.hypot(xx - (cx - 2 * r), yy - (cy + 4.2 * r)) - 4.6 * r) <= max(0.6, r * 0.1))   # the motto band (no text)
    g[band] = (240, 236, 226)
    rng = np.random.default_rng(1)
    for _ in range(int(r * 1.2)):
        a_, rr = rng.random() * np.pi + 0.1, (0.3 + 0.6 * rng.random()) * r
        y_, x_ = int(cy + np.sin(a_) * rr * 0.9), int(cx + np.cos(a_) * rr)
        if 0 <= y_ < ny and 0 <= x_ < nx and disc[y_, x_] and not band[y_, x_]: g[y_, x_] = (240, 236, 226)
    return g
def _uk_world(nx, ny):
    """Union Jack at world scale (proportions of the 60x30 construction, stretched to the grid): navy field, white saltire with the
    counterchanged red saltire, white cross 10/60, red cross 6/60"""
    g = np.zeros((ny, nx, 3)); g[:] = (1, 33, 105)
    yy, xx = np.mgrid[0:ny, 0:nx] + 0.5; u, v = xx / nx * 60, yy / ny * 30          # flag units
    d1 = (u / 60 - v / 30) * np.hypot(60, 30) / np.sqrt(2) * np.sqrt(2) / 2           # distance-ish to the diagonals in flag units
    k = np.hypot(60, 30)
    da = np.abs(30 * u - 60 * v) / k; db = np.abs(30 * u + 60 * v - 1800) / k         # perpendicular distance to both diagonals
    g[(da <= 3) | (db <= 3)] = (240, 236, 226)
    upper = v < 15; left = u < 30
    # red saltire, 2 units, offset (counterchanged): on the clockwise side of each diagonal arm
    sa = (30 * u - 60 * v) / k; sb = (30 * u + 60 * v - 1800) / k
    red = ((sa > 0) & (sa <= 2) & left) | ((sa < 0) & (sa >= -2) & ~left) | ((sb < 0) & (sb >= -2) & ~left) | ((sb > 0) & (sb <= 2) & left)
    g[red] = (200, 16, 46)
    g[(np.abs(u - 30) <= 5) | (np.abs(v - 15) <= 5)] = (240, 236, 226)
    g[(np.abs(u - 30) <= 3) | (np.abs(v - 15) <= 3)] = (200, 16, 46)
    return g
WORLD_FN = {"Brazil": _brazil_world, "UK": _uk_world}                    # flags whose shapes need the real grid (diamonds, discs)                 # the small design's emblem dot is replaced by the big emblem below
EMBLEM_PAL = {"B": (128, 84, 40), "b": (88, 56, 28), "Y": (230, 180, 40), "G": (46, 132, 64), "g": (30, 100, 48), "W": (60, 130, 200)}
EMBLEM = {"Mexico": [                                     # eagle on a cactus, lake and wreath (simplified)
    "........................",
    "..........bb............",
    "...BB....bBBb......BB...",
    "..BBBB..YbBBb.....BBBB..",
    "..BBBBB..bBBB....BBBBB..",
    "...BBBBB.BBBBB..BBBBB...",
    "....BBBBBBBBBBBBBBBB....",
    ".....BBBBBBBBBBBBBB.....",
    "......bBBBBBBBBBBb......",
    ".......bBBBBBBBBb.......",
    "........bBBBBBBb........",
    ".........bBbbBb.........",
    ".........Y.GG.Y.........",
    "..........GGGG..........",
    ".......GG.GGGG.GG.......",
    ".......GGGGGGGGGG.......",
    "..........GGGG..........",
    "..g......bbbbbb......g..",
    "...g...WWWWWWWWWW...g...",
    "....gg............gg....",
    "......gggg....gggg......",
    "........................"]}

def mute(c, k=0.5, dark=0.78):
    c = np.asarray(c, float); lum = c @ np.array([0.3, 0.59, 0.11])
    return np.clip((c * (1 - k) + lum[..., None] * k) * dark, 0, 255)

def world_flag(country, nx, ny, k=0.5, dark=0.78, centre=None, scale=1):
    """flag on a grid of nx x ny cells (RGB float, muted). Stripes stretch to the whole grid; the emblem keeps square cells, centred."""
    if country in WORLD_FN: g = WORLD_FN[country](nx, ny).astype(float)
    else:
        base = (WORLD.get(country) or DESIGNS.get(country, lambda: _h((90, 84, 72))))()
        yi = np.minimum((np.arange(ny) * 8 / ny).astype(int), 7); xi = np.minimum((np.arange(nx) * 12 / nx).astype(int), 11)
        g = base[yi][:, xi].astype(float)
    em = EMBLEM.get(country)
    if em:
        em = [''.join(ch * scale for ch in row) for row in em for _ in range(scale)]
        eh, ew = len(em), len(em[0]); cy, cx = centre if centre else (ny // 2, nx // 2); oy, ox = cy - eh // 2, cx - ew // 2
        for r, row in enumerate(em):
            for c, ch in enumerate(row):
                if ch in EMBLEM_PAL and 0 <= oy + r < ny and 0 <= ox + c < nx: g[oy + r, ox + c] = EMBLEM_PAL[ch]
    out = mute(g, k, dark)
    return out
