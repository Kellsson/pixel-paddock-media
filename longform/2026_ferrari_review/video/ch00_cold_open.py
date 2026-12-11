"""Ferrari 2026 long-form - chapter 0: cold open + title (0:00-0:30), 1920x1080, 30 fps.
Scene A: Silverstone 2026 start in top view (OpenF1 location, local only; order = official timing), lights out, both Ferraris
past the pole-sitter; freeze at 11.4 s (OpenF1 /position: LEC P1 at 11.0 s, HAM P2 at 11.3 s), callout.
Scene B: a Ferrari drives across and pulls in the title card, which builds up step by step.
Usage: python3 ch00_cold_open.py [still|video] [out_dir]"""
import os, sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ENG = os.path.join(HERE, "..", "..", "..", "shorts", "engine")
sys.path.insert(0, ENG); sys.path.insert(0, os.path.join(HERE, ".."))
MODE = sys.argv[1] if len(sys.argv) > 1 else "still"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
_argv = sys.argv; sys.argv = ["start_replay", "gbr26", "still", OUT]
import start_replay as SR
sys.argv = _argv
import topview as TV, music
from topview import text, text_w, panel, B
import sb_v3 as SB
W, H, FPS = 1920, 1080, 30
assert SR.check(), "replay order does not match the official timing"

RED, YEL, TEAL = SB.TEAM["Ferrari"], SB.HAMC, SB.TEAM["Mercedes"]
TAGS = {"LEC": RED, "HAM": YEL, "ANT": TEAL}
LABEL = {"ANT": "ANT  POLE"}
TA, TF = -6.0, 11.4                    # scene A: race time from TA to the freeze TF
FREEZE = 3.6                           # seconds held on the freeze
TITLE = 8.6                            # scene B length (wipe 1.0 s + title build + hold)
ease = lambda u: 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, u)))
SFX = []                               # (time, kind)

def ctext(im, cx, y, s, p, col, font="ps2p"):
    text(im, cx, y, s, p, col, font, anchor="c", shadow=None)

def head(im):
    """top right: venue box, text centred"""
    x, w = 1480, 400; panel(im, x, 30, w, 96)
    ctext(im, x + w // 2, 48, "SILVERSTONE", 4, B["acc"]); ctext(im, x + w // 2, 90, "BRITISH GP 2026  -  LAP 1", 2, B["ink"], "silk")

def foot(im):
    s_ = "DATA: OPENF1 (CC BY-NC-SA), FIA TIMING   MAP: (C) OPENSTREETMAP"; panel(im, W - 60 - text_w(s_, 2, "silk"), H - 58, text_w(s_, 2, "silk") + 40, 40, alpha=200)
    text(im, W - 40, H - 44, "DATA: OPENF1 (CC BY-NC-SA), FIA TIMING   MAP: (C) OPENSTREETMAP", 2, B["mute"], "silk", anchor="r", shadow=(10, 9, 8))

PLACED = []
def tag(im, x, y, hd, code, col):
    """name tag beside the car (left of its heading), joined by a line; moved further out if it would hit another tag; text centred"""
    a = math.radians(hd + 90); lab = LABEL.get(code, code); w = text_w(lab, 3, "silk") + 24; h = 40
    for r in range(78, 300, 24):
        ox, oy = math.cos(a) * r, -math.sin(a) * r; bx, by = int(x + ox - w / 2), int(y + oy - h / 2)
        if not any(bx < X + Wd + 8 and X < bx + w + 8 and by < Y + Hd + 8 and Y < by + h + 8 for X, Y, Wd, Hd in PLACED): break
    PLACED.append((bx, by, w, h)); ox, oy = ox * (1 - 30 / r), oy * (1 - 30 / r)
    ImageDraw.Draw(im).line([(x + ox * 0.35, y + oy * 0.35), (x + ox, y + oy)], fill=col, width=4)
    panel(im, bx, by, w, h, edge=col, alpha=245); ctext(im, bx + w // 2, by + 9, lab, 3, B["ink"], "silk")

def scene_a_frame(t, cam, zoom):
    im, org = SR.world.frame(cam[0], cam[1], zoom); xy = {}
    for c in sorted(SR.cars, key=lambda c: c["code"] in TAGS):
        if t < c["t"][0] or t > c["t"][-1]: continue
        if c["code"] in SR.HIDE and np.interp(t, *SR.HIDE[c["code"]]) > 0.5: continue
        p, hd, kmh, s = SR.state(c, t); x, y = SR.world.screen(p, org)
        if -80 < x < W + 80 and -80 < y < H + 80:
            TV.draw_car(im, c["team"], x, y, hd, k=3); xy[c["code"]] = (x, y, hd)
    PLACED.clear()
    for code, col in TAGS.items():
        if code in xy and 40 < xy[code][0] < W - 40 and 40 < xy[code][1] < H - 40: tag(im, *xy[code], code, col)
    SR.tower(im, t); head(im); foot(im)
    if t < 3: SR.lights(im, t)
    return im, xy

def callout(im, u, lec_xy):
    """freeze callout, bottom centre, pops in (u 0..1), lines centred, pixel arrow to Leclerc"""
    lines = [("LEC  P2 > P1", 5, RED, "ps2p"), ("HAM  P3 > P2", 5, YEL, "ps2p"), ("BOTH FERRARIS PAST THE POLE-SITTER", 3, B["ink"], "silk"),
             ("11 SECONDS IN  -  OFFICIAL TIMING", 2, B["mute"], "silk")]
    w = max(text_w(s, p, f) for s, p, c, f in lines) + 80; h = 300
    k = 0.6 + 0.4 * ease(u); bw, bh = int(w * k), int(h * k); cx = W // 2 + 120; y0 = H - 70 - h
    d = ImageDraw.Draw(im)
    d.rectangle([cx - bw // 2, y0 + (h - bh) // 2, cx + bw // 2, y0 + (h + bh) // 2], fill=B["paper"], outline=RED, width=6)
    if u < 1: return
    yy = y0 + 30
    for s, p, c, f in lines:
        ctext(im, cx, yy, s, p, c, f); yy += {5: 74, 3: 50, 2: 40}[p]
    if lec_xy:
        x, y = lec_xy[:2]; sx = min(max(x, cx - w // 2 + 60), cx + w // 2 - 60); SB.arrow(d, sx, y0, x, y + 34, col=RED, w=6, head=24)

def scene_b_frame(t, last):
    """t = seconds into scene B; 0-1 s a Ferrari drives across and pulls the title page in behind it"""
    page = SB.bg(); d = ImageDraw.Draw(page)
    # title build
    tt = t - 0.9
    if tt > 0:
        s = "FERRARI 2026"; n = min(len(s), int(tt / 0.06) + 1); ctext(page, W // 2, 170, s[:n], 12, B["ink"])
    if tt > 1.0:
        u = ease((tt - 1.0) / 0.4); w = text_w("THE TURBO GAMBLE", 7) + 80; ww = int(w * u)
        d.rectangle([W // 2 - ww // 2, 330, W // 2 + ww // 2, 450], fill=B["acc"])
        if u >= 1: ctext(page, W // 2, 356, "THE TURBO GAMBLE", 7, B["paper"])
    for k, (code, x, col) in enumerate((("LEC", 760, RED), ("HAM", 1160, YEL))):
        u = ease((tt - 1.8 - 0.25 * k) / 0.6)
        if u > 0:
            spr = TV.car_image("Ferrari", 12); y = int(520 + (1 - u) * 600)
            page.paste(spr, (x - spr.width // 2, y), spr)
            if u >= 1:
                ctext(page, x, 760, code, 5, B["ink"]); d.rectangle([x - 50, 820, x + 50, 828], fill=col)
    if tt > 3.1:      # (Marius, 11 Dec: no tagline, "season review in data" big)
        s = "A SEASON REVIEW IN DATA"; n = min(len(s), int((tt - 3.1) / 0.04) + 1); ctext(page, W // 2, 872, s[:n], 6, B["acc"])
    if tt > 4.3: ctext(page, W // 2, 960, "23 GRANDS PRIX", 3, B["ink"])
    text(page, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    if last is None or t >= 1.0: return page
    # wipe: the car's tail is the edge between the frozen track (right) and the title page (left)
    u = ease(t / 1.0); spr = TV.car_image("Ferrari", 10).rotate(-90, resample=Image.NEAREST, expand=True)
    x = int(-spr.width + u * (W + 2 * spr.width)); edge = max(0, min(W, x - spr.width // 2))
    im = last.copy(); im.paste(page.crop((0, 0, edge, H)), (0, 0))
    ImageDraw.Draw(im).rectangle([edge - 6, 0, edge, H], fill=RED)
    im.paste(spr, (x - spr.width, H // 2 - spr.height // 2), spr)
    return im

def encoder(name):
    tmp = f"{OUT}/{name}.tmp.mp4"
    return tmp, subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
def close(name, tmp, ff):
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, f"{OUT}/{name}.mp4")

def run_a(write, times=None):
    """scene A; write(frame) for every frame, or only the frames at the given scene times"""
    cam = SR.cam_target(TA); zoom = 1.6; nA = int((TF - TA) * FPS); nF = int(FREEZE * FPS); last = None
    for i in range(nA + nF):
        st = i / FPS
        if i < nA:
            t = TA + st; cam = cam + (SR.cam_target(t) - cam) * (0.08 if t < 0 else 0.2)
        else:
            t = TF; f = (i - nA) / FPS; zoom = 1.6 + 0.4 * ease(f / 0.8)
        if times is not None and not any(abs(st - x) < 0.5 / FPS for x in times): continue
        im, xy = scene_a_frame(t, cam, zoom)
        if i >= nA:
            f = (i - nA) / FPS
            if f < 0.15: im = Image.blend(im, Image.new("RGB", (W, H), (236, 227, 207)), 0.5 * (1 - f / 0.15))
            if f > 0.6: callout(im, (f - 0.6) / 0.3, xy.get("LEC"))
        write(im, st); last = im
    return last

if __name__ == "__main__" and MODE in ("title", "title_still"):
    # Marius, 11 Dec: no cold open, the video starts on the title card (builds up from the empty page, then holds)
    T0, LT = 0.6, 7.0
    if MODE == "title_still":
        for t in (2.0, 4.0, 6.9): scene_b_frame(T0 + t, None).save(f"{OUT}/title_{t:03.1f}.png")
        sys.exit()
    tmp, ff = encoder("ch00_title")
    for i in range(int(LT * FPS)): ff.stdin.write(scene_b_frame(T0 + i / FPS, None).tobytes())
    close("ch00_title", tmp, ff)
    song = music.song(LT + 1, [(0, "title")]); fx = np.zeros(len(song))
    def blip(t, m, du, v):
        n = int(du * music.SR); i0 = int(t * music.SR); tt = np.arange(n) / music.SR
        if i0 + n < len(fx): fx[i0:i0 + n] += np.sign(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * tt)) * v * np.exp(-tt * 8)
    b0 = 0.3                                                                   # title page time 0 = video time 0.3
    for k in range(12): blip(b0 + k * 0.06, 84, .03, .04)                      # FERRARI 2026 typing
    for k, m in enumerate((72, 76, 79, 84)): blip(b0 + 1.0 + k * 0.12, m, .25 if k < 3 else .8, .07)   # title box
    for k in range(23): blip(b0 + 3.1 + k * 0.04, 88, .02, .03)                # subtitle typing
    mix = (song * 0.8 + fx)[:int(LT * music.SR)]; f = int(0.3 * music.SR); mix[:f] *= np.linspace(0, 1, f)
    with wave.open(f"{OUT}/ch00_title.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/ch00_title.mp4", "-i", f"{OUT}/ch00_title.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{OUT}/ch00_title_card.tmp.mp4"], check=True)
    os.replace(f"{OUT}/ch00_title_card.tmp.mp4", f"{OUT}/ch00_title_card.mp4"); print("done", LT)
elif __name__ == "__main__":
    LA, LB = (TF - TA) + FREEZE, TITLE
    if MODE == "still":
        run_a(lambda im, st: im.save(f"{OUT}/a_{st:05.2f}.png"), times=[0.0, 5.5, 9.0, 14.0, 17.0, 20.9])
        last = Image.open(sorted(f for f in [f"{OUT}/a_20.90.png"])[0]).convert("RGB")
        for t in (0.5, 2.0, 7.5): scene_b_frame(t, last).save(f"{OUT}/b_{t:04.1f}.png")
        sys.exit()
    tmp, ff = encoder("ch00_a"); last = run_a(lambda im, st: ff.stdin.write(im.tobytes())); close("ch00_a", tmp, ff)
    tmp, ff = encoder("ch00_b")
    for i in range(int(TITLE * FPS)): ff.stdin.write(scene_b_frame(i / FPS, last).tobytes())
    close("ch00_b", tmp, ff)
    # sound: chiptune (tension under the grid, race from lights out, title over the card) + blips
    total = LA + LB
    song = music.song(total + 1, [(0, "tension"), (-TA, "race"), (LA, "title")]); fx = np.zeros(len(song))
    def blip(t, m, du, v):
        n = int(du * music.SR); i0 = int(t * music.SR); tt = np.arange(n) / music.SR
        if i0 + n < len(fx): fx[i0:i0 + n] += np.sign(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * tt)) * v * np.exp(-tt * 8)
    for k in range(5): blip(1 + k, 69, .25, .09)                               # five lights
    blip(-TA, 81, .5, .11)                                                     # lights out
    blip(LA - FREEZE, 88, .08, .08); blip(LA - FREEZE + 0.9, 81, .06, .07); blip(LA - FREEZE + 0.96, 88, .05, .06)   # freeze + callout pop
    for k in range(12): blip(LA + 0.9 + k * 0.06, 84, .03, .04)                # title typing
    for k, m in enumerate((72, 76, 79, 84)): blip(LA + 1.9 + k * 0.12, m, .25 if k < 3 else .8, .07)
    mix = song * 0.8 + fx; mix = mix[:int(total * music.SR)]
    mix[:int(0.3 * music.SR)] *= np.linspace(0, 1, int(0.3 * music.SR))
    with wave.open(f"{OUT}/ch00.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype(np.int16).tobytes())
    open(f"{OUT}/ch00_list.txt", "w").write("file 'ch00_a.mp4'\nfile 'ch00_b.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/ch00_list.txt", "-i", f"{OUT}/ch00.wav",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{OUT}/ch00_cold_open.tmp.mp4"], check=True)
    os.replace(f"{OUT}/ch00_cold_open.tmp.mp4", f"{OUT}/ch00_cold_open.mp4"); print("done", total)
