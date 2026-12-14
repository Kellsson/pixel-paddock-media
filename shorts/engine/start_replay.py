"""Top-view START REPLAY from OpenF1 location data (long-form + Shorts), GTA-2-like world from topview.py.
Race time t = seconds after lap-1 date_start. Data per race stays local (OpenF1 is CC BY-NC-SA): /home/claude/data/<key>,
fetched with longform/2026_ferrari_review/analysis/fetch_start.py <session_key> <dir>.
Every race config lists its grid (official classification, Jolpica) and the official timing checkpoints
(OpenF1 /position) the replay order is checked against (CHECK lines). Races whose location data glitch at the start
(e.g. Australia 2026: Leclerc's trace lags, then jumps at 340+ km/h) are not used.
Usage: python3 start_replay.py <race> still|video [out_dir]   races: mia26"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as ndi_g
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from topview import *

RACES = {
    "mia26": dict(dir="/home/claude/data/mia26", name="MIAMI 2026", ref="LEC", pole="ANT",
                  grid="ANT VER LEC NOR RUS HAM PIA COL GAS HUL LAW BEA SAI OCO ALB LIN ALO STR BOT PER BOR HAD".split(),
                  # official timing (OpenF1 /position): t -> expected order of the listed drivers
                  check=[(6.5, ["LEC", "VER", "ANT"]), (14.0, ["LEC", "VER", "ANT"]), (20.5, ["LEC", "ANT", "NOR", "PIA"])],
                  lap1=[("LEC", 1), ("HAM", 6)], T1=(-6.0, 26.0), biome="parking", pit_real=False,
                  objects=os.path.join(HERE, "..", "..", "tracks", "miami", "objects_osm.json"), half=7.0,
                  trackdb=os.path.join(HERE, "..", "..", "tracks", "miami"),
                  style=dict(limit_line=(200, 236, 242), verge=(74, 74, 82), wall=(204, 204, 204), kerb_a=(232, 120, 46), kerb_b=(240, 240, 236), tecpro=True)),
    # British GP 2026 (session 11326), long-form cold open: both Ferraris past the pole-sitter by 11.3 s (official timing)
    "gbr26": dict(dir="/home/claude/data/gbr26", name="BRITISH GP 2026", ref="LEC", pole="ANT",
                  grid="ANT LEC HAM RUS HAD NOR VER PIA LIN LAW BOR HUL BEA SAI GAS ALB OCO BOT COL PER ALO STR".split(),
                  check=[(11.0, ["LEC", "ANT"]), (11.5, ["LEC", "HAM", "ANT"]), (20.0, ["LEC", "HAM", "ANT"])],
                  lap1=[("LEC", 1), ("HAM", 2)], T1=(-6.0, 12.0), biome="parking", pit_real=False,
                  objects=os.path.join(HERE, "..", "..", "tracks", "silverstone", "objects_osm.json"),
                  trackdb=os.path.join(HERE, "..", "..", "tracks", "silverstone"), flag=True,
                  smooth="/home/claude/data/gbr26/car_data_start70.json"),
    # Mexico City GP 2026 (R19): Leclerc P3 -> P2 (13.2 s) -> P1 (33.2 s), official timing
    "mex26": dict(dir="/home/claude/data/mex26", name="MEXICO CITY GP 2026", ref="HAM", pole="HAM",
                  grid="HAM RUS LEC ANT VER NOR HAD LIN GAS HUL COL PIA BOR BEA SAI ALB ALO HIR STR PER BOT LAW".split(),
                  check=[(14.0, ["HAM", "LEC", "ANT", "RUS"]), (34.0, ["LEC", "HAM", "VER"]), (40.0, ["LEC", "HAM", "VER", "ANT"])],
                  lap1=[("LEC", 1)], T1=(-3.0, 40.0), biome="parking", pit_real=False,
                  objects=os.path.join(HERE, "..", "..", "tracks", "mexico", "objects_osm.json"),
                  trackdb=os.path.join(HERE, "..", "..", "tracks", "mexico"), flag=True, smooth="/home/claude/data/mex26/car_data_start70.json"),
    # Brazilian GP 2026 (R20): Hamilton P20 -> P9 in 43 s (official timing)
    "bra26": dict(dir="/home/claude/data/bra26", name="BRAZILIAN GP 2026", ref="NOR", pole="NOR",
                  grid="NOR ANT LAW HUL HAD BEA RUS ALO ALB PIA CAM SAI COL LEC GAS STR BOT LIN BOR HAM VER PER".split(),
                  check=[(30.0, ["SAI", "HAM", "ALO"]), (45.0, ["PIA", "HAM", "BEA"])],
                  lap1=[("HAM", 9)], T1=(-3.0, 46.0), biome="parking", pit_real=False,
                  objects=os.path.join(HERE, "..", "..", "tracks", "interlagos", "objects_osm.json"),
                  trackdb=os.path.join(HERE, "..", "..", "tracks", "interlagos"), flag=True, smooth="/home/claude/data/bra26/car_data_start70.json"),
}
for _k, _c in RACES.items():          # track database style (+ the flag background for the long-form) from track.json
    if _c.get("trackdb") and "style" not in _c:
        _tj = json.load(open(os.path.join(_c["trackdb"], "track.json")))
        _st = dict(_tj["render_style"]); _st.update(_tj.get("render_style_flag", {}) if _c.get("flag") else {})
        _c["style"] = {k: (tuple(v) if isinstance(v, list) and k not in ("corners", "brake_boards", "runoff_osm") else v) for k, v in _st.items()}
        _c.setdefault("half", _tj.get("half", 7.0))
KEY = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in RACES else "mia26"
CFG = RACES[KEY]
DATA = CFG["dir"]
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "out_topview")
os.makedirs(OUT, exist_ok=True)
TEAM = {"Red Bull Racing": "Red Bull", "Haas F1 Team": "Haas"}
GRID = {c: i + 1 for i, c in enumerate(CFG["grid"])}
FOCUS = ("LEC", "HAM")

drv = {d["driver_number"]: d for d in json.load(open(f"{DATA}/drivers.json"))}
code = {n: d["name_acronym"] for n, d in drv.items()}
team = {d["name_acronym"]: TEAM.get(d["team_name"], d["team_name"]) for d in drv.values()}
LOC = np.load(f"{DATA}/loc.npz")
num = {v: k for k, v in code.items()}

# ---- centre line: lap 2 of eight cars, binned along Leclerc's lap 2, smoothed
def seg(n, a, b):
    t, p = LOC[f"t{n}"], LOC[f"p{n}"] * 0.1; m = (t >= a) & (t < b) & (np.abs(p).sum(1) > 0); return p[m]
import datetime as dt
T0 = dt.datetime.fromisoformat(open(f"{DATA}/T0.txt").read().strip())
LAPS = json.load(open(f"{DATA}/laps.json"))
def lap_t(c, k):
    for x in LAPS:
        if x["driver_number"] == num[c] and x["lap_number"] == k and x["date_start"]: return (dt.datetime.fromisoformat(x["date_start"]) - T0).total_seconds()
ref = seg(num[CFG["ref"]], lap_t(CFG["ref"], 2), lap_t(CFG["ref"], 3) or 200)
cs = np.vstack([ref, ref[:1]]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(cs, axis=0).T))])
spl = CubicSpline(d, cs, bc_type="periodic"); R0 = spl(np.arange(0, d[-1], 2.0))
pts = np.vstack([seg(num[c], lap_t(c, 2) + 2, 199) for c in CFG["grid"][:10] if lap_t(c, 2)])
tree = cKDTree(R0); _dist, idx = tree.query(pts)
pts, idx = pts[_dist < 5], idx[_dist < 5]                # drop pit-lane / off-line samples
acc = np.zeros_like(R0); cnt = np.zeros(len(R0))
np.add.at(acc, idx, pts); np.add.at(cnt, idx, 1)
ok = cnt > 0; acc[ok] /= cnt[ok][:, None]; acc[~ok] = R0[~ok]
centre = acc

# start line: 4 m ahead of the pole car at t = -2
def pos_at(n, t):
    tt, p = LOC[f"t{n}"], LOC[f"p{n}"] * 0.1; i = np.searchsorted(tt, t); return p[min(i, len(p) - 1)]
# the pole car's grid slot: nearest centre point whose direction matches its launch (avoids parallel sections)
_pa, _pb = pos_at(num[CFG["pole"]], -2), pos_at(num[CFG["pole"]], 5)
_tg = np.gradient(centre, axis=0); _tg /= np.linalg.norm(_tg, axis=1)[:, None]
_dirok = (_tg @ ((_pb - _pa) / np.linalg.norm(_pb - _pa))) > 0.8
_dd = np.hypot(*(centre - _pa).T); _dd[~_dirok] = 1e9; ipole = int(np.argmin(_dd))
step = np.hypot(*np.diff(np.vstack([centre, centre[:1]]), axis=0).T); cum = np.concatenate([[0], np.cumsum(step)])
start_s = cum[ipole] + 4
# pit lane from any car that drives it during the start window (e.g. a pit-lane starter)
_ctree = cKDTree(centre); _pp = []
for _n in num.values():                       # longest continuous run of one car away from the racing line
    _t, _p = LOC[f"t{_n}"], LOC[f"p{_n}"] * 0.1; _m = (_t > -1) & (_t < 60) & (np.abs(_p).sum(1) > 0)
    _q = _p[_m]; _d, _ = _ctree.query(_q); _off = (_d > 9) & (_d < 45)
    best, cur = (0, 0), None
    for _i, _o in enumerate(list(_off) + [False]):
        if _o and cur is None: cur = _i
        if not _o and cur is not None:
            if _i - cur > best[1] - best[0]: best = (cur, _i)
            cur = None
    if best[1] - best[0] > len(_pp): _pp = _q[best[0]:best[1]]
_samples = np.vstack([LOC[f"p{n}"][(LOC[f"t{n}"] > -3) & (np.abs(LOC[f"p{n}"]).sum(1) > 0)] * 0.1 for n in num.values()])
DB = CFG.get("trackdb")
if DB:   # track database: draw the real track centre line, project cars via the OpenF1 data line (same s steps)
    TRACK = np.loadtxt(f"{DB}/centreline.csv", delimiter=",", skiprows=1)[:, 1:3]
    DATAL = np.loadtxt(f"{DB}/dataline.csv", delimiter=",", skiprows=1)[:, 1:3]
world = World(TRACK if DB else centre, 0 if DB else (_pa, (_pb - _pa) / np.linalg.norm(_pb - _pa), 4), half=CFG.get("half", 6.5), pit=CFG.get("pit", (-330, 220)), lake=CFG.get("lake", False), pit_path=np.array(_pp) if (len(_pp) > 20 and CFG.get("pit_real", True)) else None, biome=CFG.get("biome", "park"), landcover=CFG.get("landcover"), objects=CFG.get("objects"), samples=None, style=CFG.get("style"))
WT = cKDTree(world.C)
if DB:   # data line s -> master s: continuity-constrained projection (corners stay on corners), smoothed and monotone
    _NC, _NW = len(DATAL), len(world.C); _ms = np.zeros(_NC); _cur = int(np.argmin(np.hypot(*(world.C - DATAL[0]).T)))
    if _cur > _NW / 2: _cur -= _NW
    for _i in range(_NC):
        _cand = np.arange(_cur - 5, _cur + 40); _d = np.hypot(*(world.C[_cand % _NW] - DATAL[_i]).T)
        _cur = int(_cand[np.argmin(_d)]); _ms[_i] = _cur
    # close the lap: the data line and the drawn track differ in length (e.g. Interlagos 4216 vs 4258 m), so spread the closing
    # mismatch evenly over the whole lap, then smooth periodically (no jump / flat step at the line - cars used to jump there)
    _lin = np.arange(_NC) * world.L / _NC
    _ms = _ms + ((_ms[0] + world.L) - _ms[-1] - world.L / _NC) * np.arange(_NC) / _NC
    _ms = np.maximum.accumulate(ndi_g(_ms - _lin, 8.0, mode="wrap") + _lin)
    _msx = np.append(_ms, _ms[0] + world.L)          # closing point: no flat step / jump in the last metre before the data line wraps
    MAP_S = lambda sf: np.interp(sf % _NC, np.arange(_NC + 1), _msx) + np.floor_divide(sf, _NC) * world.L

# ---- car tracks
cars = []; HIDE = {}
for c, g in GRID.items():
    if c not in num: continue
    n = num[c]
    if np.ptp(LOC[f"p{n}"][(LOC[f"t{n}"] > 0) & (LOC[f"t{n}"] < 30)], 0).max() < 500: continue     # did not start (OpenF1 units: dm)
    t, p = LOC[f"t{n}"], LOC[f"p{n}"] * 0.1
    m = np.abs(p).sum(1) > 0; t, p = t[m], p[m]
    t, u = np.unique(t, return_index=True); p = p[u]
    # race distance by a continuity-constrained projection (never jumps to a parallel section)
    LINE = DATAL if DB else world.C
    NC = len(LINE); i0 = np.searchsorted(t, -2)
    near = np.hypot(*(LINE - p[i0]).T); win = np.r_[np.arange(NC - 250, NC), np.arange(0, 30)] % NC
    cur = NC - 250 + int(np.argmin(near[win]))                     # grid: within 250 m behind the line
    s = np.zeros(len(t)); idx = np.zeros(len(t), int)
    for k in list(range(i0, len(t))) + list(range(i0 - 1, -1, -1)):
        if k == i0 - 1: cur = idx[i0]
        cand = np.arange(cur - 40, cur + 160)
        dd = np.hypot(*(LINE[cand % NC] - p[k]).T); cur = int(cand[np.argmin(dd)]); idx[k] = cur
    if DB:
        # (s, lateral) on the data line -> same (s, lateral) on the real track; lateral kept inside the track
        LT = np.gradient(LINE, axis=0); LT /= np.linalg.norm(LT, axis=1)[:, None]; LN = np.stack([-LT[:, 1], LT[:, 0]], 1)
        ii = idx % NC; rel = p - LINE[ii]
        sf = idx + (rel * LT[ii]).sum(1); lat = (rel * LN[ii]).sum(1)
        lim = world.half - 1.3
        hide = np.abs(lat) > world.half + 5                          # pit lane (e.g. a pit-lane start): not on track yet
        lat = ndi_g(np.clip(lat, -lim, lim), 4.0)                     # calm lateral motion, never off track
        sw = MAP_S(sf)
        k0 = np.floor(sw).astype(int) % len(world.C); k1 = (k0 + 1) % len(world.C); f = (sw - np.floor(sw))[:, None]
        base = world.C[k0] * (1 - f) + world.C[k1] * f; nrm = world.Nrm[k0] * (1 - f) + world.Nrm[k1] * f
        p = base + nrm * lat[:, None]
        sp = CubicSpline(t, p)
        s = sf - NC
        HIDE[c] = (t, hide.astype(float))
    else:
        sp = CubicSpline(t, p)
        s = idx - NC                                                 # 0 at the start line, grid negative
    cars.append(dict(code=c, team=team[c], grid=g, sp=sp, t=t, s=s, **({"sf": sf, "lat": lat} if DB else {})))

if DB and CFG.get("smooth"):
    # Smooth start (Marius, 14 Dec): the raw location is ~4 Hz GPS-like noise, so the grid looked irregular and the launch jerky.
    # - grid: official slots, 8 m apart, staggered +-2.2 m, pole slot from the pole-sitter's median position
    # - distance: integral of the car's own telemetry speed (OpenF1 car_data), pulled onto the real (smoothed) location
    #   with a slow correction that ramps in over the first 5 s -> order and gaps stay real, motion is smooth
    # - lateral: grid slot until lights out, then blends into the smoothed real line over 4 s
    from scipy.interpolate import PchipInterpolator
    _cd = json.load(open(CFG["smooth"])); TT = np.arange(-10, 68, 1 / 30); _dt = 1 / 30
    sstep = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    _pole = next(c for c in cars if c["grid"] == 1); _m = (_pole["t"] > -6) & (_pole["t"] < -1)
    S_POLE = float(np.median(_pole["sf"][_m])); SIDE = 1.0 if np.median(_pole["lat"][_m]) >= 0 else -1.0
    for c in cars:
        n = str(num[c["code"]])
        pit_start = c["code"] in HIDE and HIDE[c["code"]][1][np.searchsorted(HIDE[c["code"]][0], -1)] > 0.5
        if n not in _cd or pit_start:          # pit-lane start / no telemetry: no grid slot, just the real line smoothed (was jerky)
            tt_ = TT[(TT >= c["t"][0]) & (TT <= c["t"][-1])]
            sF = ndi_g(np.interp(tt_, c["t"], c["sf"]), 18); latF = ndi_g(np.interp(tt_, c["t"], c["lat"]), 24)
            sw = MAP_S(sF); k0 = np.floor(sw).astype(int) % len(world.C); k1 = (k0 + 1) % len(world.C); f = (sw - np.floor(sw))[:, None]
            P = world.C[k0] * (1 - f) + world.C[k1] * f + (world.Nrm[k0] * (1 - f) + world.Nrm[k1] * f) * latF[:, None]
            c.update(sp=CubicSpline(tt_, P), t=tt_, s=sF - len(DATAL), smooth=True); continue
        a_ = np.array(sorted(((dt.datetime.fromisoformat(x["date"]) - T0).total_seconds(), x["speed"] / 3.6) for x in _cd[n]))
        v = np.clip(PchipInterpolator(a_[:, 0], a_[:, 1], extrapolate=False)(TT), 0, None); v = np.nan_to_num(v)
        sg = S_POLE - 8.0 * (c["grid"] - 1); lg = SIDE * (2.2 if c["grid"] % 2 else -2.2)
        s_int = sg + np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * _dt)]); s_int -= s_int[np.searchsorted(TT, 0)] - sg
        sf_raw = ndi_g(np.interp(TT, c["t"], c["sf"]), 18); corr = ndi_g(sf_raw - s_int, 45)
        sF = s_int + sstep(TT / 5.0) * corr
        latF = lg + sstep(TT / 4.0) * (ndi_g(np.interp(TT, c["t"], c["lat"]), 24) - lg)
        sw = MAP_S(sF); k0 = np.floor(sw).astype(int) % len(world.C); k1 = (k0 + 1) % len(world.C); f = (sw - np.floor(sw))[:, None]
        P = world.C[k0] * (1 - f) + world.C[k1] * f + (world.Nrm[k0] * (1 - f) + world.Nrm[k1] * f) * latF[:, None]
        c.update(sp=CubicSpline(TT, P), t=TT, s=sF - len(DATAL), smooth=True)

def state(car, t):
    """position, heading (deg), speed (km/h), race distance at time t"""
    p = car["sp"](t); v = car["sp"](t, 1); sp = float(np.hypot(*v))
    j = int(MAP_S(np.interp(t, car["t"], car["s"]) + len(DATAL)) if DB else np.interp(t, car["t"], car["s"])) % len(world.C)
    if sp < 3: hd = np.degrees(np.arctan2(world.T[j, 1], world.T[j, 0]))
    else: hd = np.degrees(np.arctan2(v[1], v[0]))
    s = np.interp(t, car["t"], car["s"])
    return p, hd, sp * 3.6, s

POS = {}
for _x in sorted(json.load(open(f"{DATA}/position.json")), key=lambda x: x["date"]):
    _tt = (dt.datetime.fromisoformat(_x["date"]) - T0).total_seconds()
    if code.get(_x["driver_number"]) in GRID: POS.setdefault(code[_x["driver_number"]], []).append((_tt, _x["position"]))
def off_pos(c, t):
    """official position (OpenF1 /position = timing) at race time t; before the first update: grid order"""
    p = None
    for tt, v in POS.get(c, []):
        if tt <= t and tt > -1: p = v
    return p
def order(t):
    """tower order: official timing; cars without an update yet keep their grid order"""
    if t < 0.5: return sorted(cars, key=lambda c: c["grid"])
    return sorted(cars, key=lambda c: (off_pos(c["code"], t) or c["grid"], c["grid"]))      # no update yet = still on its grid position (e.g. the leader)
def on_track(c, t): return not (c["code"] in HIDE and np.interp(t, *HIDE[c["code"]]) > 0.5)     # pit-lane cars (e.g. a pit-lane start) do not count
def track_order(t): return sorted([c for c in cars if on_track(c, t)], key=lambda c: -state(c, t)[3])

# ---- HUD
def lights(im, t):
    """5 red lights before the start (one per second, out at t = 0)"""
    x0, y0 = 760, 36
    panel(im, x0 - 20, y0 - 16, 440, 92)
    for i in range(5):
        on = -5 + i <= t < 0
        for j in range(2):
            col = B["red"] if on else (40, 36, 32)
            im.paste(Image.new("RGB", (28, 28), col), (x0 + i * 84 + j * 34, y0 + 14))
    if 0 <= t < 3: text(im, 960, y0 + 64, "LIGHTS OUT", 3, B["acc"], "silk", anchor="c", shadow=None)

def tower(im, t, n=8):
    o = order(t); x0, y0, rh = 40, 150, 52
    panel(im, x0 - 16, y0 - 64, 300, 64 + rh * n + 8)
    text(im, x0, y0 - 46, "LAP 1 - TIMING" if t >= 0 else "GRID", 3, B["mute"], "silk", shadow=None)
    for i, c in enumerate(o[:n]):
        y = y0 + i * rh; hl = c["code"] in FOCUS
        col = tuple(int(c2[k:k + 2], 16) for c2 in [json.load(open(os.path.join(HERE, "..", "..", "toolkit", "cars", "2026.json")))["teams"][c["team"]]["body"].lstrip("#")] for k in (0, 2, 4))
        im.paste(Image.new("RGB", (8, 36), col), (x0, y + 2))
        text(im, x0 + 24, y + 6, f"{(i + 1) if t >= 0 else c['grid']:>2}", 4, B["acc"] if hl else B["mute"], shadow=None)
        text(im, x0 + 108, y + 6, c["code"], 4, B["ink"] if hl else B["mute"], shadow=None)
        if t >= 0:
            dlt = c["grid"] - (i + 1)
            if dlt: text(im, x0 + 250, y + 10, f"{dlt:+d}", 3, B["acc"] if dlt > 0 else B["red"], "silk", anchor="r", shadow=None)

def title(im):
    panel(im, 1500, 30, 390, 92)
    text(im, 1524, 48, "F1 START REPLAY", 3, B["acc"], shadow=None)
    text(im, 1524, 86, CFG["name"], 3, B["ink"], "silk", shadow=None)

def tag(im, x, y, label, col):
    w = text_w(label, 3, "silk") + 20
    panel(im, int(x - w / 2), int(y - 78), w, 40, edge=col, alpha=245)
    text(im, x, y - 70, label, 3, B["ink"], "silk", anchor="c", shadow=None)

# ---- camera: follows the Ferraris and whoever leads, smoothed
def cam_target(t):
    if t < 0:
        p = np.mean([state(c, -1)[0] for c in cars if c["grid"] <= 8], 0); return p
    follow = CFG.get("follow", "LEC")
    if t > 8: return state([c for c in cars if c["code"] == follow][0], t)[0]
    o = track_order(t); grp = o[:3] + [c for c in cars if c["code"] == follow]
    return np.mean([state(c, t)[0] for c in grp], 0)

def render(t, cam, zoom=1.5):
    im, org = world.frame(cam[0], cam[1], zoom)
    for c in sorted(cars, key=lambda c: c["code"] in FOCUS):
        if t < c["t"][0] or t > c["t"][-1]: continue
        if c["code"] in HIDE and np.interp(t, *HIDE[c["code"]]) > 0.5: continue
        p, hd, kmh, s = state(c, t)
        x, y = world.screen(p, org)
        if -80 < x < W + 80 and -80 < y < H + 80: draw_car(im, c["team"], x, y, hd, k=3)
    o = order(t)
    for c in cars:
        if c["code"] in FOCUS:
            p, hd, kmh, s = state(c, t); x, y = world.screen(p, org)
            if 0 < x < W and 0 < y < H:
                tag(im, x, y, c["code"], B["red"])
    tower(im, t); lights(im, t); title(im)
    return im

def check():
    """compare the replay order with the official timing checkpoints"""
    ok = True
    for t, exp in CFG["check"]:
        got = [c["code"] for c in track_order(t) if c["code"] in exp]
        print("CHECK", t, "official", exp, "replay", got, "OK" if got == exp else "MISMATCH"); ok &= got == exp
    for c, p in CFG["lap1"]:
        lt = lap_t(CFG["grid"][0], 2)
    return ok

if __name__ == "__main__":
    mode = sys.argv[2] if len(sys.argv) > 2 else "still"
    check()
    if mode == "still":
        for t in (-2.0, 3.0, 6.0, 9.0, 20.0):
            cam = cam_target(t); render(t, cam).save(f"{OUT}/{KEY}_start_{t:+05.1f}.png"); print("still", t)
    else:
        fps = 30; TA, TB = CFG["T1"]
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", f"{OUT}/{KEY}_start.mp4"], stdin=subprocess.PIPE)
        cam = cam_target(TA)
        for i in range(int((TB - TA) * fps)):
            t = TA + i / fps
            tgt = cam_target(t); cam = cam + (tgt - cam) * 0.08
            ff.stdin.write(render(t, cam).tobytes())
            if i % 150 == 0: print(i, flush=True)
        last = render(TB, cam)
        for i in range(int(4 * fps)):                      # end card: lap-1 result from official timing
            im = last.copy(); u = min(1, i / 12); tower(im, CFG.get("lap_end", 97.0))
            panel(im, 560, 380, 800, 300, edge=B["acc"], alpha=int(240 * u))
            if u >= 1:
                text(im, 960, 420, "AFTER LAP 1", 3, B["mute"], "silk", anchor="c", shadow=None)
                for k, (c, p) in enumerate(CFG["lap1"]):
                    g = GRID[c]; text(im, 960, 490 + k * 80, f"{c}  P{g} > P{p}", 6, B["acc"] if p < g else B["ink"], anchor="c")
            ff.stdin.write(im.tobytes())
        ff.stdin.close(); ff.wait()
