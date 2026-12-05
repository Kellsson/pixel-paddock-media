"""Storyboard stills: Ferrari 2026 season review (long-form). python3 sb_ferrari26.py [n]"""
import sys, math, os
import numpy as np
from scenes import *
OUT = os.path.join(HERE, "..", "..", "longform", "2026_ferrari_review", "storyboard")

TINY = [".kkkkkkkkkkkk.", ".kbbbbbbbbbbk.", "TT...kbbk...TT", "TT..kbbbbk..TT", "TTkbbbbbbbbkTT", "TTkbbbLLbbbkTT", "TT.kkkkkkkk.TT"]
MED = ["..kkkkkkkkkkkkkkkk..", "..khhhhhhhhhhhhhhk..", "..kbbbbbbbbbbbbbbk..", "..k......kk......k..", "TTT.....kbbk.....TTT",
       "TtT....kbhbbk....TtT", "TtTkkkkbhbbbbkkkkTtT", "TtTkyybbbbbbbbbyykTtT"[:20], "TtTkbbbbbLLbbbbbbkTtT"[:20], "TTT.kkkkkkkkkkkk.TTT"]

def sky_and_hills(c, horizon=74):
    c.vgrad(0, horizon + 2, ["n0", "n1", "n2", "n3", "n4", "n5", "n6"])
    c.glow(160, horizon + 4, 80, "n6", 0.45)
    for x, y in [(14, 6), (40, 14), (77, 4), (250, 9), (290, 18), (300, 3), (205, 13), (120, 10), (178, 20), (62, 24)]: c.px(x, y, "mute")
    for x in range(LW):                                  # tree line + hills, two depths
        h = 4 + 2 * math.sin(x * 0.045) + 1.5 * math.sin(x * 0.19 + 1)
        c.rect(x, horizon - h, 1, h + 3, "n3" if h > 4.5 else "n2")
    for x in range(LW):
        h = 2 + ((x * 7919) % 11 < 3) * 2 + 1.2 * math.sin(x * 0.3)
        c.rect(x, horizon - h + 1, 1, h + 3, "k1")

def stand(c, side, VX, horizon, seed):
    """perspective grandstand: rows of heads + shirts on steps, roof above"""
    rng = np.random.default_rng(seed)
    crowd = ["r1"] * 6 + ["r2"] * 6 + ["r3"] * 2 + ["k3"] * 5 + ["k4"] * 3 + ["n3"] * 3 + ["w1", "yel", "ink"]
    inner = VX + side * 34
    edge = 0 if side < 0 else LW - 1
    rows = 11
    for x in range(min(int(inner), edge), max(int(inner), edge) + 1):
        t = abs(x - inner) / abs(edge - inner)
        top, bot = horizon - 8 - t * 40, horizon + 2 + t * 40
        c.rect(x, top - 3 - t * 4, 1, 3 + t * 4, "k1")            # roof
        c.px(x, top - 3 - t * 4, "k3")
        hgt = bot - top
        for y in range(int(top), int(bot)):
            u = (y - top) / hgt * rows; f = u - int(u)
            if f < 0.22: col = "k2"                              # step
            elif f < 0.55: col = rng.choice(["k3", "w2", "k3", "n4", "k2"]) if rng.random() < 0.6 else "k1"   # heads
            else: col = rng.choice(crowd) if rng.random() < 0.8 else "k1"                                 # shirts
            c.px(x, y, col)
        c.rect(x, int(bot), 1, 2, "k2")
        c.rect(x, int(bot) + 2, 1, 2, "rule")                    # fence
    # waving flags (plain colours)
    for fx, fc in ([(22, "r3"), (48, "yel"), (80, "r2"), (104, "ink")] if side < 0 else [(296, "r3"), (268, "r2"), (238, "yel"), (212, "r3")]):
        t = abs(fx - inner) / abs(edge - inner); fy = int(horizon - 8 - t * 40) - 6 - int(t * 6)
        c.rect(fx, fy, 1, 10, "k3")
        for j in range(5):
            for i in range(8):
                c.px(fx + 1 + i, fy + j + int(1.2 * math.sin(i * 0.9)), fc)

def still_start():
    c = Canvas()
    VX, VY = 160, 74
    sky_and_hills(c, VY)
    stand(c, -1, VX, VY, 1); stand(c, 1, VX, VY, 2)
    for y in range(VY + 2, LH):                                  # track
        t = (y - VY) / (LH - VY); half = 8 + t * 182
        x0, x1 = int(VX - half), int(VX + half)
        for x in range(max(0, x0), min(LW, x1)):
            c.a[y, x] = C("k2") if BAYER[y % 4, x % 4] > 0.35 + 0.45 * t else C("k1")
        kw = max(1, int(1 + t * 8)); stripe = int((1 / max(0.05, t)) * 3) % 2
        for x in list(range(x0 - kw, x0)) + list(range(x1, x1 + kw)): c.px(x, y, "sig" if stripe else "ink")
    for gy, off in [(90, 1), (99, -1), (112, 1), (130, -1), (156, 1)]:  # grid boxes
        t = (gy - VY) / (LH - VY); half = 8 + t * 182; xs = VX + off * half * 0.40
        c.rect(int(xs - t * 26), gy, int(t * 52), max(1, int(t * 2.5)), "mute")
    # gantry
    for px_ in (116, 202): c.rect(px_, 44, 3, VY - 44 + 4, "k3"); c.rect(px_, 44, 1, VY - 40, "k4")
    c.rect(110, 36, 100, 11, "k0"); c.rect(110, 36, 100, 1, "k4"); c.rect(110, 46, 100, 1, "k3")
    for i in range(5):
        lx = 119 + i * 17
        for j in range(2): c.glow(lx + 3 + j * 6, 41.5, 12, "sig", 0.5)
        c.rect(lx, 38, 13, 7, "k1")
        for j in range(2): c.rect(lx + 1 + j * 6, 39, 5, 5, "sig"); c.rect(lx + 2 + j * 6, 40, 2, 1, "r4")
    # field
    tiny = dict(k="k1", b="teal", T="k0", L="sig")
    c.sprite(TINY, 178, 84, tiny); c.sprite(TINY, 132, 92, tiny)
    c.rect(124, 117, 40, 1, "k0")
    c.sprite(CAR_REAR_MED, 112, 104, CAR_REAR_PAL)
    c.rect(178, 152, 42, 2, "k0")
    c.sprite(CAR_REAR, 179, 135, CAR_REAR_PAL)
    c.panel(24, 146, 108, 24, edge="r2")
    c.text(24 * S + 26, 146 * S + 26, "SEASON 2026", 3, "mute", "silk")
    c.text(24 * S + 26, 146 * S + 70, "FERRARI", 6, "ink")
    return c

# ---------------------------------------------------------------- data still: lap 1
LAP1 = [("FERRARI", "r2", "ink", 34), ("MCLAREN", (255, 128, 0), "k1", -3), ("RED BULL", (30, 65, 160), "r3", -8), ("MERCEDES", "teal", "k1", -29)]

def bg_paper(c, seed=3):
    rng = np.random.default_rng(seed)
    for _ in range(420): c.px(int(rng.integers(0, LW)), int(rng.integers(0, LH)), "speck")

def hcar(body, accent="ink", wings="k1"):
    """CAR_TOP rotated to drive right (nose on the right)"""
    rows = [''.join(r[i] for r in CAR_TOP[::-1]) for i in range(len(CAR_TOP[0]))]
    return rows, car_top_pal(body, accent, wings)

def topdown_track(c, pts, half=8, x0=0, x1=LW, y0=0, y1=LH):
    """grass, kerbs, gravel trap and asphalt around a centre line (list of (x, y)), in a window"""
    P = np.array(pts, float)
    seg = []
    for (ax, ay), (bx, by) in zip(P[:-1], P[1:]):
        n = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        for u in np.linspace(0, 1, n, endpoint=False): seg.append((ax + (bx - ax) * u, ay + (by - ay) * u))
    seg = np.array(seg); s_len = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(seg, axis=0).T))])
    ys, xs = np.mgrid[y0:y1, x0:x1]
    d = np.full(xs.shape, 1e9); si = np.zeros(xs.shape)
    for k, (sx, sy) in enumerate(seg[::2]):
        dd = np.hypot(xs - sx, ys - sy); m = dd < d; d[m] = dd[m]; si[m] = s_len[k * 2]
    return d, si

def still_lap1():
    c = Canvas()
    W0 = 206                                                  # scene width, pylon to the right
    # centre line: start straight left->right, then turn 1 (right-hander, going up)
    pts = [(-10, 128)] + [(150 + 34 * math.sin(a), 94 + 34 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 20)] + [(184, 40), (184, -10)]
    d, si = topdown_track(c, pts, x1=W0)
    rng = np.random.default_rng(4)
    for y in range(LH):
        for x in range(W0):
            dd = d[y, x]
            if dd < 9: col = "k2" if BAYER[y % 4, x % 4] > 0.2 else "k1"                    # asphalt
            elif dd < 11: col = "sig" if int(si[y, x] / 4) % 2 else "ink"                  # kerb
            elif x > 176 and y > 104 and dd < 34: col = ((206, 180, 132) if BAYER[y % 4, x % 4] > 0.5 else (176, 150, 106))   # gravel
            elif x > 172 and y > 100 and dd < 38: col = "k0" if (x + y) % 3 else "sig"       # tyre wall
            else:
                stripe = (x // 10) % 2
                col = ((44, 96, 36) if stripe else (38, 84, 32)) if BAYER[y % 4, x % 4] > 0.15 else (30, 66, 26)
            c.a[y, x] = C(col)
    # pit wall + pit lane + garages along the top of the straight
    c.rect(0, 100, 150, 2, "ink"); c.rect(0, 102, 150, 1, "k3")
    c.rect(0, 84, 150, 16, "k2")
    for x in range(0, 150, 2): c.px(x, 92, "yel" if x % 8 < 4 else "k2")
    c.rect(0, 62, 150, 22, "k1")
    for i in range(10):
        gx = 3 + i * 15; c.rect(gx, 66, 12, 18, "k0"); c.rect(gx + 1, 67, 10, 1, "w2")
        c.sprite(PERSON, gx + 4, 72, person_pal("r2" if i in (3, 4) else "k4"))
    c.rect(0, 54, 150, 8, "k3"); c.rect(0, 54, 150, 1, "k4")
    # grandstand roofs at top-left (seen from above), crowd as speckle
    for y in range(0, 52):
        for x in range(0, 150):
            r5 = y % 5
            if r5 == 0: col = "k3"                                   # seat row edge
            elif r5 in (2, 3) and x % 2 == (y // 5) % 2 and rng.random() < 0.8:
                col = rng.choice(["r2", "r3", "r1", "k4", "w2", "yel"], p=[.35, .15, .2, .15, .1, .05])   # spectators
            else: col = "k2" if r5 != 4 else "k1"
            c.a[y, x] = C(col)
    # start grid slots
    for i in range(6):
        gx = 30 + i * 18; c.rect(gx, 120 + (i % 2) * 8, 1, 6, "ink"); c.rect(gx, 120 + (i % 2) * 8, 6, 1, "ink")
    # the cars heading into turn 1: two Ferraris got the jump
    fer = hcar("r2", "ink"); mer = hcar("teal", "k1"); mcl = hcar((255, 128, 0), "k1"); rb = hcar((30, 65, 160), "r3")
    for (rows, pal), x, y, streak in [(fer, 148, 116, 1), (fer, 140, 126, 1), (mer, 124, 118, 0), (mer, 118, 128, 0),
                                       (mcl, 102, 119, 0), (rb, 96, 127, 0), (mcl, 80, 118, 0), (rb, 74, 128, 0)]:
        if streak:
            for k in range(4): c.rect(x - 4 - k * 5, y + 2 + (k % 2) * 3, 3, 1, "ink" if k < 2 else "k3")
        c.sprite(rows, x, y, pal)
    # trackside LED pylon (data lives in the world)
    c.rect(W0, 0, LW - W0, LH, "k0")
    c.rect(214, 18, 98, 140, "k1"); c.frame(214, 18, 98, 140, "k3"); c.rect(214, 18, 98, 1, "k4")
    c.rect(258, 158, 10, 22, "k2")
    for y in range(22, 154, 2):
        for x in range(218, 308, 2): c.px(x, y, (22, 20, 18))        # LED dot grid
    c.text(218 * S + 6, 24 * S, "LAP 1 - 22 RACES", 2, "mute", "silk", shadow=None)
    c.text(218 * S + 6, 32 * S, "PLACES GAINED", 3, "ink", "ps2p", shadow=None)
    for k, (name, col, acc, v) in enumerate(LAP1):
        y = 50 + k * 24
        c.rect(218, y, 2, 14, col)
        c.text(223 * S, (y + 1) * S, name, 2, "mute", "silk", shadow=None)
        c.text(223 * S, (y + 7) * S, f"{v:+d}", 4, "acc" if v > 0 else "sig", "ps2p", shadow=None)
        for i in range(abs(v)):
            bx = 252 + (i % 17) * 3; by = y + 3 + (i // 17) * 5
            c.rect(bx, by, 2, 4, C("acc") if v > 0 else C("sig"))
    c.text(218 * S + 6, 148 * S, "TOP-4 TEAMS", 2, "mute", "silk", shadow=None)
    return c

# ---------------------------------------------------------------- "if races ended after lap n" (season points, top-10 scoring)
FADE = [(1, 594, 570), (2, 611, 518), (3, 649, 518), (4, 665, 503), (5, 666, 496), (6, 664, 500), (8, 681, 499), (10, 684, 501), (15, 670, 504)]

def arcade_cabinet(c, x, y, w, h):
    """screen bezel of an arcade cabinet in the brand palette; returns the inner screen rect"""
    c.rect(x - 14, y - 22, w + 28, h + 44, "k1")
    c.rect(x - 14, y - 22, w + 28, 2, "k3"); c.rect(x - 14, y - 22, 2, h + 44, "k2"); c.rect(x + w + 12, y - 22, 2, h + 44, "k0")
    c.rect(x - 10, y - 18, w + 20, 12, "r1"); c.rect(x - 10, y - 18, w + 20, 1, "r3")        # marquee
    for i in range(0, w + 20, 4): c.px(x - 10 + i, y - 8, "yel")
    c.rect(x - 4, y - 4, w + 8, h + 8, "k0")
    c.rect(x, y, w, h, (16, 18, 14))
    for yy in range(y, y + h, 2): c.rect(x, yy, w, 1, (13, 14, 11))                          # scanlines
    c.rect(x - 14, y + h + 8, w + 28, 14, "k2")                                              # control deck
    for bx, col in ((x + 20, "sig"), (x + 34, "yel"), (x + 48, "acc")): c.rect(bx, y + h + 11, 6, 6, col); c.px(bx + 1, y + h + 11, "ink")
    c.rect(x + w - 40, y + h + 10, 3, 8, "k4"); c.rect(x + w - 42, y + h + 8, 7, 4, "sig")    # joystick
    return x, y, w, h

def still_fade():
    c = Canvas(); bg_paper(c, 5)
    # room: dark arcade floor glow
    for y in range(150, LH):
        for x in range(LW): c.a[y, x] = C("k1") if BAYER[y % 4, x % 4] > (y - 150) / 40 else C("k0")
    sx, sy, sw, sh = arcade_cabinet(c, 48, 28, 224, 110)
    c.glow(160, 80, 150, "n2", 0.18)
    c.text(52 * S, 13 * S, "IF EVERY RACE ENDED AFTER LAP ...", 3, "ink", "ps2p", shadow=None)
    # plot: x = lap (1..15), y = season points
    def X(l): return sx + 22 + (l - 1) / 14 * (sw - 52)
    def Y(v): return sy + sh - 16 - (v - 460) / (700 - 460) * (sh - 34)
    for v in (500, 600, 700):
        for xx in range(sx + 18, sx + sw - 24, 3): c.px(xx, Y(v), (40, 44, 36))
        c.text((sx + 3) * S, (Y(v) - 2) * S, str(v), 2, "mute", "silk", shadow=None)
    for l in (1, 5, 10, 15): c.text(X(l) * S, (sy + sh - 11) * S, f"L{l}", 2, "mute", "silk", anchor="c", shadow=None)
    for idx, col in ((1, "teal"), (2, "r3")):
        pts = [(X(l), Y(t[idx])) for t in FADE for l in [t[0]]]
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            c.line(ax, ay, bx, by, col); c.line(ax, ay + 1, bx, by + 1, col)
    # gap callouts at lap 1 and lap 4
    for l, m, f in ((1, 594, 570), (4, 665, 503)):
        c.rect(X(l), Y(m), 1, Y(f) - Y(m), "yel")
    rows, pal = hcar("r2", "ink"); c.sprite(rows, X(15) + 2, Y(504) - 3, pal)
    rows, pal = hcar("teal", "k1"); c.sprite(rows, X(15) + 2, Y(670) - 3, pal)
    c.text((X(1) + 3) * S, (Y(582) - 1) * S, "GAP 24", 2, "yel", "silk", shadow=None)
    c.text((X(4) + 3) * S, (Y(585)) * S, "GAP 162", 2, "yel", "silk", shadow=None)
    c.text((sx + sw - 58) * S, (sy + 6) * S, "MERCEDES", 2, "teal", "silk", shadow=None)
    c.text((sx + sw - 58) * S, (sy + 12) * S, "FERRARI", 2, "r3", "silk", shadow=None)
    c.panel(24, 160, 272, 14, edge="rule")
    c.text(30 * S, 165 * S, "SEASON POINTS AFTER LAP N - TOP-10 POINTS PER RACE, 22 GPS", 2, "mute", "silk", shadow=None)
    return c

# ---------------------------------------------------------------- podium (Barcelona, round 7)
DRIVER = [  # 11x22 race-suit figure, arms up option via 'u' rows; plain suits, no logos, helmet-less (cap)
    "....ccc....", "...ccccc...", "...sssss...", "...sssss...", "....sss....", ".....n.....",
    "..bbbbbbb..", ".bbbbbbbbb.", "bb.bbabb.bb", "bb.bbabb.bb", "ss.bbbbb.ss", "...bbbbb...",
    "...bbbbb...", "...bb.bb...", "...bb.bb...", "...bb.bb...", "...bb.bb...", "...kk.kk...", ]
DRIVER_UP = [r for r in DRIVER]
DRIVER_UP[6:11] = ["s.bbbbbbb.s", "bbbbbbbbbbb", "...bbabb...", "...bbabb...", "...bbbbb..."]
DRIVER_UP = [".s.......s.", "bb.......bb", "bb..ccc..bb", ".bbccccc.b."[:11], ".b.sssss.b.", "...sssss...", "....sss....", ".....n.....",
             "..bbbbbbb..", "..bbbbbbb..", "...bbabb...", "...bbabb...", "...bbbbb...", "...bbbbb...", "...bb.bb...", "...bb.bb...",
             "...bb.bb...", "...bb.bb...", "...kk.kk..."]

def still_podium():
    c = Canvas()
    c.vgrad(0, 92, [(60, 110, 190), (90, 150, 220), (150, 195, 235), (210, 225, 236)])
    for cx, cy in ((40, 18), (250, 28), (120, 10)):                              # clouds
        for i in range(5): c.rect(cx + i * 4 - 6, cy - (2 if i in (1, 2, 3) else 0), 10, 5, (236, 240, 246))
        c.rect(cx - 6, cy + 4, 26, 2, (206, 216, 230))
    # hills + main stand in the back
    for x in range(LW):
        h = 10 + 5 * math.sin(x * 0.02 + 2) + 2 * math.sin(x * 0.11)
        c.rect(x, 92 - h, 1, h, (120, 140, 110) if x % 7 else (110, 130, 100))
    stand_bg = np.random.default_rng(9)
    for y in range(62, 100):
        for x in range(LW):
            if y < 66: col = (70, 70, 76)
            elif y % 3 == 0: col = (92, 90, 96)
            else: col = stand_bg.choice([PAL["r2"], PAL["r3"], (200, 180, 160), (120, 110, 120), PAL["r1"], (250, 220, 80)], p=[.3, .1, .15, .25, .15, .05])
            c.a[y, x] = col
    # podium building: roof, balcony, steps
    c.rect(70, 36, 180, 8, "k2"); c.rect(70, 36, 180, 1, "k4"); c.rect(76, 44, 4, 70, "k3"); c.rect(240, 44, 4, 70, "k3")
    c.rect(80, 44, 160, 70, (34, 34, 40))
    c.rect(80, 108, 160, 6, "k3"); c.rect(70, 114, 180, 3, "ink")
    # steps (P2 left, P1 middle, P3 right)
    for x0, w, top, num in ((106, 34, 92, "2"), (143, 34, 84, "1"), (180, 34, 96, "3")):
        c.rect(x0, top, w, 108 - top, "ink"); c.rect(x0, top, w, 1, (255, 255, 255)); c.rect(x0 + w - 1, top, 1, 108 - top, "mute")
    c.text(123 * S, 98 * S, "2", 3, "k2", "ps2p", anchor="c", shadow=None)
    c.text(160 * S, 93 * S, "1", 4, "r2", "ps2p", anchor="c", shadow=None)
    c.text(197 * S, 101 * S, "3", 3, "k2", "ps2p", anchor="c", shadow=None)
    # drivers (plain team colours)
    c.sprite(DRIVER, 118, 74, dict(c="k1", s=(196, 150, 120), n="k3", b="teal", a="k1", k="k0"))
    c.sprite(DRIVER_UP, 155, 65, dict(c="r1", s=(150, 104, 76), n="k3", b="r2", a="ink", k="k0"))
    c.sprite(DRIVER, 192, 78, dict(c=(255, 128, 0), s=(220, 170, 140), n="k3", b=(255, 128, 0), a="k1", k="k0"))
    # champagne spray arcs + confetti
    rng = np.random.default_rng(11)
    for sx, dirn in ((128, 1), (196, -1)):
        for i in range(26):
            u = i / 26; x = sx + dirn * u * 30; y = 72 - 22 * math.sin(u * math.pi) + rng.normal(0, 1)
            c.px(x, y, (250, 236, 170) if i % 3 else (255, 255, 230))
    for _ in range(140):
        x, y = int(rng.integers(60, 260)), int(rng.integers(20, 110))
        c.px(x, y, rng.choice([PAL["r3"], PAL["yel"], PAL["ink"], PAL["acc"], (255, 128, 0)]))
    # crowd on the main straight below: rows of people (head + shirt), some arms up, red flares with smoke
    c.rect(0, 117, LW, LH - 117, "k1")
    skins = [(232, 190, 160), (196, 150, 120), (150, 104, 76), (110, 76, 56)]
    hair = [(40, 30, 24), (90, 60, 30), (20, 20, 20), (200, 170, 110)]
    shirts = [PAL["r2"]] * 5 + [PAL["r3"]] * 2 + [PAL["r1"]] * 2 + [(250, 220, 80), PAL["ink"], (60, 60, 70), (30, 65, 160), PAL["teal"], (255, 128, 0)]
    for row, y in enumerate(range(116, LH + 4, 5)):
        for x in range(-2 + (row % 2) * 2, LW, 4):
            if rng.random() < 0.06: continue
            sh = shirts[rng.integers(len(shirts))]; sk = skins[rng.integers(4)]
            c.rect(x, y + 2, 4, 4, sh); c.px(x + 3, y + 2, tuple(max(0, v - 40) for v in sh))
            c.rect(x + 1, y, 2, 2, sk)
            if rng.random() < 0.5: c.rect(x + 1, y, 2, 1, hair[rng.integers(4)])
            if rng.random() < 0.18: c.rect(x + (0 if rng.random() < .5 else 3), y - 2, 1, 4, sk)       # arm up
            if rng.random() < 0.05:                                                                       # flag
                c.rect(x + 3, y - 7, 1, 8, "k3"); c.rect(x + 4, y - 7, 5, 3, "r3" if rng.random() < .7 else "yel")
    for fx in (34, 100, 226, 290):
        for i in range(60):
            yy = 120 - i * 0.9; xx = fx + math.sin(i * 0.3) * (1 + i * 0.12) + rng.normal(0, 1 + i * 0.05)
            col = (240, 90 + min(i * 3, 120), 80 + min(i * 3, 120)) if i < 40 else (190, 160, 160)
            c.rect(xx, yy, 2, 2, col)
        c.glow(fx, 121, 10, "w1", 0.9); c.rect(fx, 119, 2, 3, "w0")
    c.panel(8, 148, 150, 26, edge="r2")
    c.text(8 * S + 24, 148 * S + 22, "ROUND 7 - BARCELONA", 3, "mute", "silk", shadow=None)
    c.text(8 * S + 24, 148 * S + 62, "HAMILTON WINS", 5, "ink", "ps2p", shadow=None)
    c.text(8 * S + 24, 148 * S + 112, "FIRST FERRARI WIN - 3-STOP STRATEGY", 2, "acc", "silk", shadow=None)
    return c

# ---------------------------------------------------------------- team-mates: two garages, one stopwatch
CAR_SIDE = [r.ljust(50, ".") for r in [
    "kkkkk",
    "kRRRk",
    "kRRRk.................cc",
    ".kRk.................cHHc",
    "..k......hhhhhhhhhhhhhhhhhhhhh",
    "..k....hrrrrrrrrrrrrrrrrrrrrrrrrrrhh",
    "..TTTT.rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrhh....TTTT",
    ".TTttTTrrrryyyyrrrrrrrrrrrrrRRRRRRRRRRRRRRRk.TTttTT"[:50],
    ".TtkktTRRRRRRRRRRRRRRRRRRRRRkkkkkkkkkkkkkkkkkTtkktTk"[:50],
    ".TTttTTkkkkkkkkkkkkkkkkkkkkkk...........kkkkTTttTTkk"[:50],
    "..TTTT........................................TTTT.",
]]
CAR_SIDE_PAL = dict(k="k1", R="r1", r="r2", h="r3", y="yel", T="k0", t="k3", c="k2", H="ink")

def garage(c, x, num, rng):
    c.rect(x, 40, 120, 100, (26, 24, 22))
    c.rect(x, 40, 120, 3, "k3"); c.rect(x, 136, 120, 4, "k2")
    for yy in range(48, 136, 8): c.rect(x + 2, yy, 116, 1, (32, 30, 27))       # back-wall panels
    c.glow(x + 60, 44, 70, "w0", 0.35)
    c.rect(x + 20, 42, 80, 2, "w0")                                             # light bar
    # screen with car number
    c.rect(x + 40, 52, 40, 22, "k0"); c.frame(x + 40, 52, 40, 22, "k3")
    c.text((x + 60) * S, 57 * S, "No." + num, 4, "ink", "ps2p", anchor="c", shadow=None)
    c.text((x + 60) * S, 67 * S, "QUALI SIM", 2, "acc", "silk", anchor="c", shadow=None)
    # tool trolleys + tyre stack
    for tx in (x + 102,):
        c.rect(tx, 100, 14, 20, "r1"); c.rect(tx, 100, 14, 1, "r3")
        for j in range(4): c.rect(tx + 1, 103 + j * 4, 12, 1, "k1")
    for j in range(4):                                                          # tyre blankets stack
        c.rect(x + 4, 78 + j * 5, 12, 5, "k0"); c.rect(x + 4, 80 + j * 5, 12, 1, "r3")
    c.rect(x + 8, 127, 104, 3, "k0")                                            # shadow
    for px_, col in ((x + 26, "r2"), (x + 92, "r2"), (x + 62, "k4")):
        c.sprite(PERSON, px_, 106, person_pal(col), k=2)
    c.sprite(CAR_SIDE, x + 10, 106, CAR_SIDE_PAL, k=2)

def still_teammates():
    c = Canvas("k0")
    rng = np.random.default_rng(3)
    c.vgrad(0, 40, ["n0", "n1", "n1", "n2"])
    c.rect(0, 30, LW, 10, "k1")
    c.rect(0, 140, LW, 40, "k2")
    for x in range(0, LW, 2): c.px(x, 150, "yel" if x % 8 < 4 else "k2")         # pit lane line
    for y in range(141, LH):
        for x in range(LW):
            if BAYER[y % 4, x % 4] > 0.75: c.px(x, y, "k1")
    garage(c, 18, "16", rng); garage(c, 182, "44", rng)
    c.rect(138, 40, 44, 100, "k1")
    # stopwatch between the garages
    cx, cy, r = 160, 92, 22
    for y in range(cy - r - 6, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d = math.hypot(x - cx, y - cy)
            if d <= r: c.px(x, y, "ink" if d > r - 2 else (30, 28, 24))
    c.rect(cx - 3, cy - r - 6, 6, 4, "ink"); c.rect(cx - 1, cy - r - 3, 2, 3, "ink")
    for a in range(12):
        ang = a / 12 * 2 * math.pi; c.px(cx + math.sin(ang) * (r - 4), cy - math.cos(ang) * (r - 4), "mute")
    c.line(cx, cy, cx + 1, cy - r + 6, "sig"); c.line(cx + 1, cy, cx + 2, cy - r + 6, "sig")
    c.text(cx * S, (cy + 6) * S, "0.044", 4, "acc", "ps2p", anchor="c", shadow=None)
    c.text(cx * S, (cy + 13) * S, "SEC", 2, "mute", "silk", anchor="c", shadow=None)
    c.panel(24, 156, 272, 20, edge="rule")
    c.text(30 * S, 159 * S, "QUALIFYING HEAD-TO-HEAD", 2, "mute", "silk", shadow=None)
    c.text(30 * S, 166 * S, "LECLERC 13 - 9 HAMILTON", 3, "ink", "ps2p", shadow=None)
    c.text(290 * S, 167 * S, "MEDIAN GAP 0.044 S", 2, "acc", "silk", anchor="r", shadow=None)
    c.text(160 * S, 8 * S, "SAME CAR. 4 HUNDREDTHS.", 4, "ink", "ps2p", anchor="c", shadow=None)
    return c

def main(which):
    fs = {"1": ("01_cold_open.png", still_start), "2": ("02_lap1.png", still_lap1), "5": ("05_fade.png", still_fade), "3": ("03_podium.png", still_podium), "4": ("04_teammates.png", still_teammates)}
    for k, (fn, f) in fs.items():
        if which in ("all", k): f().save(os.path.join(OUT, fn)); print("wrote", fn)

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "all")
