"""Pixel Paddock illustrated scenes for long-form videos (16:9).
Art is drawn on a 320x180 canvas (x6 -> 1920x1080) with a limited palette, ordered dithering and hand-made
sprites; text is added afterwards at full resolution in the brand fonts (Press Start 2P / Silkscreen).
Usage: from scenes import Canvas; c = Canvas(); ...; c.save("x.png")"""
import os, sys, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay as RP

LW, LH, S = 320, 180, 6
B = RP.BRAND
PAL = dict(
    paper=B["paper"], speck=B["speck"], box=B["box"], ink=B["ink"], mute=B["mute"], rule=B["rule"], acc=B["acc"],
    sig=B["red"], yel=B["yellow"],
    # Ferrari reds (plain colour, no logos) + shading
    r0=(70, 10, 14), r1=(128, 14, 20), r2=(196, 18, 24), r3=(232, 46, 40), r4=(255, 120, 92),
    k0=(10, 9, 8), k1=(24, 22, 20), k2=(40, 37, 33), k3=(62, 58, 52), k4=(92, 86, 78),
    # dusk sky / night
    n0=(12, 12, 22), n1=(20, 20, 38), n2=(38, 30, 58), n3=(78, 44, 70), n4=(150, 70, 70), n5=(222, 128, 72), n6=(250, 190, 110),
    # light
    w0=(255, 236, 190), w1=(255, 206, 120), w2=(220, 150, 70),
    snow=(214, 220, 232), snow2=(150, 160, 182), ice=(92, 104, 132),
    green=(57, 255, 20), dgreen=(20, 90, 10), teal=(39, 244, 210), cyan=(56, 189, 248), purp=(168, 85, 247),
)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def C(c): return PAL[c] if isinstance(c, str) else tuple(c)


class Canvas:
    def __init__(self, bg="paper"):
        self.a = np.zeros((LH, LW, 3), np.uint8); self.a[:] = C(bg)
        self.texts = []
        self.rng = np.random.default_rng(7)

    # ---------- primitives (logical pixels)
    def px(self, x, y, c):
        if 0 <= x < LW and 0 <= y < LH: self.a[int(y), int(x)] = C(c)

    def rect(self, x, y, w, h, c):
        x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(LW, int(x + w)), min(LH, int(y + h))
        if x1 > x0 and y1 > y0: self.a[y0:y1, x0:x1] = C(c)

    def frame(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c); self.rect(x, y + h - 1, w, 1, c); self.rect(x, y, 1, h, c); self.rect(x + w - 1, y, 1, h, c)

    def vgrad(self, y0, y1, stops, x0=0, x1=LW):
        """vertical gradient through palette stops, ordered-dithered between neighbouring stops"""
        n = len(stops) - 1
        for y in range(max(0, y0), min(LH, y1)):
            u = (y - y0) / max(1, y1 - y0 - 1) * n; i = min(int(u), n - 1); f = u - i
            ca, cb = np.array(C(stops[i])), np.array(C(stops[i + 1]))
            for x in range(x0, x1):
                self.a[y, x] = cb if f > BAYER[y % 4, x % 4] else ca

    def dither_rect(self, x, y, w, h, ca, cb, f):
        """fill with ca/cb mixed at ratio f (0..1) using the Bayer pattern"""
        for yy in range(max(0, y), min(LH, y + h)):
            for xx in range(max(0, x), min(LW, x + w)):
                self.a[yy, xx] = C(cb) if f > BAYER[yy % 4, xx % 4] else C(ca)

    def glow(self, cx, cy, r, c, strength=0.6):
        """soft additive light, quantised with dithering so it stays pixel-art"""
        col = np.array(C(c), float)
        for y in range(max(0, int(cy - r)), min(LH, int(cy + r + 1))):
            for x in range(max(0, int(cx - r)), min(LW, int(cx + r + 1))):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    f = (1 - d) ** 2 * strength
                    if f > BAYER[y % 4, x % 4] * 0.9:
                        self.a[y, x] = np.clip(self.a[y, x] * (1 - f * 0.5) + col * f * 0.9, 0, 255).astype(np.uint8)

    def sprite(self, rows, x, y, pal, flip=False, k=1):
        for j, row in enumerate(rows):
            if flip: row = row[::-1]
            for i, ch in enumerate(row):
                if ch in pal and pal[ch] is not None: self.rect(x + i * k, y + j * k, k, k, pal[ch])

    def line(self, x0, y0, x1, y1, c):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            u = i / max(1, n); self.px(round(x0 + (x1 - x0) * u), round(y0 + (y1 - y0) * u), c)

    # ---------- full-resolution text (x, y in 1920x1080 px)
    def text(self, x, y, t, p=4, col="ink", font="ps2p", anchor="l", shadow="k0"):
        self.texts.append((x, y, t, p, C(col), font, anchor, C(shadow) if shadow else None))

    def text_w(self, t, p=4, font="ps2p"): return RP.text_mask(t, font, p).size[0]

    def panel(self, x, y, w, h, edge="rule", fill="box"):
        """dark text panel in logical px (brand rule: text sits on dark panels)"""
        self.rect(x, y, w, h, fill); self.frame(x, y, w, h, edge)

    def render(self):
        big = Image.fromarray(self.a).resize((LW * S, LH * S), Image.NEAREST)
        for x, y, t, p, col, font, anchor, sh in self.texts:
            m = RP.text_mask(t, font, p)
            xx = x - (m.size[0] if anchor == "r" else m.size[0] // 2 if anchor == "c" else 0)
            if sh: big.paste(Image.new("RGB", m.size, sh), (int(xx + p), int(y + p)), m)
            big.paste(Image.new("RGB", m.size, col), (int(xx), int(y)), m)
        return big

    def save(self, path): self.render().save(path)


# ---------------------------------------------------------------- sprites
# Ferrari-style 2026 car seen from behind (plain colours, no logos). Keys: k carbon, h/r/R reds, T/t tyres, L rain light, y detail
def mirror(half): return [r + r[::-1] for r in half]


CAR_REAR = mirror([
    "......kkkkkkkkkkkkkk", "......khhhhhhhhhhhhh", "......krrrrrrrrrrrrr", "......kRRRRRRRRRRRRR", "......kk..........kk",
    "......kk..........kH", "TTTTTT.k........kkrr", "TttTTT..........krrr", "TttTTT.........krhrr", "TttTTT........krhrrr",
    "TttTTTkkkkkkkkrhrrrr", "TttTTTkyyyyhhrrrrrrr", "TttTTTkrrrrrrrrrrrrL", "TttTTTkRRRRRRRRRRRRL", "TttTTT.kkkkkkkkkkkkk",
    "TTTTTT.....kkkkkkkkk", "TTTTTT.............."])
CAR_REAR_MED = mirror([
    "....kkkkkkkkk", "....khhhhhhhh", "....kRRRRRRRR", "....k......kH", "TTTT......krr", "TttT.....krhr",
    "TttTkkkkkrhrr", "TttTkyyhrrrrL", "TttTkRRRRRRRL", "TTTT..kkkkkkk", "TTTT........."])
CAR_REAR_PAL = dict(k="k1", h="r3", r="r2", R="r1", T="k0", t="k3", L="sig", y="yel", H="ink")

# small top-down car (for data scenes), 7x13
CAR_TOP = [
    ".wwwww.",
    "...a...",
    "TT.b.TT",
    "TTbbbTT",
    "..bab..",
    "..bcb..",
    ".bbbbb.",
    ".baaab.",
    ".bbbbb.",
    "TTbbbTT",
    "TTbbbTT",
    "..bbb..",
    ".wwwww."]


def car_top_pal(body, accent="ink", wings="k1"):
    return dict(w=wings, a=accent, b=body, T="k0", c="k0")


# mechanic / person silhouette 5x11 (no faces, no real kit designs)
PERSON = [
    ".hhh.",
    ".hhh.",
    "..s..",
    "bbbbb",
    "bbbbb",
    "bbbbb",
    "b.b.b",
    ".bbb.",
    ".b.b.",
    ".b.b.",
    ".k.k."]


def person_pal(body, head="k3", skin="k3"):
    return dict(h=head, s=skin, b=body, k="k0")
