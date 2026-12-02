"""Pixel Paddock long-form (16:9, 1920x1080) building blocks.
Pixel graphics are drawn on a 240x135 logical canvas and upscaled x8; text is drawn at full resolution in the
brand fonts (Press Start 2P / Silkscreen); cars come from the shared car library (toolkit/cars)."""
import os, sys, math, json, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "toolkit"))
import replay as RP, music, map_recap as M
from cars import sprite as car_sprite

W, H, S = 1920, 1080, 8
LW, LH = W // S, H // S
FPS = 30
PAPER, SPECK, BOX, INK, MUTE, RULE, ACC, RED, YEL = (RP.BRAND[k] for k in ("paper", "speck", "box", "ink", "mute", "rule", "acc", "red", "yellow"))
DIM = (110, 102, 88)
_FLAGS = {}


def set_canvas(w, h):
    """switch to another canvas size (e.g. 1080x1920 for Shorts) before building scenes"""
    global W, H, LW, LH, _SPK
    W, H = w, h; LW, LH = W // S, H // S; _SPK = None


def flag(cc, w=16, h=12):
    k = (cc, w, h)
    if k not in _FLAGS:
        _FLAGS[k] = Image.open(f"{HERE}/flags/{cc}.png").convert("RGB").resize((w, h), Image.BOX)
    return _FLAGS[k]


def ease(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def lerp(a, b, u): return a + (b - a) * u
def mix(c1, c2, u): return tuple(int(lerp(a, b, u)) for a, b in zip(c1, c2))


class Frame:
    def __init__(self):
        self.g = Image.new("RGB", (LW, LH), PAPER); self.d = ImageDraw.Draw(self.g)
        self.texts = []; self.sprites = []
    # ---- text (full resolution); x, y in full-res pixels
    def text(self, x, y, t, p=4, col=INK, font="ps2p", anchor="l", chars=None):
        if chars is not None: t = t[:max(0, int(chars))]
        if t: self.texts.append((x, y, t, p, col, font, anchor))
    def text_w(self, t, p=4, font="ps2p"):
        return RP.text_mask(t, font, p).size[0] if t else 0
    def sprite(self, im, x, y):                               # RGBA at full resolution, top-left x, y
        self.sprites.append((im, int(x), int(y)))
    def render(self):
        a = np.asarray(self.g.resize((W, H), Image.NEAREST)).copy()
        global _SPK
        if _SPK is None:
            rr = np.random.default_rng(3); _SPK = np.zeros((H, W), bool)
            for _ in range(2600):
                x, y = int(rr.integers(0, W // 5)) * 5, int(rr.integers(0, H // 5)) * 5; _SPK[y:y + 5, x:x + 5] = True
        a[(a == np.array(PAPER, np.uint8)).all(-1) & _SPK] = SPECK
        big = Image.fromarray(a)
        for im, x, y in self.sprites: big.paste(im, (x, y), im)
        for x, y, t, p, col, font, anchor in self.texts:
            m = RP.text_mask(t, font, p)
            xx = x if anchor == "l" else x - m.size[0] // 2 if anchor == "c" else x - m.size[0]
            big.paste(Image.new("RGB", m.size, col), (int(xx), int(y)), m)
        return big
_SPK = None


def panel(fr, x0, y0, x1, y1, outline=RULE, fill=BOX):
    fr.d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline)


def chapter_tag(fr, n, title, k=1.0):
    """small chapter label top-left: neon block + CHAPTER N + title"""
    if k <= 0: return
    w = int(4 + 60 * ease(k))
    fr.d.rectangle([6, 4, 6 + 1, 12], fill=ACC)
    fr.text(72, 36, f"CHAPTER {n}", 5, MUTE, "silk")
    fr.text(72, 72, title, 4, INK, chars=len(title) * ease(k * 1.4))


def tile(fr, x, y, w, h, big, label, k=1.0, col=ACC):
    """stat tile: x,y,w,h in logical px; big number + label in full-res text"""
    if k <= 0: return
    hh = int(h * ease(k))
    panel(fr, x, y + (h - hh) // 2, x + w, y + (h + hh) // 2)
    if k > .6:
        fr.text((x + w / 2) * S, (y + 5) * S, big, 7, col, anchor="c")
        fr.text((x + w / 2) * S, (y + h - 9) * S, label, 5, MUTE, "silk", anchor="c")


def type_lines(fr, lines, t, x, y, step=0.55, cps=28, anchor="l", gap=None):
    """lines = [(text, p, col, font)] typed one after another; t seconds since start"""
    yy = y
    for i, (s, p, col, font) in enumerate(lines):
        t0 = i * step
        if t >= t0: fr.text(x, yy, s, p, col, font, anchor, chars=(t - t0) * cps)
        yy += (gap or (p * 8 + 24 if font == "ps2p" else p * 5 + 24))
    return yy


def car(team, scale=8, rot=0):
    im = car_sprite(team, 2026, "top", scale=scale)
    return im.rotate(rot, expand=True, resample=Image.NEAREST) if rot else im


def render(scenes, name, out_dir, sfx_beats=()):
    """scenes: list of dict(frames, fn(fr_obj, f, F), mood, chapter=(title) optional)"""
    os.makedirs(out_dir, exist_ok=True)
    total = sum(s["frames"] for s in scenes)
    # music sections + chapter list
    secs, acc, chapters = [], 0, []
    for s in scenes:
        secs.append((acc / FPS, s.get("mood", "race")))
        if s.get("chapter"): chapters.append((acc / FPS, s["chapter"]))
        acc += s["frames"]
    song = music.song(total / FPS + 1, secs)
    fx = np.zeros(len(song))
    def blip(t, m=81, du=.06, v=.07):
        n = int(du * music.SR); i0 = int(t * music.SR)
        if i0 + n >= len(fx): return
        tt = np.arange(n) / music.SR; f = 440 * 2 ** ((m - 69) / 12)
        fx[i0:i0 + n] += np.sign(np.sin(2 * np.pi * f * tt)) * v * np.exp(-tt * 12)
    for b in sfx_beats:
        t, kind = b if isinstance(b, tuple) else (b, "tick")
        if kind == "tick": blip(t, 84, .04, .05)
        elif kind == "pop": blip(t, 81); blip(t + .06, 88, .05, .05)
        elif kind == "big":
            for k, m in enumerate((72, 76, 79, 84)): blip(t + k * .12, m, .25 if k < 3 else .8, .08)
    mixd = np.tanh(fx * 1.0 + song * .55)
    wav = f"{out_dir}/{name}.wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((mixd * 32767 * .9).astype(np.int16).tobytes())
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "19",
                          "-af", "volume=6dB,alimiter=limit=0.95", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{out_dir}/{name}.mp4"],
                         stdin=subprocess.PIPE)
    snaps = []
    for s in scenes:
        F = s["frames"]
        for f in range(F):
            fr = Frame(); s["fn"](fr, f, F)
            big = fr.render(); p.stdin.write(big.tobytes())
            if f in (F // 2, F - 5): snaps.append(big.resize((384, 216), Image.LANCZOS))
    p.stdin.close(); p.wait()
    cols = 6; rows = (len(snaps) + cols - 1) // cols
    sh = Image.new("RGB", (384 * cols, 216 * rows))
    for i, s_ in enumerate(snaps): sh.paste(s_, ((i % cols) * 384, (i // cols) * 216))
    sh.save(f"{out_dir}/{name}_sheet.png")
    with open(f"{out_dir}/chapters.txt", "w") as fh:
        for t, c in chapters: fh.write(f"{int(t // 60)}:{int(t % 60):02d} {c}\n")
    print(name, "sec", round(total / FPS, 1))
    return chapters
