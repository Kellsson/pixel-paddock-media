"""Ferrari 2026 long-form - chapter 3 "Rocket starts" (1920x1080, 30 fps).
A) wipe from chapter 2, hook "+34" counts up, hero chart: lap-1 net places gained per team (23 GPs, Jolpica lap charts), bars grow
   one by one, Ferrari/Mercedes coloured, callouts Ferrari +34 / Mercedes -29
B) Mexico City GP start (R19) in top view, real time: Leclerc P3 -> P2 (13.2 s) -> P1 (33.2 s), official timing, top-3 tower
C) Brazilian GP start (R20), camera on Hamilton: P20 -> P9 in 43 s, live position + places-gained counter from official timing
Each part renders in its own process (one track world in memory at a time); the next part wipes in from the previous part's last frame.
Usage: python3 ch03_rocket.py [still|a|b|c|mix|video] [out_dir]"""
import os, sys, math, json, subprocess, wave, importlib.util
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ENG = os.path.join(HERE, "..", "..", "..", "shorts", "engine")
sys.path.insert(0, ENG); sys.path.insert(0, os.path.join(HERE, ".."))
MODE = sys.argv[1] if len(sys.argv) > 1 else "still"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
import sb_v3 as SB, topview as TV, music
from topview import text, text_w, panel, B
from ch00_title import ease, race_card
W, H, FPS = 1920, 1080, 30
RED, YEL, TEAL = SB.TEAM["Ferrari"], SB.HAMC, SB.TEAM["Mercedes"]
def ctext(im, cx, y, s, p, col, font="ps2p"): text(im, cx, y, s, p, col, font, anchor="c", shadow=None)

# ---- timeline
A_WIPE, A_HOOK, A_CHART = 1.0, 4.0, 9.5          # chart shorter (Marius 14 Dec)
B_RT = (-3.0, 22.5); C_RT = (-3.0, 47.0)          # Mexico ends after turn 2: Ferrari 1-2, point made
CARD = 3.5                                        # wipe 1 s + race title card 2.5 s, then a wipe into the top view
LA = A_WIPE + A_HOOK + A_CHART
LB = CARD + 1.0 + (B_RT[1] - B_RT[0]); LC = CARD + 1.0 + (C_RT[1] - C_RT[0])
t_b = LA; t_c = LA + LB; TOTAL = LA + LB + LC

def wipe(prev, nxt, u, team="Ferrari"):
    spr = TV.car_image(team, 10).rotate(-90, resample=Image.NEAREST, expand=True)
    x = int(-spr.width + ease(u) * (W + 2 * spr.width)); edge = max(0, min(W, x - spr.width // 2))
    im = prev.copy(); im.paste(nxt.crop((0, 0, edge, H)), (0, 0))
    ImageDraw.Draw(im).rectangle([edge - 6, 0, edge, H], fill=SB.TEAM[team]); im.paste(spr, (x - spr.width, H // 2 - spr.height // 2), spr)
    return im

def page():
    im = SB.bg(); d = ImageDraw.Draw(im); tab = "03  ROCKET STARTS"; tw = text_w(tab, 3, "silk") + 40
    d.rectangle([60, 50, 60 + tw, 100], fill=SB.SEC[2]); text(im, 80, 60, tab, 3, B["paper"], "silk", shadow=None)
    text(im, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    return im, d

def callout_c(im, cx, y, lines, col, u=1.0):
    ws = [text_w(l, 5 if i == 0 else 3, "ps2p" if i == 0 else "silk") for i, l in enumerate(lines)]
    w = max(ws) + 60; h = 40 + 56 + 42 * (len(lines) - 1); k = 0.6 + 0.4 * ease(u); d = ImageDraw.Draw(im)
    d.rectangle([cx - w * k / 2, y + h * (1 - k) / 2, cx + w * k / 2, y + h * (1 + k) / 2], fill=B["paper"], outline=col, width=5)
    if u >= 1:
        ctext(im, cx, y + 22, lines[0], 5, col)
        for i, l in enumerate(lines[1:]): ctext(im, cx, y + 84 + 42 * i, l, 3, B["ink"], "silk")
    return cx - w / 2, y, w, h

# ================================================================ part A: hook + chart
ROWS = SB.DATA["lap1_team"]
FER = dict(ROWS)["Ferrari"]; MER = dict(ROWS)["Mercedes"]
def hook(t):
    im, d = page(); v = int(round(FER * ease(t / 1.6)))
    ctext(im, W // 2, 300, f"+{v}", 28, RED)
    if t > 1.8: ctext(im, W // 2, 600, "PLACES GAINED ON LAP 1", 6, B["ink"])
    if t > 2.4: ctext(im, W // 2, 700, "FERRARI, BOTH CARS, 23 GRANDS PRIX 2026", 3, B["mute"], "silk")
    return im
def chart(tc):
    im, d = page()
    s = "LAP 1: NET PLACES GAINED"; n = min(len(s), int(tc / 0.03) + 1); text(im, 60, 130, s[:n], 5, B["ink"], shadow=None)
    if tc > 0.6: text(im, 62, 200, "GRID POSITION VS POSITION AFTER LAP 1, BOTH CARS, ALL 23 GRANDS PRIX 2026", 3, B["mute"], "silk", shadow=None)
    text(im, 60, H - 56, "DATA: JOLPICA (FIA LAP CHARTS). PIT-LANE STARTS COUNT AS LAST ON THE GRID.", 2, B["mute"], "silk", shadow=None)
    zx, sc, y0, rh = 820, 5.4, 290, 62
    u0 = ease((tc - 0.6) / 0.5); d.line([(zx, y0 - 20), (zx, y0 - 20 + (rh * len(ROWS) + 10) * u0)], fill=B["mute"], width=3)
    if u0 >= 1: ctext(im, zx, y0 - 50, "0", 2, B["mute"], "silk")
    pts = {}
    for i, (name, v) in enumerate(ROWS):
        ts = 1.0 + 0.3 * i; u = ease((tc - ts) / 0.4)
        if u <= 0: continue
        y = y0 + i * rh; hl = name in ("Ferrari", "Mercedes"); col = SB.TEAM[name] if hl else B["rule"]
        vv = v * u; xa, xb = (zx, zx + vv * sc) if vv >= 0 else (zx + vv * sc, zx)
        d.rectangle([xa, y, xb, y + 40], fill=col)
        text(im, 380, y + 6, SB.SHORT.get(name, name.upper()), 3, B["ink"] if hl else B["mute"], "silk", anchor="r", shadow=None)
        lab = f"{int(round(vv)):+d}"; lx = xb + 16 if v >= 0 else xa - 16
        text(im, lx, y + 4, lab, 3, B["ink"] if hl else B["mute"], anchor="l" if v >= 0 else "r", shadow=None)
        pts[name] = (xb if v >= 0 else xa, y + 20)
    t1 = 1.0 + 0.3 * len(ROWS) + 0.6
    if tc > t1 and "Ferrari" in pts:
        u = (tc - t1) / 0.3; bx, by, bw, bh = callout_c(im, 1500, 480, [f"FERRARI +{FER}", "BEST OF THE TOP 4 TEAMS", "GAINED IN EACH OF THE FIRST 7 RACES"], RED, u)
        if u >= 1:
            a = ease((tc - t1 - 0.3) / 0.3); x1, y1 = pts["Ferrari"][0] + 90, pts["Ferrari"][1]; SB.arrow(d, bx, by + bh / 2, bx + (x1 - bx) * a, by + bh / 2 + (y1 - by - bh / 2) * a, col=RED)
    t2 = t1 + 1.7
    if tc > t2 and "Mercedes" in pts:
        u = (tc - t2) / 0.3; bx, by, bw, bh = callout_c(im, 1500, 760, [f"MERCEDES {MER}", "THE CHAMPIONS LOST PLACES", "ON THE OPENING LAP"], TEAL, u)
        if u >= 1:
            a = ease((tc - t2 - 0.3) / 0.3); x1, y1 = pts["Mercedes"][0] + 20, pts["Mercedes"][1] + 24; SB.arrow(d, bx, by + bh / 2, bx + (x1 - bx) * a, by + bh / 2 + (y1 - by - bh / 2) * a, col=TEAL)
    return im
def frame_a(t, prev):
    if t < A_WIPE: return wipe(prev, hook(0), t / A_WIPE)
    if t < A_WIPE + A_HOOK - 0.4: return hook(t - A_WIPE)
    if t < A_WIPE + A_HOOK: return Image.blend(hook(A_HOOK - 0.4), chart(0), (t - (A_WIPE + A_HOOK - 0.4)) / 0.4)
    return chart(t - A_WIPE - A_HOOK)

# ================================================================ parts B + C: top-view starts
def load_sr(key):
    a_ = sys.argv; sys.argv = ["start_replay", key, "still", OUT]
    spec = importlib.util.spec_from_file_location(f"sr_{key}", os.path.join(ENG, "start_replay.py")); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); sys.argv = a_
    assert m.check(), f"{key}: replay order does not match the official timing"
    return m

PLACED = []; TAG_R = {}
def tag(im, x, y, hd, lab, col):
    a = math.radians(hd + 90); w = text_w(lab, 3, "silk") + 24; h = 40
    for r in range(78, 300, 24):
        ox, oy = math.cos(a) * r, -math.sin(a) * r; bx, by = int(x + ox - w / 2), int(y + oy - h / 2)
        if not any(bx < X + Wd + 8 and X < bx + w + 8 and by < Y + Hd + 8 and Y < by + h + 8 for X, Y, Wd, Hd in PLACED): break
    r = TAG_R[lab] = TAG_R.get(lab, r) + (r - TAG_R.get(lab, r)) * 0.15
    ox, oy = math.cos(a) * r, -math.sin(a) * r; bx, by = int(x + ox - w / 2), int(y + oy - h / 2)
    PLACED.append((bx, by, w, h)); ox2, oy2 = ox * (1 - 30 / r), oy * (1 - 30 / r)
    ImageDraw.Draw(im).line([(x + ox2 * 0.35, y + oy2 * 0.35), (x + ox2, y + oy2)], fill=col, width=4)
    panel(im, bx, by, w, h, edge=col, alpha=245); ctext(im, bx + w // 2, by + 9, lab, 3, B["ink"], "silk")

def head(im, venue, race):
    x, w = 1480, 400; panel(im, x, 30, w, 96)
    ctext(im, x + w // 2, 48, venue, 4 if len(venue) <= 11 else 3, B["acc"]); ctext(im, x + w // 2, 90, race, 2, B["ink"], "silk")
def foot(im):
    s_ = "DATA: OPENF1 LOCATION + CAR DATA (CC BY-NC-SA), FIA TIMING   MAP: (C) OPENSTREETMAP"; tw_ = text_w(s_, 2, "silk")
    panel(im, W - 60 - tw_, H - 58, tw_ + 40, 40, alpha=200); text(im, W - 40, H - 44, s_, 2, B["mute"], "silk", anchor="r", shadow=(10, 9, 8))
def bottom_box(im, u, big, small, col):
    """result box, top centre (cars run towards the bottom of the frame in Mexico)"""
    w_ = max(text_w(big, 6), text_w(small, 2, "silk")) + 80; h_ = 120; cx = W // 2; y_ = 40; k = 0.6 + 0.4 * ease(u)
    ImageDraw.Draw(im).rectangle([cx - w_ * k / 2, y_ + h_ * (1 - k) / 2, cx + w_ * k / 2, y_ + h_ * (1 + k) / 2], fill=B["paper"], outline=col, width=5)
    if u >= 1: ctext(im, cx, y_ + 20, big, 6, col); ctext(im, cx, y_ + 82, small, 2, B["ink"], "silk")

def draw_cars(SR, im, org, rt, tags, zoom):
    xy = {}
    for c in sorted(SR.cars, key=lambda c: c["code"] in tags):
        if rt < c["t"][0] or rt > c["t"][-1]: continue
        if c["code"] in SR.HIDE and np.interp(rt, *SR.HIDE[c["code"]]) > 0.5: continue
        p, hd, kmh, s = SR.state(c, rt); x, y = SR.world.screen(p, org)
        if -80 < x < W + 80 and -80 < y < H + 80: TV.draw_car(im, c["team"], x, y, hd, k=4 if zoom > 2.1 else 3); xy[c["code"]] = (x, y, hd)
    PLACED.clear()
    for code, (lab, col) in tags.items():
        if code in xy and 40 < xy[code][0] < W - 40 and 40 < xy[code][1] < H - 40: tag(im, *xy[code], lab, col)
    return xy

def cam_path(SR, rt0, rt1, target):
    cams, cam = [], np.array(target(rt0), float)
    for i in range(int((rt1 - rt0) * FPS) + 2):
        rt = rt0 + i / FPS; cam = cam + (np.array(target(rt)) - cam) * (0.12 if rt < 2 else 0.18); cams.append(cam.copy())
    return cams

# --- B: Mexico
def setup_b():
    SR = load_sr("mex26")
    def target(rt):
        if rt < 1.5: return SR.cam_target(-1)
        o = SR.track_order(rt)[:3]; return np.mean([SR.state(c, rt)[0] for c in o], 0)
    return SR, cam_path(SR, *B_RT, target)
B_TAGS = {"LEC": ("LEC", RED), "HAM": ("HAM  POLE", YEL), "RUS": ("RUS", TEAL)}   # both Ferraris + the car Leclerc passes
MEX_CARD = ("MEXICO", "ROUND 19  -  GRID: HAMILTON P1, LECLERC P3", "Mexico")
def frame_b(SR, cams, tb, prev):
    if tb < 1.0: return wipe(prev, race_card(0, *MEX_CARD), tb)
    if tb < CARD: return race_card(tb - 1.0, *MEX_CARD)
    if tb < CARD + 1.0: return wipe(race_card(CARD - 1.0, *MEX_CARD), frame_b(SR, cams, CARD + 1.0, None), tb - CARD)
    rt = B_RT[0] + (tb - CARD - 1.0); cam = cams[min(len(cams) - 1, int(round((rt - B_RT[0]) * FPS)))]; zoom = 2.4 - 0.6 * ease((rt - 2.0) / 3.0)
    im, org = SR.world.frame(cam[0], cam[1], zoom); draw_cars(SR, im, org, rt, B_TAGS, zoom)
    SR.tower(im, rt, n=3); head(im, "MEXICO CITY", "MEXICO CITY GP 2026  -  LAP 1"); foot(im)
    if rt < 3: SR.lights(im, rt)
    if rt >= 13.5: bottom_box(im, (rt - 13.5) / 0.3, "FERRARI 1-2", "LEC P3 > P2 PAST RUSSELL, HAM HOLDS P1  -  13 SECONDS IN  -  OFFICIAL TIMING", RED)
    return im

# --- C: Brazil, camera on Hamilton
def setup_c():
    SR = load_sr("bra26"); ham = next(c for c in SR.cars if c["code"] == "HAM")
    def target(rt):
        return SR.state(ham, max(rt, -1))[0]
    return SR, cam_path(SR, *C_RT, target)
C_TAGS = {"HAM": ("HAM", YEL), "LEC": ("LEC", RED)}
HAM_TICKS = []
def ham_ticks(SR):
    """every single place Hamilton gains (Marius 14 Dec: show 19, 18, 17 ... not 20 -> 16). The official timing only updates at
    timing lines (20->16 at 12.1 s, ->13 at 17.6 s, ...); inside each interval the k places it reports are placed at the moments
    Hamilton actually passes a car in the replay (track order), else at the official time."""
    if HAM_TICKS: return HAM_TICKS
    ups, last = [], 20
    for t in np.arange(0, C_RT[1], 0.05):
        p = SR.off_pos("HAM", t)
        if p and p != last: ups.append((round(t, 2), last, p)); last = p
    rank = lambda t: [c["code"] for c in SR.track_order(t)].index("HAM")
    t_prev = 0.0
    for t_u, p0, p1 in ups:
        k = p0 - p1; r0 = rank(t_prev); found = []
        for t in np.arange(t_prev, t_u + 0.01, 0.05):
            if len(found) < k and rank(t) <= r0 - 1 - len(found): found.append(round(t, 2))
        times = found if len(found) == k else [t_u - 0.3 * (k - 1 - j) for j in range(k)]
        HAM_TICKS.extend((tt, p0 - 1 - j) for j, tt in enumerate(times)); t_prev = t_u
    print("HAM ticks", HAM_TICKS); return HAM_TICKS
def ham_panel(SR, im, rt):
    p = 20
    for tt, pp in ham_ticks(SR):
        if rt >= tt: p = pp
    gain = 20 - p
    x0, y0, w = 40, 90, 400; panel(im, x0 - 16, y0 - 10, w, 200, edge=YEL)
    ctext(im, x0 - 16 + w // 2, y0 + 8, "HAMILTON", 3, B["mute"], "silk")
    ctext(im, x0 - 16 + w // 2, y0 + 48, f"P{p}", 9, YEL)
    ctext(im, x0 - 16 + w // 2, y0 + 140, f"GRID P20   +{gain} PLACES" if gain else "GRID P20", 3, B["ink"], "silk")
BRA_CARD = ("BRAZIL", "ROUND 20  -  GRID: HAMILTON P20, LECLERC P14", "Brazil")
def frame_c(SR, cams, tc, prev):
    if tc < 1.0: return wipe(prev, race_card(0, *BRA_CARD), tc)
    if tc < CARD: return race_card(tc - 1.0, *BRA_CARD)
    if tc < CARD + 1.0: return wipe(race_card(CARD - 1.0, *BRA_CARD), frame_c(SR, cams, CARD + 1.0, None), tc - CARD)
    rt = C_RT[0] + (tc - CARD - 1.0); cam = cams[min(len(cams) - 1, int(round((rt - C_RT[0]) * FPS)))]; zoom = 2.4 - 0.4 * ease((rt - 2.0) / 3.0)
    im, org = SR.world.frame(cam[0], cam[1], zoom); draw_cars(SR, im, org, rt, C_TAGS, zoom)
    ham_panel(SR, im, rt); head(im, "INTERLAGOS", "BRAZILIAN GP 2026  -  LAP 1"); foot(im)
    if rt < 3: SR.lights(im, rt)
    if rt >= 43.0: bottom_box(im, (rt - 43.0) / 0.3, "HAM  P20 > P9", "11 PLACES IN 43 SECONDS  -  OFFICIAL TIMING", YEL)
    return im

# ================================================================ render
def encode(name, n, fn):
    tmp = f"{OUT}/{name}.tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    last = None
    for i in range(n): last = fn(i / FPS); ff.stdin.write(last.tobytes())
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, f"{OUT}/{name}.mp4"); last.save(f"{OUT}/{name}_last.png")

def prev_ch02():
    p = f"{OUT}/ch02_last.png"
    if not os.path.exists(p):
        src = os.path.join(HERE, "out", "ch02_gamble.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.1", "-i", src, "-frames:v", "1", p], check=True)
    return Image.open(p).convert("RGB")

def events():
    """sound cues (time, midi, dur, vol)"""
    ev = [(A_WIPE + k * 0.05, 76 + k % 8, .03, .04) for k in range(30)] + [(A_WIPE + 1.8, 84, .4, .08)]
    for i in range(len(ROWS)): ev.append((A_WIPE + A_HOOK + 1.0 + 0.3 * i, 72 + i, .08, .05))
    t1 = A_WIPE + A_HOOK + 1.0 + 0.3 * len(ROWS) + 0.6; ev += [(t1, 88, .3, .08), (t1 + 1.7, 64, .3, .08)]
    ob, oc = t_b + CARD + 1.0 - B_RT[0], t_c + CARD + 1.0 - C_RT[0]           # video time of lights out
    ev += [(t_b + 1.0 + 0.8, 79, .3, .07), (t_c + 1.0 + 0.8, 79, .3, .07)]     # race cards
    ev += [(ob + rt, 69, .25, .09) for rt in (-3, -2, -1)] + [(ob, 81, .5, .11), (ob + 13.5, 88, .5, .1)]
    ev += [(oc + rt, 69, .25, .09) for rt in (-3, -2, -1)] + [(oc, 81, .5, .11)]
    for tt, pp in json.load(open(f"{OUT}/ham_ticks.json")): ev.append((t_c + CARD + 1.0 - C_RT[0] + tt, 72 + (20 - pp), .15, .08))   # every place gained
    ev.append((t_c + CARD + 1.0 - C_RT[0] + 43.0, 88, .5, .1))
    return ev

if __name__ == "__main__":
    if MODE == "still":
        prev = prev_ch02()
        for t in (0.5, 2.5, A_WIPE + A_HOOK + 7.0, LA - 0.1): frame_a(t, prev).save(f"{OUT}/c3a_{t:05.2f}.png")
        SR, cams = setup_b()
        frame_b(SR, cams, 2.5, None).save(f"{OUT}/c3b_card.png")
        for rt in (-2, 4, 14, 22.4): frame_b(SR, cams, CARD + 1.0 + rt - B_RT[0], None).save(f"{OUT}/c3b_{rt:+05.1f}.png")
        del SR
        SR, cams = setup_c()
        for rt in (1, 6, 9, 13, 18, 44): frame_c(SR, cams, CARD + 1.0 + rt - C_RT[0], None).save(f"{OUT}/c3c_{rt:+05.1f}.png")
        print("total", TOTAL); sys.exit()
    if MODE == "a":
        prev = prev_ch02(); encode("ch03_a", int(LA * FPS), lambda t: frame_a(t, prev))
    elif MODE == "b":
        prev = Image.open(f"{OUT}/ch03_a_last.png").convert("RGB"); SR, cams = setup_b(); encode("ch03_b", int(LB * FPS), lambda t: frame_b(SR, cams, t, prev))
    elif MODE == "c":
        prev = Image.open(f"{OUT}/ch03_b_last.png").convert("RGB"); SR, cams = setup_c(); json.dump(ham_ticks(SR), open(f"{OUT}/ham_ticks.json", "w")); encode("ch03_c", int(LC * FPS), lambda t: frame_c(SR, cams, t, prev))
    elif MODE == "video":
        for m in ("a", "b", "c", "mix"): subprocess.run([sys.executable, __file__, m, OUT], check=True)
    elif MODE == "mix":
        song = music.song(TOTAL + 1, [(0, "title"), (A_WIPE + A_HOOK, "tension"), (t_b + CARD + 1.0 - B_RT[0], "race"), (t_c, "tension"), (t_c + CARD + 1.0 - C_RT[0], "race")])
        fx = np.zeros(len(song))
        for t, m, du, v in events():
            n = int(du * music.SR); i0 = int(t * music.SR); tt = np.arange(n) / music.SR
            if i0 + n < len(fx): fx[i0:i0 + n] += np.sign(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * tt)) * v * np.exp(-tt * 8)
        mix = (song * 0.8 + fx)[:int(TOTAL * music.SR)]
        with wave.open(f"{OUT}/ch03.wav", "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype(np.int16).tobytes())
        open(f"{OUT}/ch03_list.txt", "w").write("file 'ch03_a.mp4'\nfile 'ch03_b.mp4'\nfile 'ch03_c.mp4'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/ch03_list.txt", "-i", f"{OUT}/ch03.wav",
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{OUT}/ch03_rocket.tmp.mp4"], check=True)
        os.replace(f"{OUT}/ch03_rocket.tmp.mp4", f"{OUT}/ch03_rocket.mp4"); print("done", TOTAL)
