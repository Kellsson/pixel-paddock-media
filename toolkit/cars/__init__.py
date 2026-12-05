"""Pixel car library: one source of truth for team colours and car sprites per season.
Usage:  from cars import sprite, teams
        im = sprite("McLaren", 2026, view="top", scale=8)   # RGBA PIL image
Colours live in cars/<season>.json, shapes in SHAPES below. Preview: python3 -m cars 2026"""
import json, os
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
def _hx(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
# b body, a accent band/nose, w wings, s detail dots, T tyres, c cockpit, h helmet
SHAPES = {"top": [
    ".wwwwwwwwwwwww.",
    ".......a.......",
    ".TT....b....TT.",
    ".TT...bbb...TT.",
    ".TTbbbbbbbbbTT.",
    ".TT...bbb...TT.",
    "......bab......",
    ".....bbbbb.....",
    ".....bchcb.....",
    ".....bcccb.....",
    "....bbbbbbb....",
    "...baaaaaaab...",
    "...bbsbbbsbb...",
    "...bbbbbbbbb...",
    "....bbbabbb....",
    "TTT..bbabb..TTT",
    "TTT..bbbbb..TTT",
    "TTT.bbbbbbb.TTT",
    "TTT...bbb...TTT",
    "...wwwwwwwww...",
    "...w.......w..."],
    # small top view (9x17) for the long-form top-view world (1 px = 1/3 m), same colour keys
    "top_s": [
    "..wwwww..",
    "....a....",
    "TT..b..TT",
    "TT.bbb.TT",
    "...bab...",
    "...bbb...",
    "..bbhbb..",
    "..bcccb..",
    ".bbbbbbb.",
    ".bsbbbsb.",
    ".bbaaabb.",
    "..bbbbb..",
    "TT.bbb.TT",
    "TT.bbb.TT",
    "TT.bab.TT",
    "...www...",
    ".wwwwwww."]}
TYRE, COCKPIT, HELMET = (92, 86, 76), (20, 18, 16), (236, 227, 207)
_cache = {}
def teams(season=2026):
    if season not in _cache: _cache[season] = json.load(open(os.path.join(HERE, f"{season}.json")))["teams"]
    return _cache[season]
def sprite(team, season=2026, view="top", scale=8, outline=None):
    t = teams(season)[team]
    pal = {"b": _hx(t["body"]), "a": _hx(t["accent"]), "w": _hx(t["wings"]), "s": _hx(t["detail"]), "T": TYRE, "c": COCKPIT, "h": HELMET}
    shape = SHAPES[view]; cw, ch = len(shape[0]), len(shape)
    im = Image.new("RGBA", (cw + 2, ch + 2), (0, 0, 0, 0))
    for y, row in enumerate(shape):
        for x, k in enumerate(row):
            if k in pal: im.putpixel((x + 1, y + 1), pal[k] + (255,))
    if outline:
        src = im.copy()
        for y in range(ch + 2):
            for x in range(cw + 2):
                if src.getpixel((x, y))[3] == 0 and any(0 <= x + dx < cw + 2 and 0 <= y + dy < ch + 2 and src.getpixel((x + dx, y + dy))[3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    im.putpixel((x, y), tuple(outline) + (255,))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)
