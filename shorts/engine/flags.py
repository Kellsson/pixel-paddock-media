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
