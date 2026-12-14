"""Ferrari 2026 long-form - chapter 2 "The gamble: a smaller turbo" (1920x1080, 30 fps).
A) wipe from chapter 1, chapter opener
B) explainer: three cards build up (no MGU-H -> turbo lag / Ferrari's smaller turbo spools faster / the price: less peak power),
   spinning pixel turbos, sources on screen. Facts with >= 2 sources: The Race 19.02.26 + 19.05.26, Motor Sport 27.03.26, Autosport,
   RacingNews365 (no horsepower figures - the reported numbers disagree).
C) Silverstone start in top view, real time, from the grid to past the first corners (Ferrari 1-2), top-3 timing tower;
   smooth grid + launch from start_replay "smooth" (telemetry speed pulled onto the real location)
D) hero chart: speed over the first 8 s after lights out, LEC/HAM vs ANT/RUS, callouts
Usage: python3 ch02_gamble.py [still|video] [out_dir]"""
import os, sys, math, json, subprocess, wave, datetime as dt
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
import ch00_cold_open as C0                      # Silverstone replay (start_replay gbr26), tags, head/foot
SR, SB, TV, music = C0.SR, C0.SB, C0.TV, C0.music
from topview import text, text_w, panel, B
from ch00_title import ease, race_card
MODE, OUT = C0.MODE, C0.OUT
W, H, FPS = 1920, 1080, 30
RED, YEL, TEAL = SB.TEAM["Ferrari"], SB.HAMC, SB.TEAM["Mercedes"]
TEAL2 = (120, 236, 214)                          # Russell: lighter Mercedes teal (team-mates told apart)
COL = {"LEC": RED, "HAM": YEL, "ANT": TEAL, "RUS": TEAL2}
def ctext(im, cx, y, s, p, col, font="ps2p"): text(im, cx, y, s, p, col, font, anchor="c", shadow=None)

# ---- telemetry: OpenF1 car_data around the start (fetched to /home/claude/data/gbr26/car_data_start.json, local only)
T0 = dt.datetime.fromisoformat(open("/home/claude/data/gbr26/T0.txt").read().strip())
_cd = json.load(open("/home/claude/data/gbr26/car_data_start.json"))
TEL = {}
for num, code in (("16", "LEC"), ("44", "HAM"), ("12", "ANT"), ("63", "RUS")):
    a = np.array([((dt.datetime.fromisoformat(x["date"]) - T0).total_seconds(), x["speed"], x["n_gear"]) for x in _cd[num]])
    TEL[code] = a[np.argsort(a[:, 0])]
spd = lambda c, t: float(np.interp(t, TEL[c][:, 0], TEL[c][:, 1]))
def gear(c, t): i = np.searchsorted(TEL[c][:, 0], t, side="right") - 1; return int(TEL[c][max(0, i), 2])
def t_at(c, v):
    """first time the car reaches v km/h (linear between samples)"""
    a = TEL[c]; i = int(np.nonzero(a[:, 1] >= v)[0][0]); return a[i - 1, 0] + (v - a[i - 1, 1]) / (a[i, 1] - a[i - 1, 1]) * (a[i, 0] - a[i - 1, 0])
# headline numbers, measured on the samples
TS = TEL["LEC"][:, 0]; k_ = int(np.argmax([(spd("LEC", t) - spd("ANT", t)) if 0 < t < 6 else -1 for t in TS])); T_MAX = TS[k_]
D_MAX = int(round(spd("LEC", T_MAX) - spd("ANT", T_MAX)))
D200 = t_at("ANT", 200) - t_at("LEC", 200)
EQUAL_UNTIL = max(t for t in TS if 0 < t < 4 and abs(spd("LEC", t) - spd("ANT", t)) <= 1 and spd("LEC", t) > 0)
print(f"max LEC-ANT {D_MAX} km/h at {T_MAX:.2f} s; 200 km/h LEC {t_at('LEC',200):.2f} ANT {t_at('ANT',200):.2f} (+{D200:.2f}); equal until {EQUAL_UNTIL:.2f} s")

# ---- timeline
# (Marius 14 Dec) the speed chart cuts in right after the launch, then the start continues to show the payoff (Ferrari 1-2)
T_WIPE, T_OPEN, T_CARDS, T_CHART = 1.0, 3.0, 17.0, 15.0
RT_CUT = 6.0                                     # race time at which the chart cuts in
t_open = T_WIPE; t_cards = t_open + T_OPEN; t_tv = t_cards + T_CARDS
t_tv1 = t_tv + 1.0 + 2.5 + 1.0                   # wipe -> race card (2.5 s) -> wipe; top view part 1: race time TV_A .. RT_CUT
GBR_CARD = ("GREAT BRITAIN", "ROUND 9  -  GRID: LECLERC P2, HAMILTON P3", "UK")
t_chart = t_tv1 + (RT_CUT - (-3.0)) + 1.0        # wipe to the chart
t_tv2 = t_chart + T_CHART + 1.0                  # wipe back, part 2: RT_CUT .. TV_B
TOTAL = t_tv2 + (24.0 - RT_CUT)
def t_of_rt(rt): return t_tv1 + (rt + 3.0) if rt <= RT_CUT else t_tv2 + (rt - RT_CUT)
TV_A, TV_B, SLOW = -3.0, 24.0, 1.0              # race time shown in the top view, real time (Marius 14 Dec), on past the first corners

def wipe(prev, nxt, u, team="Ferrari"):
    spr = TV.car_image(team, 10).rotate(-90, resample=Image.NEAREST, expand=True)
    x = int(-spr.width + ease(u) * (W + 2 * spr.width)); edge = max(0, min(W, x - spr.width // 2))
    im = prev.copy(); im.paste(nxt.crop((0, 0, edge, H)), (0, 0))
    ImageDraw.Draw(im).rectangle([edge - 6, 0, edge, H], fill=SB.TEAM[team]); im.paste(spr, (x - spr.width, H // 2 - spr.height // 2), spr)
    return im

def page(tp, sub=None):
    """chapter page: tab + title (typed in at tp 0..), sources line"""
    im = SB.bg(); d = ImageDraw.Draw(im)
    tab = "02  THE GAMBLE"; tw = text_w(tab, 3, "silk") + 40; u = ease(tp / 0.3)
    d.rectangle([60, 50, 60 + tw * u, 100], fill=SB.SEC[1])
    if u >= 1: text(im, 80, 60, tab, 3, B["paper"], "silk", shadow=None)
    text(im, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    return im, d

# ---- opener
def opener(t):
    im, d = page(t)
    s = "A SMALLER TURBO"; n = min(len(s), int(max(0, t - 0.4) / 0.06) + 1) if t > 0.4 else 0
    ctext(im, W // 2, 420, s[:n], 10, B["ink"])
    if t > 1.6: ctext(im, W // 2, 600, "FERRARI'S BIG BET FOR THE NEW 2026 ENGINES", 4, B["acc"], "silk")
    return im

# ---- explainer cards
def turbo(size, ang, col, k=4):
    """pixel turbo: snail housing + spinning compressor wheel; drawn at 1/k and scaled up (hard pixels)"""
    s = size // k; im = Image.new("RGBA", (s + 4, s + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2 + 2; r = s / 2
    pts = [(c + (r * (0.55 + 0.45 * a / (2 * math.pi))) * math.cos(a), c + (r * (0.55 + 0.45 * a / (2 * math.pi))) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)]
    d.polygon(pts + [(c + r, c - r * 0.25), (c + r, c)], fill=(70, 66, 58, 255), outline=col)
    rw = r * 0.42; d.ellipse([c - rw, c - rw, c + rw, c + rw], fill=(28, 26, 22, 255), outline=col)
    for j in range(6):
        a = ang + j * math.pi / 3; d.line([(c, c), (c + rw * 0.9 * math.cos(a), c + rw * 0.9 * math.sin(a))], fill=col, width=max(1, s // 40))
    return im.resize((im.width * k, im.height * k), Image.NEAREST)

CARDS = [("THE 2026 RULES", ["NO MGU-H ANY MORE:", "THE TURBO CAN'T BE", "SPUN UP ELECTRICALLY"], "= TURBO LAG AT THE START", B["mute"]),
         ("FERRARI'S CHOICE", ["A SMALLER TURBO:", "LESS TO SPIN UP,", "BOOST READY SOONER"], "= ROCKET STARTS", B["acc"]),
         ("THE PRICE", ["LESS PEAK POWER", "THAN A BIGGER TURBO", "AT HIGH REVS"], "= SLOWER AT TOP SPEED", RED)]
def cards(t):
    im, d = page(99)
    text(im, 60, 130, "WHY FERRARI STARTED LIKE A ROCKET", 5, B["ink"], shadow=None)
    text(im, 60, H - 56, "SOURCES: THE RACE (19.02.26, 19.05.26), MOTOR SPORT (27.03.26), AUTOSPORT, RACINGNEWS365", 2, B["mute"], "silk", shadow=None)
    cw, ch, y0 = 520, 600, 250
    for i, (head, lines, res, col) in enumerate(CARDS):
        t0 = 0.4 + i * 5.0; u = ease((t - t0) / 0.4)
        if u <= 0: continue
        x0 = 100 + i * 620; hh = int(ch * u)
        d.rectangle([x0, y0, x0 + cw, y0 + hh], fill=B["paper"], outline=col, width=5)
        if u < 1: continue
        ctext(im, x0 + cw // 2, y0 + 34, head, 3, col)
        tt = t - t0
        if i == 0:   # big turbo: slow, lagging spin-up
            ang = 0.6 * max(0, tt - 1.0) ** 2; im.paste(tb := turbo(200, ang, B["mute"]), (x0 + cw // 2 - tb.width // 2, y0 + 100), tb)
        elif i == 1:  # small turbo: spins fast at once
            ang = 9.0 * tt; im.paste(tb := turbo(130, ang, B["acc"]), (x0 + cw // 2 - tb.width // 2, y0 + 135), tb)
        else:         # price: speed bar that stops short of the limit
            bx0, bx1, by = x0 + 60, x0 + cw - 60, y0 + 190; d.rectangle([bx0, by, bx1, by + 30], outline=B["rule"], width=3)
            f = 0.88 * ease((tt - 0.6) / 1.4); d.rectangle([bx0 + 4, by + 4, bx0 + 4 + (bx1 - bx0 - 8) * f, by + 26], fill=RED)
            d.line([(bx1 - 4, by - 14), (bx1 - 4, by + 44)], fill=B["ink"], width=4); ctext(im, bx1 - 4, by + 54, "TOP SPEED", 2, B["mute"], "silk")
        for j, l in enumerate(lines):
            if tt > 1.0 + 0.35 * j: ctext(im, x0 + cw // 2, y0 + 340 + 46 * j, l, 3, B["ink"], "silk")
        if tt > 2.4:
            d.rectangle([x0 + 30, y0 + ch - 96, x0 + cw - 30, y0 + ch - 36], fill=col)
            ctext(im, x0 + cw // 2, y0 + ch - 80, res, 3, B["paper"], "silk")
        if i < 2 and tt > 3.4:
            a = ease((tt - 3.4) / 0.4); SB.arrow(d, x0 + cw + 12, y0 + ch // 2, x0 + cw + 12 + 76 * a, y0 + ch // 2, col=B["ink"], w=6, head=20)
    return im

# ---- top view, half speed
TAGS4 = {"ANT": TEAL, "LEC": RED, "RUS": TEAL2, "HAM": YEL}
def speed_panel(im, t):
    x0, y0, w, rh = 40, 160, 430, 92
    panel(im, x0 - 16, y0 - 70, w, 70 + rh * 4 + 20)
    text(im, x0, y0 - 52, "SPEED  (KM/H)" if t >= 0 else "SPEED  -  GRID", 3, B["mute"], "silk", shadow=None)
    for i, (c, row) in enumerate((("ANT", "P1"), ("LEC", "P2"), ("HAM", "P3"), ("RUS", "P4"))):
        y = y0 + i * rh + (12 if i >= 2 else 0); v = spd(c, t) if t > 0 else 0
        text(im, x0, y, row, 2, B["mute"], "silk", shadow=None); text(im, x0 + 44, y - 6, c, 4, COL[c], shadow=None)
        text(im, x0 + w - 40, y - 6, f"{int(round(v))}", 4, B["ink"], anchor="r", shadow=None)
        bw = (w - 170) * min(1, v / 260); ImageDraw.Draw(im).rectangle([x0, y + 40, x0 + bw, y + 54], fill=COL[c])
        text(im, x0 + w - 40, y + 34, f"GEAR {gear(c, t) if t > 0 else 1}", 2, B["mute"], "silk", anchor="r", shadow=None)
    ImageDraw.Draw(im).line([(x0, y0 + 2 * rh - 4), (x0 + w - 40, y0 + 2 * rh - 4)], fill=B["rule"], width=2)
CAMS = []
def cam_zoom(tv):
    """smoothed camera path (EMA over the frames, computed once) + zoom 2.4 on the grid easing to 1.8 after the launch"""
    if not CAMS:
        cam = SR.cam_target(TV_A).astype(float)
        for i in range(int((TV_B - TV_A) * FPS) + 2):
            rt = TV_A + i / FPS; cam = cam + (SR.cam_target(min(rt, -0.5) if rt < 1.5 else rt) - cam) * (0.12 if rt < 2 else 0.18); CAMS.append(cam.copy())
    i = min(len(CAMS) - 1, int(round(tv * FPS))); rt = TV_A + tv
    return CAMS[i], 2.4 - 0.6 * ease((rt - 2.0) / 3.0)
def topview(tv):
    rt = TV_A + tv * SLOW; cam, zoom = cam_zoom(tv)
    im, org = SR.world.frame(cam[0], cam[1], zoom); xy = {}
    for c in sorted(SR.cars, key=lambda c: c["code"] in TAGS4):
        if rt < c["t"][0] or rt > c["t"][-1]: continue
        if c["code"] in SR.HIDE and np.interp(rt, *SR.HIDE[c["code"]]) > 0.5: continue
        p, hd, kmh, s = SR.state(c, rt); x, y = SR.world.screen(p, org)
        if -80 < x < W + 80 and -80 < y < H + 80: TV.draw_car(im, c["team"], x, y, hd, k=4 if zoom > 2.1 else 3); xy[c["code"]] = (x, y, hd)
    C0.PLACED.clear()
    for code, col in TAGS4.items():
        if code in xy and 40 < xy[code][0] < W - 40 and 40 < xy[code][1] < H - 40: C0.tag(im, *xy[code], code, col)
    SR.tower(im, rt, n=3); C0.head(im)
    if rt >= 11.5:                                       # official timing: LEC P1 at 11.0 s, HAM P2 at 11.3 s
        u = ease((rt - 11.5) / 0.3); w_, h_ = 560, 120; cx = W // 2; y_ = H - 90 - h_; k = 0.6 + 0.4 * u
        ImageDraw.Draw(im).rectangle([cx - w_ * k / 2, y_ + h_ * (1 - k) / 2, cx + w_ * k / 2, y_ + h_ * (1 + k) / 2], fill=B["paper"], outline=RED, width=5)
        if u >= 1: ctext(im, cx, y_ + 20, "FERRARI 1-2", 6, RED); ctext(im, cx, y_ + 82, "11 SECONDS IN  -  OFFICIAL TIMING", 2, B["ink"], "silk")
    s_ = "DATA: OPENF1 LOCATION + CAR DATA (CC BY-NC-SA), FIA TIMING   MAP: (C) OPENSTREETMAP"; tw_ = text_w(s_, 2, "silk")
    panel(im, W - 60 - tw_, H - 58, tw_ + 40, 40, alpha=200); text(im, W - 40, H - 44, s_, 2, B["mute"], "silk", anchor="r", shadow=(10, 9, 8))
    if rt < 3: SR.lights(im, rt)
    return im

# ---- hero chart: speed traces
X0, X1, Y0, Y1 = 260, 1500, 290, 880; TMAX = 8.0
cx_ = lambda t: X0 + t / TMAX * (X1 - X0); cy_ = lambda v: Y1 - v / 280 * (Y1 - Y0)
def callout_c(im, cx, y, lines, col, u=1.0):
    ws = [text_w(l, 5 if i == 0 else 3, "ps2p" if i == 0 else "silk") for i, l in enumerate(lines)]
    w = max(ws) + 60; h = 40 + 56 + 42 * (len(lines) - 1); k = 0.6 + 0.4 * ease(u); d = ImageDraw.Draw(im)
    d.rectangle([cx - w * k / 2, y + h * (1 - k) / 2, cx + w * k / 2, y + h * (1 + k) / 2], fill=B["paper"], outline=col, width=5)
    if u >= 1:
        ctext(im, cx, y + 22, lines[0], 5, col)
        for i, l in enumerate(lines[1:]): ctext(im, cx, y + 84 + 42 * i, l, 3, B["ink"], "silk")
    return cx - w / 2, y, w, h
def chart(tc):
    im, d = page(99)
    s = "SPEED AFTER LIGHTS OUT  -  BRITISH GP 2026"; n = min(len(s), int(tc / 0.02) + 1); text(im, 60, 130, s[:n], 5, B["ink"], shadow=None)
    if tc > 0.6: text(im, 62, 200, "FRONT TWO ROWS: FERRARI VS MERCEDES, CAR TELEMETRY", 3, B["mute"], "silk", shadow=None)
    text(im, 60, H - 56, "DATA: OPENF1 CAR DATA (CC BY-NC-SA), BRITISH GP 2026, ~4 SAMPLES PER SECOND", 2, B["mute"], "silk", shadow=None)
    for k, v in enumerate(range(0, 281, 50)):
        uu = ease((tc - 0.5 - 0.08 * k) / 0.5)
        if uu > 0: SB.grid_y(d, X0, X0 + (X1 - X0) * uu, cy_(v))
        if uu >= 1: text(im, X0 - 20, cy_(v) - 12, str(v), 2, B["mute"], "silk", anchor="r", shadow=None)
    if tc > 1.0:
        for s_ in range(0, 9, 2): text(im, cx_(s_), Y1 + 20, f"{s_} S", 2, B["mute"], "silk", anchor="c", shadow=None)
    tl = min(TMAX, max(0.0, (tc - 1.4) / 6.0 * TMAX))         # lines draw over 6 s
    heads = []
    for c in ("RUS", "ANT", "HAM", "LEC"):
        a = TEL[c]; m = (a[:, 0] >= 0) & (a[:, 0] <= tl); pts = [(cx_(0), cy_(0))] + [(cx_(t), cy_(v)) for t, v, g in a[m]]
        if tl > 0: pts.append((cx_(tl), cy_(spd(c, tl))))
        if len(pts) > 1: d.line(pts, fill=COL[c], width=6 if c in ("LEC", "ANT") else 4)
        heads.append((c, spd(c, tl), pts[-1]))
    heads.sort(key=lambda e: -e[1]); last = -99
    for c, v, (x, y) in heads:
        y = max(y, last + 34); last = y; text(im, x + 20, y - 12, f"{c} {int(round(v))}", 3, COL[c], "silk", shadow=None)
    t1 = 1.4 + 6.0 + 0.4
    if tc > t1:      # equal start: bracket over 0..EQUAL_UNTIL
        a = ease((tc - t1) / 0.4); xe = cx_(EQUAL_UNTIL); ys = cy_(spd("LEC", EQUAL_UNTIL)) - 70
        d.line([(cx_(0), ys), (cx_(0) + (xe - cx_(0)) * a, ys)], fill=B["mute"], width=4)
        if a >= 1:
            for xx in (cx_(0), xe): d.line([(xx, ys - 10), (xx, ys + 10)], fill=B["mute"], width=4)
            ctext(im, (cx_(0) + xe) / 2, ys - 44, f"EQUAL FOR {EQUAL_UNTIL:.1f} S", 3, B["ink"], "silk")
    t2 = t1 + 1.6
    if tc > t2:      # the gap: LEC vs ANT at T_MAX
        x = cx_(T_MAX); yl, ya = cy_(spd("LEC", T_MAX)), cy_(spd("ANT", T_MAX)); a = ease((tc - t2) / 0.4)
        d.line([(x, ya), (x, ya + (yl - ya) * a)], fill=RED, width=5)
        for yy in (ya, ya + (yl - ya) * a): d.line([(x - 12, yy), (x + 12, yy)], fill=RED, width=5)
        if a >= 1:
            u = (tc - t2 - 0.4) / 0.3; bx, by, bw, bh = callout_c(im, 760, 300, [f"+{D_MAX} KM/H", f"LEC VS ANT, {T_MAX:.1f} S AFTER LIGHTS OUT",
                                                                          "FERRARI SHIFTS UP EARLIER"], RED, u)
            if u >= 1: SB.arrow(d, bx + bw * 0.75, by + bh, x - 10, yl - 20, col=RED)
    t3 = t2 + 2.4
    if tc > t3:      # 200 km/h
        u = (tc - t3) / 0.3; bx, by, bw, bh = callout_c(im, 1280, 610, [f"{D200:.1f} S", "EARLIER AT 200 KM/H", "LECLERC VS ANTONELLI"], B["acc"], u)
        if u >= 1:
            xl, xa = cx_(t_at("LEC", 200)), cx_(t_at("ANT", 200)); yy = cy_(200)
            d.line([(xl, yy), (xa, yy)], fill=B["acc"], width=5)
            for xx in (xl, xa): d.line([(xx, yy - 12), (xx, yy + 12)], fill=B["acc"], width=5)
            SB.arrow(d, bx + bw / 2, by, (xl + xa) / 2, yy + 18)
    return im

TV_LAST = {}
def frame_at(t):
    if t < t_open:
        if "ch01" not in TV_LAST:
            import importlib; sys.argv = sys.argv[:1] + ["still", OUT]; C1 = importlib.import_module("ch01_season"); TV_LAST["ch01"] = C1.frame_at(C1.TOTAL - 1 / FPS)
        return wipe(TV_LAST["ch01"], opener(0), t / T_WIPE)
    if t < t_cards: return opener(t - t_open)
    if t < t_cards + 0.4: return Image.blend(opener(T_OPEN), cards(0), (t - t_cards) / 0.4)
    if t < t_tv: return cards(t - t_cards)
    cut = RT_CUT - TV_A
    if t < t_tv + 1.0: return wipe(cards(T_CARDS), race_card(0, *GBR_CARD), (t - t_tv) / 1.0)
    if t < t_tv + 3.5: return race_card(t - t_tv - 1.0, *GBR_CARD)
    if t < t_tv1: return wipe(race_card(2.5, *GBR_CARD), topview(0), (t - t_tv - 3.5) / 1.0)
    if t < t_chart - 1.0: return topview(t - t_tv1)
    if t < t_chart: return wipe(topview(cut), chart(0), (t - (t_chart - 1.0)) / 1.0)
    if t < t_tv2 - 1.0: return chart(t - t_chart)
    if t < t_tv2: return wipe(chart(T_CHART - 1.0), topview(cut), (t - (t_tv2 - 1.0)) / 1.0)
    return topview(min(TV_B - TV_A, cut + (t - t_tv2)))

if __name__ == "__main__":
    if MODE == "still":
        for t in (t_chart - 1.2, t_chart - 0.5, t_tv2 - 0.5, t_tv2 + 0.2, t_of_rt(12.5), TOTAL - 0.1): frame_at(t).save(f"{OUT}/c2_{t:05.2f}.png")
        print("total", TOTAL); sys.exit()
    tmp = f"{OUT}/ch02.tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)): ff.stdin.write(frame_at(i / FPS).tobytes())
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, f"{OUT}/ch02_video.mp4")
    song = music.song(TOTAL + 1, [(0, "title"), (t_cards, "tension"), (t_of_rt(0), "race"), (t_chart - 1.0, "title"), (t_tv2 - 1.0, "race"), (t_of_rt(11.5), "finish")]); fx = np.zeros(len(song))
    def blip(t, m, du, v):
        n = int(du * music.SR); i0 = int(t * music.SR); tt = np.arange(n) / music.SR
        if i0 + n < len(fx): fx[i0:i0 + n] += np.sign(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * tt)) * v * np.exp(-tt * 8)
    for i in range(3): blip(t_cards + 0.4 + 5 * i, 72 + 4 * i, .2, .07); blip(t_cards + 2.8 + 5 * i, 79 + 4 * i, .12, .06)
    for k in range(5):
        rt = -5 + k
        if rt >= TV_A: blip(t_of_rt(rt), 69, .25, .09)
    blip(t_of_rt(0), 81, .5, .11); blip(t_of_rt(11.5), 88, .4, .09)              # lights out, Ferrari 1-2
    for c in ("LEC",):                                                         # gear-shift ticks (Leclerc) in the top view
        g = TEL[c]
        for j in range(1, len(g)):
            if g[j, 2] > g[j - 1, 2] and TV_A < g[j, 0] < TV_B and abs(g[j, 0] - RT_CUT) > 0.1: blip(t_of_rt(g[j, 0]), 76 + 2 * min(8, int(g[j, 2])), .06, .06)
    t1 = t_chart + 1.4 + 6.0 + 0.4; blip(t1, 84, .1, .06); blip(t1 + 2.0, 88, .3, .08); blip(t1 + 4.0, 84, .3, .08)
    mix = (song * 0.8 + fx)[:int(TOTAL * music.SR)]
    with wave.open(f"{OUT}/ch02.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/ch02_video.mp4", "-i", f"{OUT}/ch02.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{OUT}/ch02_gamble.tmp.mp4"], check=True)
    os.replace(f"{OUT}/ch02_gamble.tmp.mp4", f"{OUT}/ch02_gamble.mp4"); print("done", TOTAL)
