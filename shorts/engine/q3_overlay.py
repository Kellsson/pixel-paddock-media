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
        dd = np.asarray(dd, float); out = tm(dd).copy()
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

def hud(im, t):
    lead = max(cars, key=lambda c: dist(c, t))
    # order = by the shown time gap (finished cars first, by official lap time), so order and gaps always agree
    fin = sorted([c for c in cars if t >= c["lap"]], key=lambda c: c["lap"])
    run = sorted([c for c in cars if t < c["lap"]], key=lambda c: 0.0 if c is lead else gap(c, t, lead))
    order = fin + run
    # title
    panel(im, 40, 40, 1000, 150)
    text(im, 70, 66, "F1 Q3 OVERLAY", 5, B["acc"], shadow=None)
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
    # footer
    text(im, W // 2, H - 70, "DATA: OPENF1 / FIA TIMING   MAP: (C) OPENSTREETMAP", 2, B["mute"], "silk", anchor="c", shadow=(10, 9, 8))

def label(im, x, y, c, below=False):
    w = text_w(c["code"], 2, "silk") + 14; yy = y + 28 if below else y - 58
    panel(im, int(x - w / 2), int(yy), w, 30, edge=c["col"], alpha=235)
    text(im, x, yy + 6, c["code"], 2, B["ink"], "silk", anchor="c", shadow=None)

# ---------------- camera + render ----------------
FREE = (520, H - 110)                                              # screen rows free of HUD
def cam_target(t):
    """frame every car (leader to last) inside the free area below the HUD"""
    ps = np.array([pose(c, max(t, 0.0))[0] for c in cars])
    lo, hi = ps.min(0), ps.max(0); ctr = (lo + hi) / 2; ext = hi - lo
    fh = FREE[1] - FREE[0]
    zoom = float(np.clip(min((W - 180) / (6.0 * max(ext[0], 1) + 1e-6), (fh - 160) / (6.0 * max(ext[1], 1) + 1e-6), 2.2), 0.6, 2.2))
    zoom = min(zoom, 2.2)
    dy = ((FREE[0] + FREE[1]) / 2 - H / 2) / (6.0 * zoom)           # pack centred in the free area
    return ctr + np.array([0.0, dy]), zoom

def render(t, cam, zoom):
    im, org = world.frame(cam[0], cam[1], zoom)
    k = max(2, int(round(2 * zoom)))
    tt = max(t, 0.0)
    for c in reversed(cars):                                         # pole car on top
        p, hd, d = pose(c, tt); x, y = world.screen(p, org)
        if -80 < x < W + 80 and -80 < y < H + 80: draw_car(im, c["team"], x, y, hd, k=k)
    for i, c in enumerate(sorted(cars, key=lambda c: -dist(c, tt))):     # alternate above / below along the queue
        p, hd, d = pose(c, tt); x, y = world.screen(p, org)
        if 0 < x < W and FREE[0] < y < H - 120: label(im, x, y, c, below=i % 2 == 1)
    hud(im, tt)
    return im

def intro_card(im, u):
    panel(im, 90, 640, 900, 420, edge=B["acc"], alpha=int(245 * u))
    if u < 1: return
    text(im, W // 2, 690, "10 LAPS. 1 TRACK.", 4, B["acc"], anchor="c", shadow=None)
    for k, ln in enumerate(["THE BEST Q3 LAP OF EACH TOP-10", "DRIVER - ALL STARTING TOGETHER", "AT THE TIMING LINE", "", "REAL TIME  1:1"]):
        text(im, W // 2, 770 + k * 52, ln, 3, B["acc"] if ln.startswith("REAL") else B["ink"], "silk", anchor="c", shadow=None)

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
        for t in (0.0, 20.0, 45.0, 70.0, 88.4):
            cam, z = cam_target(t); render(t, cam, z).save(f"{OUT}/{KEY}_q3_{t:05.1f}.png"); print("still", t)
    else:
        fps = 30; TEND = max(c["lap"] for c in cars) + 0.6
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", f"{OUT}/{KEY}_q3_overlay.mp4"], stdin=subprocess.PIPE)
        cam, z = cam_target(0.0); z = min(z, 1.6)
        base = render(0.0, cam, z)
        for i in range(int(3.0 * fps)):                               # hold on the line: intro card (real time 1:1)
            im = base.copy(); intro_card(im, min(1, i / 8) if i < int(2.6 * fps) else 0); ff.stdin.write(im.tobytes())
        for i in range(int(TEND * fps)):
            t = i / fps; tgt, zt = cam_target(t)
            cam = cam + (tgt - cam) * 0.12; z = z + (zt - z) * 0.04
            ff.stdin.write(render(t, cam, z).tobytes())
            if i % 300 == 0: print(f"{t:.0f}s", flush=True)
        last = render(TEND, cam, z)
        for i in range(int(4.5 * fps)):
            im = last.copy(); end_card(im); ff.stdin.write(im.tobytes())
        ff.stdin.close(); ff.wait()
        # chiptune soundtrack (music.py): intro on the line, race, tension in the last sector, finish, result card
        import music, wave
        total = 3.0 + TEND + 4.5; lead_s3 = 3.0 + float(np.interp(DSEC[2], cars[0]["dgrid"], cars[0]["Tgrid"]))
        song = music.song(total + 1, [(0, "title"), (3.0, "race"), (lead_s3, "tension"), (3.0 + cars[0]["lap"] - 6, "finish"), (3.0 + TEND, "podium")])
        n = int(total * music.SR); fade = np.ones(n); fade[-int(1.5 * music.SR):] = np.linspace(1, 0, int(1.5 * music.SR))
        mixd = np.clip(song[:n] * fade, -1, 1)
        wav = f"{OUT}/{KEY}_q3_music.wav"
        with wave.open(wav, "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(music.SR); w_.writeframes((mixd * 32767 * .9).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/{KEY}_q3_overlay.mp4", "-i", wav, "-c:v", "copy", "-af", "volume=7dB,alimiter=limit=0.95", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", f"{OUT}/{KEY}_q3_overlay_music.mp4"], check=True)
        print("video", f"{OUT}/{KEY}_q3_overlay_music.mp4")
