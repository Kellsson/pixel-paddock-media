"""Pixel Paddock Q3 OVERLAY: the fastest Q3 lap of each of the top-10 qualifiers, all driven at once on the top-view
track (tile world from the track database) - a 10-car ghost overlay.

Accuracy: lap and sector times are official (OpenF1 laps = FIA timing, cross-checked with Jolpica Q3 times, ms).
Positions come from OpenF1 location (~4 Hz). Each car's distance-over-time curve is projected onto the master centre
line (continuity-constrained) and pinned to its official sector splits, so every car crosses each sector line and the
finish line at exactly its official time. The live gaps in the tower are measured at the leading car's position.
All cars run on the centre line, so the ten laps lie exactly on top of each other (ghost overlay).
OpenF1 data is CC BY-NC-SA: raw data stays local (/home/claude/data/<key>).

Usage: python3 q3_overlay.py <config> still|video [out_dir]      configs: gbr26
"""
import os, sys, json, math, subprocess, datetime as dt
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as g1
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import topview as TV
from topview import World, draw_car, text, text_w, panel, B

ROOT = os.path.join(HERE, "..", "..")
CONFIGS = {
    "gbr26": dict(track="silverstone", data="/home/claude/data/gbr26q", name="SILVERSTONE 2026", sub="BRITISH GP"),
}
KEY = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in CONFIGS else "gbr26"
CFG = CONFIGS[KEY]
MODE = sys.argv[2] if len(sys.argv) > 2 else "still"
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "out_topview")
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
TV.W, TV.H = W, H                                   # portrait frames (Shorts / Reels)
TEAMMAP = {"Red Bull Racing": "Red Bull", "Haas F1 Team": "Haas"}
SEC = [(168, 85, 247), (57, 255, 20), (250, 204, 21)]          # brand sector colours S1 S2 S3
SPEED = 2.0                                                        # video plays the laps at 2x (clock shows real lap time)

# ---------------- world ----------------
TD = os.path.join(ROOT, "tracks", CFG["track"])
TJ = json.load(open(f"{TD}/track.json"))
STYLE = {k: (tuple(v) if isinstance(v, list) and k != "corners" else v) for k, v in TJ.get("render_style", {}).items()}
C0 = np.loadtxt(f"{TD}/centreline.csv", delimiter=",", skiprows=1)[:, 1:3]
print("building world ...", flush=True)
world = World(C0, 0, half=TJ.get("half", 7.0), biome="parking", objects=f"{TD}/objects_osm.json", samples=None, style=STYLE)
C = world.C; n = len(C)
seg = np.hypot(*np.diff(np.vstack([C, C[:1]]), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); LEN = cum[-1]
Tn = np.gradient(C, axis=0); Tn /= np.linalg.norm(Tn, axis=1)[:, None]; Nn = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
HALF = world.half

def at(d):
    """centre point, unit tangent, unit normal at distance d (wraps)"""
    s = d % LEN; i = int(np.searchsorted(cum, s, side="right") - 1) % n; j = (i + 1) % n
    u = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
    p = C[i] * (1 - u) + C[j] * u; t = Tn[i] * (1 - u) + Tn[j] * u; t /= np.linalg.norm(t)
    return p, t, np.array([-t[1], t[0]])

# ---------------- laps ----------------
Q = json.load(open(f"{CFG['data']}/q3_laps.json"))
cars = []
for code, lp in sorted(Q.items(), key=lambda kv: kv[1]["pos"]):
    T0 = dt.datetime.fromisoformat(lp["date_start"])
    loc = json.load(open(f"{CFG['data']}/{code}_location.json"))
    t = np.array([(dt.datetime.fromisoformat(x["date"]) - T0).total_seconds() for x in loc])
    P = np.array([[x["x"], x["y"]] for x in loc], float) * 0.1
    # continuity-constrained projection onto the master line (window of +-90 m around the last match)
    i0 = int(np.argmin(np.hypot(*(C - P[np.argmin(np.abs(t))]).T)))
    idx = []; last = i0
    for p in P:
        win = (last + np.arange(-30, 91)) % n
        k = win[np.argmin(np.hypot(*(C[win] - p).T))]; idx.append(k); last = k
    idx = np.array(idx)
    s = cum[idx]; d = np.concatenate([[s[0]], s[0] + np.cumsum((np.diff(s) + LEN / 2) % LEN - LEN / 2)])
    d -= LEN * round(float(np.interp(0, t, d)) / LEN)
    lat = ((P - C[idx]) * Nn[idx]).sum(1)
    tg = np.arange(t[0], t[-1], 0.05)
    dg = np.maximum.accumulate(g1(np.interp(tg, t, np.maximum.accumulate(d)), 7, mode="nearest"))
    secs = [lp["duration_sector_1"], lp["duration_sector_2"], lp["duration_sector_3"]]
    cars.append(dict(code=code, pos=lp["pos"], lap=lp["lap_duration"], q3=lp["q3"], secs=secs,
                     team=TEAMMAP.get(lp["team"], lp["team"]), col=tuple(int(lp["colour"][k:k + 2], 16) for k in (0, 2, 4)),
                     t_raw=t, d_raw=d, lat_raw=lat, t=tg, d=dg))
    jump = np.max(np.hypot(*np.diff(P, axis=0).T) / np.diff(t)) * 3.6
    print(f"{code}: {len(t)} samples, lap {lp['lap_duration']:.3f}, projected lap {np.interp(lp['lap_duration'], tg, dg) - np.interp(0, tg, dg):.0f} m, max sample speed {jump:.0f} km/h")

# sector lines: where the cars' measured time equals their official split, averaged over all ten cars
cs = lambda c, k: sum(c["secs"][:k])
DSEC = [0.0] + [float(np.mean([np.interp(cs(c, k), c["t"], c["d"]) for c in cars])) for k in (1, 2)] + [LEN]
print("sector lines (m):", [round(x) for x in DSEC], "lap", round(LEN))
for c in cars:
    tm = lambda dd, c=c: np.interp(dd, c["d"], c["t"])
    def Tof(dd, c=c, tm=tm):
        dd = np.asarray(dd, float); out = tm(dd) - tm(0.0)                # before the line: shifted, so t = 0 exactly at d = 0
        for k in range(3):
            a, b = DSEC[k], DSEC[k + 1]; m = (dd >= a) & ((dd < b) if k < 2 else np.ones_like(dd, bool))
            ta, tb = tm(a), tm(b); oa, ob = cs(c, k), cs(c, k + 1)
            out[m] = oa + (tm(dd[m]) - ta) * (ob - oa) / max(1e-6, tb - ta)
        return out
    dd = np.linspace(-150, LEN + 150, 8000); c["dgrid"] = dd; c["Tgrid"] = np.maximum.accumulate(Tof(dd))
    # ghost overlay: every car on the centre line (Marius 8 Dec), so the laps lie exactly on top of each other
    c["lat"] = np.zeros_like(dd)

def dist(c, t): return float(np.interp(t, c["Tgrid"], c["dgrid"]))
def pose(c, t):
    d = dist(c, t); p, tg_, nn = at(d); l = float(np.interp(d, c["dgrid"], c["lat"]))
    return p + nn * l, math.degrees(math.atan2(tg_[1], tg_[0])), d
def gap(c, t, lead):
    """seconds behind the leading car, measured where the leader is now; after the line: official difference"""
    if t >= c["lap"]: return c["lap"] - cars[0]["lap"]
    dl = dist(lead, t)
    return float(np.interp(dl, c["dgrid"], c["Tgrid"])) - t

# ---------------- HUD ----------------
def fmt(x):
    m = int(x // 60); return f"{m}:{x - 60 * m:06.3f}" if m else f"{x:.3f}"

def hud(im, t, full=False):
    lead = max(cars, key=lambda c: dist(c, t))
    # order = by the shown time gap (finished cars first, by official lap time), so order and gaps always agree
    fin = sorted([c for c in cars if t >= c["lap"]], key=lambda c: c["lap"])
    run = sorted([c for c in cars if t < c["lap"]], key=lambda c: 0.0 if c is lead else gap(c, t, lead))
    order = fin + run
    text(im, W // 2, H - 70, "DATA: OPENF1 / FIA TIMING   MAP: (C) OPENSTREETMAP", 2, B["mute"], "silk", anchor="c", shadow=(10, 9, 8))
    # title
    panel(im, 40, 40, 1000, 150)
    text(im, 70, 66, "F1 Q3 OVERLAY", 5, B["acc"], shadow=None)
    if SPEED != 1:                                                     # playback speed badge
        bw_ = text_w(f"{SPEED:g}X", 4) + 30; im.paste(Image.new("RGB", (bw_, 60), B["acc"]), (1010 - bw_, 62))
        text(im, 1010 - bw_ // 2, 74, f"{SPEED:g}X", 4, B["paper"], anchor="c", shadow=None)
    text(im, 70, 132, f"{CFG['name']}  -  TOP 10, BEST Q3 LAPS", 3, B["ink"], "silk", shadow=None)
    # sector strip + lap clock of the pole lap (on its own dark band so nothing from the map shows through)
    y0 = 214; pole = cars[0]; tt = min(max(t, 0), pole["lap"])
    panel(im, 28, y0 - 12, 1024, 70, alpha=235)
    sk = 0 if dist(lead, t) < DSEC[1] else 1 if dist(lead, t) < DSEC[2] else 2
    for k in range(3):
        on = k == sk and t < max(c["lap"] for c in cars)
        col = SEC[k] if on else B["rule"]
        im.paste(Image.new("RGB", (150, 44), col), (40 + k * 162, y0))
        text(im, 40 + k * 162 + 75, y0 + 12, f"S{k + 1}", 3, B["paper"] if on else B["mute"], "silk", anchor="c", shadow=None)
    panel(im, 540, y0 - 6, 500, 56)
    text(im, 560, y0 + 10, "POLE LAP", 3, B["mute"], "silk", shadow=None)
    text(im, 1020, y0 + 6, fmt(tt), 4, B["acc"], anchor="r", shadow=None)
    # tower: top 3 only (keeps the map free)
    x0, yt, rh = 40, 290, 56
    if full:                                                           # freeze: official Q3 gaps for all ten
        rh = 46; panel(im, x0, yt, 520, 24 + rh * 10)
        for i, c in enumerate(cars):
            y = yt + 14 + i * rh
            im.paste(Image.new("RGB", (10, 34), c["col"]), (x0 + 16, y))
            text(im, x0 + 40, y + 2, f"{i + 1:>2}", 3, B["acc"] if i == 0 else B["mute"], shadow=None)
            text(im, x0 + 120, y + 2, c["code"], 3, B["ink"], shadow=None)
            text(im, x0 + 500, y + 6, fmt(c["lap"]) if i == 0 else f"+{c['lap'] - cars[0]['lap']:.3f}", 3, B["acc"] if i == 0 else B["ink"], "silk", anchor="r", shadow=None)
        return
    panel(im, x0, yt, 520, 24 + rh * 3)
    rows = order if t > 0.3 else cars
    for i, c in enumerate(rows[:3]):
        y = yt + 16 + i * rh; done = t >= c["lap"]
        im.paste(Image.new("RGB", (10, 40), c["col"]), (x0 + 16, y))
        text(im, x0 + 40, y + 4, f"{i + 1}", 4, B["acc"] if i == 0 else B["mute"], shadow=None)
        text(im, x0 + 96, y + 4, c["code"], 4, B["ink"], shadow=None)
        if t <= 0.3: txt, col = c["q3"], B["mute"]
        elif done: txt, col = (fmt(c["lap"]) if i == 0 else f"+{c['lap'] - rows[0]['lap']:.3f}"), (B["acc"] if i == 0 else B["ink"])
        elif c is lead: txt, col = "LEADS", B["acc"]
        else: txt, col = f"+{max(0.0, gap(c, t, lead)):.3f}", B["mute"]
        text(im, x0 + 500, y + 8, txt, 3, col, "silk", anchor="r", shadow=None)

def label(im, x, y, c, below=False, extra=None):
    s_ = c["code"] + (" " + extra if extra else ""); w = text_w(s_, 2, "silk") + 14; yy = y + 28 if below else y - 58
    panel(im, int(x - w / 2), int(yy), w, 30, edge=c["col"], alpha=235)
    text(im, x, yy + 6, s_, 2, B["acc"] if extra == "POLE" else B["ink"], "silk", anchor="c", shadow=None)

# ---------------- camera + render ----------------
FREE = (520, H - 110)                                              # screen rows free of HUD
def cam_target(t, group=5, area=FREE):
    """frame the leading `group` cars (default top 5 on the road) inside the free screen area"""
    tt = max(t, 0.0); cs = sorted(cars, key=lambda c: -dist(c, tt))[:group]
    ps = np.array([pose(c, tt)[0] for c in cs])
    lo, hi = ps.min(0), ps.max(0); ext = hi - lo
    ctr = 0.6 * ps[0] + 0.4 * (lo + hi) / 2 if group < len(cars) else (lo + hi) / 2   # lean towards the leader (ps[0])
    fh = area[1] - area[0]
    zoom = float(np.clip(min((W - 260) / (6.0 * max(ext[0], 1)), (fh - 260) / (6.0 * max(ext[1], 1))), 0.6, 3.5))   # close on the top 5
    dy = ((area[0] + area[1]) / 2 - H / 2) / (6.0 * zoom)
    return ctr + np.array([0.0, dy]), zoom

def keep_in_view(cam, zoom, p, area=FREE, mx=260, my=330):
    """shift the camera so world point p (the leader) is safely inside the free area"""
    k = 6.0 * zoom; sx = W / 2 + (p[0] - cam[0]) * k; sy = H / 2 - (p[1] - cam[1]) * k
    dx = min(0, sx - mx) + max(0, sx - (W - mx)); dyp = min(0, sy - (area[0] + my)) + max(0, sy - (area[1] - my))
    return cam + np.array([dx / k, -dyp / k])

# mini map: the whole track, half transparent, bottom right; a dot per car in team colour, leader in neon with a ring
MM = 300; MMX, MMY = W - MM - 40, H - MM - 150
def _mm_setup():
    from PIL import ImageDraw
    lo, hi = C.min(0), C.max(0); sc = (MM - 40) / max(hi - lo); off = (MM - (hi - lo) * sc) / 2
    f = lambda p: (off[0] + (p[..., 0] - lo[0]) * sc, MM - off[1] - (p[..., 1] - lo[1]) * sc)
    ov = Image.new("RGBA", (MM, MM), B["paper"] + (130,)); d = ImageDraw.Draw(ov)
    x, y = f(C); pts = list(zip(x.tolist() + x[:1].tolist(), y.tolist() + y[:1].tolist()))
    d.line(pts, fill=B["rule"] + (230,), width=11); d.line(pts, fill=B["ink"] + (200,), width=5)
    sx, sy = f(C[0]); d.rectangle([sx - 3, sy - 9, sx + 3, sy + 9], fill=B["acc"] + (255,))
    return ov, f
MM_OV, MM_F = None, None
def minimap(im, t):
    global MM_OV, MM_F
    if MM_OV is None: MM_OV, MM_F = _mm_setup()
    from PIL import ImageDraw
    im.paste(MM_OV, (MMX, MMY), MM_OV); d = ImageDraw.Draw(im)
    lead = max(cars, key=lambda c: dist(c, t))
    for c in reversed(cars):
        x, y = MM_F(pose(c, t)[0]); x += MMX; y += MMY
        if c is lead: continue
        d.rectangle([x - 5, y - 5, x + 5, y + 5], fill=c["col"], outline=B["paper"])
    x, y = MM_F(pose(lead, t)[0]); x += MMX; y += MMY
    d.rectangle([x - 11, y - 11, x + 11, y + 11], outline=B["acc"], width=3); d.rectangle([x - 6, y - 6, x + 6, y + 6], fill=lead["col"], outline=B["paper"])

def render(t, cam, zoom, frozen=False):
    im, org = world.frame(cam[0], cam[1], zoom)
    k = max(2, int(round(2 * zoom)))
    tt = max(t, 0.0)
    for c in reversed(cars):                                         # pole car on top
        p, hd, d = pose(c, tt); x, y = world.screen(p, org)
        if -80 < x < W + 80 and -80 < y < H + 80: draw_car(im, c["team"], x, y, hd, k=k)
    for i, c in enumerate(sorted(cars, key=lambda c: -dist(c, tt))):     # alternate above / below along the queue
        p, hd, d = pose(c, tt); x, y = world.screen(p, org)
        ex = None if not frozen else ("POLE" if c is cars[0] else f"+{c['lap'] - cars[0]['lap']:.3f}")
        if 0 < x < W and FREE[0] < y < H - 120: label(im, x, y, c, below=i % 2 == 1, extra=ex)
    hud(im, tt, full=frozen)
    minimap(im, tt)
    return im

def brand_bg():
    """paper background with the 5x5 speckles of the brand"""
    rng = np.random.default_rng(3); a = np.zeros((H, W, 3), np.uint8); a[:] = B["paper"]
    sp = rng.random((H // 5, W // 5)) < 0.18
    a[np.repeat(np.repeat(sp, 5, 0), 5, 1)[:H, :W]] = B["speck"]
    return Image.fromarray(a)
BG = None

def ease_bounce(u):
    u = min(max(u, 0.0), 1.0)
    if u < 0.7: return (u / 0.7) ** 2
    v = (u - 0.7) / 0.3; return 1 - 0.18 * math.sin(v * math.pi)

def title_frame(ts, launch=0.0):
    """title page: big catchy title, the ten Q3 cars dropping in one by one, idling, then launching off"""
    global BG
    if BG is None: BG = brand_bg()
    im = BG.copy()
    text(im, W // 2, 150, "F1 Q3", 12, B["acc"], anchor="c")
    text(im, W // 2, 330, "SILVERSTONE", 7, B["ink"], anchor="c")
    text(im, W // 2, 430, "2026", 5, B["mute"], anchor="c")
    w = text_w("WHO'S QUICKEST?", 5) + 70
    im.paste(Image.new("RGB", (w, 100), B["acc"]), (W // 2 - w // 2, 560))
    text(im, W // 2, 588, "WHO'S QUICKEST?", 5, B["paper"], anchor="c", shadow=None)
    k = 8; cols = 5
    for j, c in enumerate(cars):
        r, q = divmod(j, cols); cx = 120 + q * 210; cy = 920 + r * 440
        u = (ts - 0.25 - 0.11 * j) / 0.45
        if u <= 0: continue
        drop = (1 - ease_bounce(u)) * 260
        wob = (round(math.sin(ts * 38 + j * 1.7)) if u >= 1 else 0)            # idling engine: 1-px shake
        go = launch * launch * 1400                                             # launch: accelerate up and away
        spr = TV.car_image(c["team"], k)
        y = int(cy - drop + wob - go)
        sh = Image.new("RGBA", spr.size, (0, 0, 0, 0)); sh.putalpha(spr.split()[3].point(lambda v: 110 if v else 0))
        im.paste(sh, (cx - spr.width // 2 + 8, y - spr.height // 2 + 10), sh)
        im.paste(spr, (cx - spr.width // 2, y - spr.height // 2), spr)
        if u >= 1 and launch == 0 and int(ts * 6 + j) % 9 == 0:              # little exhaust puff
            im.paste(Image.new("RGB", (8, 8), B["mute"]), (cx - 4, y + spr.height // 2 + 6))
        if launch < 0.5:
            yl = cy + 130
            im.paste(Image.new("RGB", (150, 8), c["col"]), (cx - 75, yl))
            text(im, cx, yl + 24, f"P{c['pos']}", 3, B["acc"] if c["pos"] == 1 else B["mute"], anchor="c", shadow=None)
            text(im, cx, yl + 66, c["code"], 4, B["ink"], anchor="c", shadow=None)
    text(im, W // 2, 1720, "TOP 10 - BEST Q3 LAPS - ALL AT ONCE", 3, B["mute"], "silk", anchor="c", shadow=None)
    text(im, W // 2, 1780, f"{SPEED:g}X SPEED", 3, B["acc"], "silk", anchor="c", shadow=None)
    return im

def pixel_dissolve(a, b, u, blk=40, seed=11):
    """reveal image b over a in random pixel blocks (0..1)"""
    rng = np.random.default_rng(seed); order = rng.random((H // blk + 1, W // blk + 1))
    m = np.repeat(np.repeat(order < u, blk, 0), blk, 1)[:H, :W]
    A_ = np.array(a); A_[m] = np.array(b)[m]; return Image.fromarray(A_)

def end_card(im):
    panel(im, 90, 520, 900, 900, edge=B["acc"], alpha=245)
    text(im, W // 2, 560, "Q3 RESULT", 4, B["acc"], anchor="c", shadow=None)
    text(im, W // 2, 616, CFG["sub"] + " 2026 - OFFICIAL TIMES", 2, B["mute"], "silk", anchor="c", shadow=None)
    for i, c in enumerate(cars):
        y = 690 + i * 68
        im.paste(Image.new("RGB", (10, 44), c["col"]), (140, y))
        text(im, 170, y + 6, f"{c['pos']:>2}", 4, B["acc"] if i == 0 else B["mute"], shadow=None)
        text(im, 270, y + 6, c["code"], 4, B["ink"], shadow=None)
        text(im, 940, y + 6, fmt(c["lap"]) if i == 0 else f"+{c['lap'] - cars[0]['lap']:.3f}", 4, B["acc"] if i == 0 else B["ink"], anchor="r", shadow=None)

if __name__ == "__main__":
    if MODE == "still":
        title_frame(3.0).save(f"{OUT}/{KEY}_q3_title.png")
        cam, z = cam_target(0.0); render(0.0, cam, z).save(f"{OUT}/{KEY}_q3_start.png")
        for c in cars: print(c["code"], "d at t=0:", round(dist(c, 0.0), 2), "m")
        for t in (20.0, 45.0, 70.0):
            cam, z = cam_target(t); cam = keep_in_view(cam, z, pose(max(cars, key=lambda c: dist(c, t)), t)[0])
            render(t, cam, z).save(f"{OUT}/{KEY}_q3_{t:05.1f}.png"); print("still", t)
        TP = cars[0]["lap"]; cam, z = cam_target(TP, 10); render(TP, cam, z, frozen=True).save(f"{OUT}/{KEY}_q3_freeze.png")
    else:
        fps = 30; TP = cars[0]["lap"]                               # stop the clock when the pole car reaches the line
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", f"{OUT}/{KEY}_q3_overlay.mp4"], stdin=subprocess.PIPE)
        cam, z = cam_target(0.0); z = min(z, 1.8)
        first = render(0.0, cam, z)
        TT, TL, TD_ = 3.6, 0.5, 0.5
        for i in range(int(TT * fps)): ff.stdin.write(title_frame(i / fps).tobytes())
        for i in range(int(TL * fps)): ff.stdin.write(title_frame(TT, launch=i / (TL * fps)).tobytes())
        blank = title_frame(TT, launch=1.0)
        for i in range(int(TD_ * fps)): ff.stdin.write(pixel_dissolve(blank, first, (i + 1) / (TD_ * fps)).tobytes())
        INTRO = TT + TL + TD_
        nfr = int(TP / SPEED * fps) + 1
        for i in range(nfr):
            t = min(i / fps * SPEED, TP); tgt, zt = cam_target(t)
            cam = cam + (tgt - cam) * 0.25; z = z + (zt - z) * 0.08
            cam = keep_in_view(cam, z, pose(max(cars, key=lambda c: dist(c, t)), t)[0])
            ff.stdin.write(render(t, cam, z).tobytes())
            if i % 300 == 0: print(f"{t:.0f}s", flush=True)
        FREEZE = 3.5                                                     # frozen at the line: real gaps on the road
        tgt, zt = cam_target(TP, 10)
        for i in range(int(FREEZE * fps)):
            u = min(1.0, i / 20); cam = cam + (tgt - cam) * 0.18; z = z + (zt - z) * 0.18
            ff.stdin.write(render(TP, cam, z, frozen=True).tobytes())
        last = render(TP, cam, z, frozen=True)
        for i in range(int(4.5 * fps)):
            im = last.copy(); end_card(im); ff.stdin.write(im.tobytes())
        ff.stdin.close(); ff.wait()
        # chiptune soundtrack (music.py): intro on the line, race, tension in the last sector, finish, result card
        import music, wave
        total = INTRO + TP / SPEED + FREEZE + 4.5; lead_s3 = INTRO + float(np.interp(DSEC[2], cars[0]["dgrid"], cars[0]["Tgrid"])) / SPEED
        song = music.song(total + 1, [(0, "title"), (INTRO, "race"), (lead_s3, "tension"), (INTRO + TP / SPEED - 4, "finish"), (INTRO + TP / SPEED, "podium")])
        n = int(total * music.SR); fade = np.ones(n); fade[-int(1.5 * music.SR):] = np.linspace(1, 0, int(1.5 * music.SR))
        mixd = np.clip(song[:n] * fade, -1, 1)
        wav = f"{OUT}/{KEY}_q3_music.wav"
        with wave.open(wav, "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(music.SR); w_.writeframes((mixd * 32767 * .9).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/{KEY}_q3_overlay.mp4", "-i", wav, "-c:v", "copy", "-af", "volume=7dB,alimiter=limit=0.95", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", f"{OUT}/{KEY}_q3_overlay_music.mp4"], check=True)
        print("video", f"{OUT}/{KEY}_q3_overlay_music.mp4")
