"""Ferrari 2026 long-form - storyboard v3 stills (1920x1080): brand charts + top-view frames.
Data: analysis/data_v3.json (an5.py, Jolpica, all 23 Grands Prix), OpenF1 (Silverstone start, local only).
Usage: python3 sb_v3.py [01 02 ... | all]     -> storyboard_v3/NN_name.png + sheet.png
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "shorts", "engine"))
import topview as TV
import flags as FL
from topview import text, text_w, panel, B
OUT = os.path.join(HERE, "storyboard_v3"); os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
DATA = json.load(open(os.path.join(HERE, "analysis", "data_v3.json")))
TEAM = {"Mercedes": (0, 215, 182), "Ferrari": (237, 17, 49), "Red Bull": (71, 129, 215), "McLaren": (244, 118, 0),
        "Williams": (24, 104, 219), "Aston Martin": (34, 153, 113), "Alpine F1 Team": (0, 161, 232), "RB F1 Team": (108, 152, 255),
        "Haas F1 Team": (156, 159, 162), "Audi": (245, 5, 55), "Cadillac F1 Team": (144, 144, 144)}
SHORT = {"Alpine F1 Team": "ALPINE", "RB F1 Team": "RACING BULLS", "Haas F1 Team": "HAAS", "Cadillac F1 Team": "CADILLAC",
         "Aston Martin": "ASTON MARTIN", "Red Bull": "RED BULL"}
SEC = [(168, 85, 247), (57, 255, 20), (250, 204, 21), (56, 189, 248), (244, 63, 94)]
J26 = "/home/claude/data/j26/"
def _j(n): return json.load(open(J26 + n))["MRData"]
COUNTRY = {r: _j(f"res_{r}.json")["RaceTable"]["Races"][0]["Circuit"]["Location"]["country"] for r in range(1, 24)}
def flag_row(im, xs, y, scale=3, dim=()):
    """small pixel flag for each round, centred on xs[r]"""
    for r, x in xs.items():
        f = FL.flag(COUNTRY[r], scale, dim=r in dim); im.paste(f, (int(x - f.width / 2), int(y)), f)
HAMC = (250, 204, 21)                                    # Hamilton's colour in team-mate charts (Leclerc = Ferrari red)

def bg():
    rng = np.random.default_rng(3); a = np.zeros((H, W, 3), np.uint8); a[:] = B["paper"]
    sp = rng.random((H // 5, W // 5)) < 0.18; a[np.repeat(np.repeat(sp, 5, 0), 5, 1)] = B["speck"]
    return Image.fromarray(a)

def frame(ch, chap, title, sub, source):
    """common chart page: chapter tab, title, subtitle, source line"""
    im = bg(); d = ImageDraw.Draw(im)
    tab = f"{ch:02d}  {chap}"; tw = text_w(tab, 3, "silk") + 40; col = SEC[(ch - 1) % 5]
    d.rectangle([60, 50, 60 + tw, 100], fill=col); text(im, 80, 60, tab, 3, B["paper"], "silk", shadow=None)
    text(im, 60, 130, title, 5, B["ink"], shadow=None)
    text(im, 62, 200, sub, 3, B["mute"], "silk", shadow=None)
    text(im, 60, H - 56, source, 2, B["mute"], "silk", shadow=None)
    text(im, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    return im, d

def arrow(d, x0, y0, x1, y1, col=None, w=6, head=22):
    """chunky pixel arrow from (x0,y0) to (x1,y1)"""
    col = col or B["acc"]; d.line([(x0, y0), (x1, y1)], fill=col, width=w)
    a = math.atan2(y1 - y0, x1 - x0)
    p = [(x1, y1), (x1 - head * math.cos(a - 0.45), y1 - head * math.sin(a - 0.45)), (x1 - head * math.cos(a + 0.45), y1 - head * math.sin(a + 0.45))]
    d.polygon(p, fill=col)

def callout(im, x, y, lines, col=None, p=3, pad=18):
    """neon-framed annotation box (brand shorts style); first line big"""
    col = col or B["acc"]; d = ImageDraw.Draw(im)
    ws = [text_w(l, p + (1 if i == 0 else 0), "ps2p" if i == 0 else "silk") for i, l in enumerate(lines)]
    w = max(ws) + 2 * pad; h = pad * 2 + 46 + 40 * (len(lines) - 1); x = min(x, W - 50 - w)
    d.rectangle([x, y, x + w, y + h], fill=B["paper"], outline=col, width=5)
    text(im, x + pad, y + pad, lines[0], p + 1, col, shadow=None)
    for i, l in enumerate(lines[1:]): text(im, x + pad, y + pad + 52 + 40 * i, l, p, B["ink"], "silk", shadow=None)
    return x, y, w, h

def grid_y(d, x0, x1, y, col=None): d.line([(x0, y), (x1, y)], fill=col or B["rule"], width=2)

# ---------------------------------------------------------------- 01 title
def s01():
    im = bg(); d = ImageDraw.Draw(im)
    text(im, W // 2, 170, "FERRARI 2026", 12, B["ink"], anchor="c")
    w = text_w("THE TURBO GAMBLE", 7) + 80; d.rectangle([W // 2 - w // 2, 330, W // 2 + w // 2, 450], fill=B["acc"])
    text(im, W // 2, 356, "THE TURBO GAMBLE", 7, B["paper"], anchor="c", shadow=None)
    for k, (code, x) in enumerate((("LEC", 760), ("HAM", 1160))):
        spr = TV.car_image("Ferrari", 12); im.paste(spr, (x - spr.width // 2, 520), spr)
        text(im, x, 760, code, 5, B["ink"], anchor="c")
    text(im, W // 2, 880, "WON THE START. LOST THE RACE.", 4, B["mute"], anchor="c", shadow=None)
    text(im, W // 2, 960, "A SEASON REVIEW IN DATA  -  23 GRANDS PRIX", 3, B["acc"], "silk", anchor="c", shadow=None)
    return im

# ---------------------------------------------------------------- 02 lap-1 places
def s02():
    im, d = frame(2, "ROCKET STARTS", "LAP 1: NET PLACES GAINED", "GRID POSITION VS POSITION AFTER LAP 1, ALL CARS, 23 GRANDS PRIX 2026",
                  "DATA: JOLPICA (FIA LAP CHARTS). PIT-LANE STARTS COUNT AS LAST ON THE GRID.")
    rows = DATA["lap1_team"]; x0, zx, sc = 420, 820, 5.4; y = 290; rh = 62
    d.line([(zx, 270), (zx, 270 + rh * len(rows))], fill=B["mute"], width=3)
    for name, v in rows:
        hl = name in ("Ferrari", "Mercedes"); col = TEAM[name] if hl else B["rule"]
        xa, xb = (zx, zx + v * sc) if v >= 0 else (zx + v * sc, zx)
        d.rectangle([xa, y, xb, y + 40], fill=col)
        text(im, x0 + 480 - 520, y + 6, SHORT.get(name, name.upper()), 3, B["ink"] if hl else B["mute"], "silk", shadow=None)
        lab = f"{v:+d}"; lx = xb + 16 if v >= 0 else xa - 16
        text(im, lx, y + 4, lab, 3, B["ink"] if hl else B["mute"], anchor="l" if v >= 0 else "r", shadow=None)
        if name == "Ferrari": fy = y + 20; fx = xb
        if name == "Mercedes": my = y + 20; mx = xa
        y += rh
    _, cy, cw, ch_ = callout(im, 1300, 420, ["FERRARI +34", "BEST OF THE TOP 4 TEAMS", "GAINED IN EACH OF THE FIRST 7 RACES"])
    arrow(d, 1300, cy + 60, fx + 90, fy, w=6)
    _, cy2, cw2, ch2 = callout(im, 1300, 780, ["MERCEDES -29", "THE CHAMPIONS LOST PLACES", "ON THE OPENING LAP"], col=TEAM["Mercedes"])
    arrow(d, 1300, cy2 + 60, mx + 20, my + 24, col=TEAM["Mercedes"], w=6)
    return im

# ---------------------------------------------------------------- 03 Silverstone lap-1 (top view)
def s03():
    import datetime as dt
    TD = os.path.join(HERE, "..", "..", "tracks", "silverstone"); TJ = json.load(open(f"{TD}/track.json"))
    STY = {k: (tuple(v) if isinstance(v, list) and k not in ("corners",) else v) for k, v in TJ["render_style"].items()}
    C0 = np.loadtxt(f"{TD}/centreline.csv", delimiter=",", skiprows=1)[:, 1:3]
    world = TV.World(C0, 0, half=TJ["half"], biome="parking", objects=f"{TD}/objects_osm.json", samples=None, style=STY)
    C = world.C; Tn = np.gradient(C, axis=0); Tn /= np.linalg.norm(Tn, axis=1)[:, None]; Nn = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    Dd = "/home/claude/data/gbr26"; L = np.load(f"{Dd}/loc.npz"); drv = json.load(open(f"{Dd}/drivers.json"))
    T0 = dt.datetime.fromisoformat(open(f"{Dd}/T0.txt").read().strip())
    pos = json.load(open(f"{Dd}/position.json"))
    t_s = 12.0                                                    # seconds after the start: Leclerc already through on Antonelli
    order = {}
    for p_ in pos:
        tt = (dt.datetime.fromisoformat(p_["date"]) - T0).total_seconds()
        if tt <= t_s: order[p_["driver_number"]] = p_["position"]
    TV.W, TV.H = W, H
    cars = []
    for x in drv:
        n = x["driver_number"]
        if f"t{n}" not in L.files: continue
        t, p = L[f"t{n}"], L[f"p{n}"] * 0.1
        if t.min() > t_s or t.max() < t_s: continue
        q = np.array([np.interp(t_s, t, p[:, 0]), np.interp(t_s, t, p[:, 1])]); i = int(np.argmin(np.hypot(*(C - q).T)))
        lat = float(np.clip(((q - C[i]) * Nn[i]).sum(), -(world.half - 1.3), world.half - 1.3))
        cars.append(dict(code=x["name_acronym"], team=x["team_name"], col=tuple(int(x["team_colour"][k:k + 2], 16) for k in (0, 2, 4)),
                         p=C[i] + Nn[i] * lat, hd=math.degrees(math.atan2(Tn[i][1], Tn[i][0])), pos=order.get(n, 99)))
    cars.sort(key=lambda c: c["pos"]); top = cars[:8]
    ctr = np.mean([c["p"] for c in top], 0)
    im, org = world.frame(ctr[0], ctr[1], 1.7); d = ImageDraw.Draw(im)
    TM = {"Red Bull Racing": "Red Bull", "Haas F1 Team": "Haas"}
    for c in reversed(top):
        x_, y_ = world.screen(c["p"], org); TV.draw_car(im, TM.get(c["team"], c["team"]), x_, y_, c["hd"], k=4); c["xy"] = (x_, y_)
    for c in top:
        x_, y_ = c["xy"]; w_ = text_w(f"P{c['pos']} {c['code']}", 2, "silk") + 16
        panel(im, int(x_ - w_ / 2), int(y_ - 70), w_, 30, edge=c["col"]); text(im, x_, y_ - 64, f"P{c['pos']} {c['code']}", 2, B["ink"], "silk", anchor="c", shadow=None)
    lec = next(c for c in top if c["code"] == "LEC")
    _, cy, cw, ch_ = callout(im, 80, 640, ["LEC  P2 > P1", "SILVERSTONE, LAP 1, 12 S IN", "OFFICIAL ORDER (FIA TIMING)"], col=TEAM["Ferrari"])
    arrow(d, 80 + cw, cy + 60, lec["xy"][0] - 40, lec["xy"][1] + 20, col=TEAM["Ferrari"])
    panel(im, 60, 50, 760, 64); text(im, 84, 66, "02  ROCKET STARTS  -  TOP VIEW", 3, B["acc"], "silk", shadow=None)
    text(im, W - 60, H - 56, "DATA: OPENF1 (CC BY-NC-SA)  MAP: (C) OPENSTREETMAP", 2, B["mute"], "silk", anchor="r", shadow=(10, 9, 8))
    print("s03 order at 12 s:", [(c["pos"], c["code"]) for c in top])
    return im

# ---------------------------------------------------------------- 04 if every race ended after lap N
def s04():
    im, d = frame(3, "THE FADE", "IF EVERY RACE ENDED AFTER LAP N", "TEAM POINTS, ALL 23 GRANDS PRIX, POSITIONS AFTER LAP N SCORED 25-18-15-12-10-8-6-4-2-1",
                  "DATA: JOLPICA LAP CHARTS. GRAND PRIX POINTS ONLY (NO SPRINTS). 'FLAG' = REAL GP RESULT ON THE SAME SCALE.")
    N = list(range(1, 26)); M = [DATA["if_lap_N"][str(n)]["Mercedes"] for n in N]; F = [DATA["if_lap_N"][str(n)]["Ferrari"] for n in N]
    rM, rF = DATA["real_gp_points"]["Mercedes"], DATA["real_gp_points"]["Ferrari"]
    X0, X1, Y0, Y1 = 380, 1560, 300, 940; lo, hi = 440, 760
    fx = lambda n: X0 + 220 + (n - 1) / 24 * (X1 - X0 - 380); fy = lambda v: Y1 - (v - lo) / (hi - lo) * (Y1 - Y0)
    for v in range(450, 761, 50):
        grid_y(d, X0, X1, fy(v)); text(im, X0 - 20, fy(v) - 12, str(v), 2, B["mute"], "silk", anchor="r", shadow=None)
    for n in (1, 5, 10, 15, 20, 25): text(im, fx(n), Y1 + 18, f"LAP {n}", 2, B["mute"], "silk", anchor="c", shadow=None)
    xf = X1 - 40; text(im, xf, Y1 + 18, "FLAG", 2, B["acc"], "silk", anchor="c", shadow=None)
    for vals, real, col, name in ((M, rM, TEAM["Mercedes"], "MERCEDES"), (F, rF, TEAM["Ferrari"], "FERRARI")):
        pts = [(fx(n), fy(v)) for n, v in zip(N, vals)]
        d.line(pts, fill=col, width=7)
        for p in pts: d.rectangle([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=col)
        d.line([pts[-1], (xf, fy(real))], fill=col, width=3)
        d.rectangle([xf - 10, fy(real) - 10, xf + 10, fy(real) + 10], fill=col)
        text(im, xf + 26, fy(real) - 14, f"{name} {real}", 3, B["ink"], "silk", shadow=None)
    # gap brackets with arrows
    for n, txt in ((1, f"GAP {M[0] - F[0]}"), (4, f"GAP {M[3] - F[3]}")):
        xx = fx(n) + 26; d.line([(xx, fy(M[n - 1])), (xx, fy(F[n - 1]))], fill=B["acc"], width=4)
        d.line([(xx - 10, fy(M[n - 1])), (xx + 10, fy(M[n - 1]))], fill=B["acc"], width=4); d.line([(xx - 10, fy(F[n - 1])), (xx + 10, fy(F[n - 1]))], fill=B["acc"], width=4)
        ty = (fy(M[n - 1]) + fy(F[n - 1])) / 2 - 12
        if n == 1: text(im, xx - 50, ty, txt, 3, B["acc"], "silk", anchor="r", shadow=None)
    _, cy, cw, ch_ = callout(im, 960, 520, [f"LOST BY LAP 4", f"GAP AFTER LAP 4: {M[3] - F[3]}", f"REAL GAP AT THE FLAG: {rM - rF}"])
    arrow(d, 960, cy + 50, fx(4) + 40, (fy(M[3]) + fy(F[3])) / 2)
    return im

# ---------------------------------------------------------------- 05 results strip (the two wins)
def s05():
    im, d = frame(5, "TWO WINS", "FERRARI RACE RESULTS 2026", "FINISHING POSITION PER ROUND, LECLERC AND HAMILTON",
                  "DATA: JOLPICA (FIA CLASSIFICATION). DNF = DID NOT FINISH.")
    J = lambda n: json.load(open("/home/claude/data/j26/" + n))["MRData"]
    X0, X1, Y0, Y1 = 260, 1840, 290, 900
    fx = lambda r: X0 + (r - 1) / 22 * (X1 - X0 - 40); fy = lambda p: Y0 + (p - 1) / 19 * (Y1 - Y0 - 70)
    for p in (1, 3, 5, 10, 15, 20):
        grid_y(d, X0 - 20, X1, fy(p)); text(im, X0 - 40, fy(p) - 12, f"P{p}", 2, B["mute"], "silk", anchor="r", shadow=None)
    ydnf = Y1 + 10; text(im, X0 - 40, ydnf - 12, "DNF", 2, B["mute"], "silk", anchor="r", shadow=None)
    wins = []
    for r in range(1, 24):
        R = J(f"res_{r}.json")["RaceTable"]["Races"][0]
        for x in R["Results"]:
            if x["Constructor"]["constructorId"] != "ferrari": continue
            code = x["Driver"]["code"]; col = TEAM["Ferrari"] if code == "LEC" else HAMC
            y_ = fy(int(x["position"])) if x["positionText"].isdigit() else ydnf
            off = -9 if code == "LEC" else 9; xx = fx(r) + off
            d.rectangle([xx - 9, y_ - 9, xx + 9, y_ + 9], fill=col, outline=B["paper"], width=2)
            if x["position"] == "1": wins.append((r, code, R["raceName"].replace(" Grand Prix", "").upper(), xx, y_))
        if r in (1, 7, 9, 12, 18, 23): text(im, fx(r), Y1 + 50, f"R{r}", 2, B["mute"], "silk", anchor="c", shadow=None)
    for i, (r, code, name, xx, y_) in enumerate(wins):
        bx = 500 + i * 640; _, cy, cw, ch_ = callout(im, bx, 640, [f"WIN: {name}", f"ROUND {r}  -  {'LECLERC' if code == 'LEC' else 'HAMILTON'}"],
                                                      col=TEAM["Ferrari"] if code == "LEC" else HAMC)
        arrow(d, bx + 60, cy, xx, y_ + 22, col=TEAM["Ferrari"] if code == "LEC" else HAMC)
    for k, (code, col) in enumerate((("LECLERC", TEAM["Ferrari"]), ("HAMILTON", HAMC))):
        d.rectangle([1420 + k * 230, 214, 1440 + k * 230, 234], fill=col); text(im, 1452 + k * 230, 210, code, 2, B["ink"], "silk", shadow=None)
    return im

# ---------------------------------------------------------------- 06 team-mates in qualifying
def s06():
    g = DATA["quali_gaps"]; h = DATA["quali_h2h"]; med = DATA["quali_median_gap"]
    im, d = frame(6, "SAME CAR", "LECLERC VS HAMILTON: QUALIFYING GAP", "HAMILTON MINUS LECLERC, DEEPEST SESSION BOTH REACHED (Q3 / Q2), SECONDS",
                  f"DATA: JOLPICA QUALIFYING. {len(g)} OF 23 ROUNDS WITH A SHARED SESSION. BARS CLIPPED AT 0.5 S.")
    X0, X1, Yz, sc = 260, 1380, 600, 480
    d.line([(X0, Yz), (X1, Yz)], fill=B["mute"], width=3)
    for v in (0.25, 0.5):
        for s_ in (1, -1): grid_y(d, X0, X1, Yz - s_ * v * sc); text(im, X0 - 20, Yz - s_ * v * sc - 12, f"{s_ * v:+.2f}", 2, B["mute"], "silk", anchor="r", shadow=None)
    bw = (X1 - X0) / 23
    for x in g:
        v = x["ham_minus_lec"]; vc = max(-0.5, min(0.5, v)); xx = X0 + (x["r"] - 0.5) * bw
        col = TEAM["Ferrari"] if v > 0 else HAMC
        d.rectangle([xx - bw * 0.32, min(Yz, Yz - vc * sc), xx + bw * 0.32, max(Yz, Yz - vc * sc)], fill=col)
        if abs(v) > 0.5:
            text(im, xx, Yz - vc * sc - 44, f"{v:+.2f}", 2, B["ink"], "silk", anchor="c", shadow=None)
            text(im, xx, Yz - vc * sc - 78, "BRAZIL (Q2)", 2, B["mute"], "silk", anchor="c", shadow=None)
    have = {x["r"] for x in g}
    flag_row(im, {r: X0 + (r - 0.5) * bw for r in range(1, 24)}, Yz + 0.5 * sc + 80, 3, dim=set(range(1, 24)) - have)
    text(im, X0 + 10, Yz - 0.5 * sc - 60, "LECLERC QUICKER", 2, TEAM["Ferrari"], "silk", shadow=None)
    text(im, X0 + 10, Yz + 0.5 * sc + 20, "HAMILTON QUICKER", 2, HAMC, "silk", shadow=None)
    yq = Yz - med * sc; d.line([(X0, yq), (X1, yq)], fill=B["acc"], width=3)
    _, cy, cw, ch_ = callout(im, 1440, 330, [f"{h['LEC']} - {h['HAM']}", "QUALI HEAD-TO-HEAD", "LECLERC - HAMILTON"], col=TEAM["Ferrari"])
    bx2, cy2, cw2, ch2 = callout(im, 1440, 660, [f"{med:.3f} S", "MEDIAN GAP", "SAME CAR, SAME SESSION"])
    arrow(d, bx2 + 20, cy2, X1 - 10, yq + 8)
    return im

# ---------------------------------------------------------------- 07 laps led
def s07():
    led = [(n, v) for n, v in DATA["laps_led"] if v > 5]; nowin = DATA["ferrari_led_no_win"]; tot = sum(v for _, v in DATA["laps_led"])
    im, d = frame(7, "IN FRONT, NO TROPHY", "LAPS LED IN 2026", f"ALL {tot:,} RACE LAPS OF THE 23 GRANDS PRIX".replace(",", ","),
                  "DATA: JOLPICA LAP CHARTS (LEADER AT THE END OF EACH LAP).")
    X0, sc, y = 520, 1.45, 330
    for n, v in led:
        text(im, X0 - 30, y + 14, SHORT.get(n, n.upper()), 3, B["ink"] if n in ("Ferrari", "Mercedes") else B["mute"], "silk", anchor="r", shadow=None)
        if n == "Ferrari":
            won = v - nowin
            d.rectangle([X0, y, X0 + won * sc, y + 70], fill=TEAM["Ferrari"])
            d.rectangle([X0 + won * sc + 4, y, X0 + v * sc, y + 70], fill=B["paper"], outline=TEAM["Ferrari"], width=5)
            for k in range(int(X0 + won * sc + 10), int(X0 + v * sc - 4), 16): d.line([(k, y + 64), (k + 14, y + 6)], fill=TEAM["Ferrari"], width=3)
            text(im, X0 + v * sc + 20, y + 16, str(v), 3, B["ink"], shadow=None); fy_ = y + 35; fx_ = X0 + (won + nowin / 2) * sc
            text(im, X0 + won * sc / 2, y + 90, f"{won} IN THE 2 WINS", 2, B["mute"], "silk", anchor="c", shadow=None)
        else:
            d.rectangle([X0, y, X0 + v * sc, y + 70], fill=TEAM.get(n, B["rule"]) if n == "Mercedes" else B["rule"])
            text(im, X0 + v * sc + 20, y + 16, str(v), 3, B["ink"] if n == "Mercedes" else B["mute"], shadow=None)
        y += 130
    _, cy, cw, ch_ = callout(im, 1120, 600, [f"{nowin} LAPS IN FRONT", "IN RACES FERRARI", "DID NOT WIN"], col=TEAM["Ferrari"])
    arrow(d, 1120, cy + 50, fx_ + 30, fy_ + 30, col=TEAM["Ferrari"])
    return im

# ---------------------------------------------------------------- 08 verdict: constructors
def s08():
    cs = DATA["constructors"][:6]
    im, d = frame(8, "VERDICT", "CONSTRUCTORS' CHAMPIONSHIP 2026", f"FINAL STANDINGS AFTER ROUND {DATA['constructors_round']}, POINTS INCL. SPRINTS",
                  "DATA: JOLPICA (FIA STANDINGS).")
    X0, sc, y = 520, 1.3, 300
    for i, (n, v, wins) in enumerate(cs):
        hl = n in ("Ferrari", "Mercedes"); key = {"RB F1 Team": "RB F1 Team"}.get(n, n)
        text(im, X0 - 30, y + 12, f"P{i + 1}  " + SHORT.get(n, n.upper()), 3, B["ink"] if hl else B["mute"], "silk", anchor="r", shadow=None)
        d.rectangle([X0, y, X0 + v * sc, y + 62], fill=TEAM.get(key, B["rule"]) if hl else B["rule"])
        text(im, X0 + v * sc + 20, y + 12, f"{v}", 3, B["ink"] if hl else B["mute"], shadow=None)
        text(im, X0 + v * sc + 20 + text_w(f"{v}", 3) + 30, y + 18, f"{wins} WIN{'S' if wins != 1 else ''}", 2, B["mute"], "silk", shadow=None)
        if n == "Ferrari": fx_, fy_ = X0 + v * sc, y + 31
        if n == "Mercedes": mv = v
        y += 105
    fv = dict((n, v) for n, v, _ in cs)["Ferrari"]
    _, cy, cw, ch_ = callout(im, 1280, 790, [f"P2, -{mv - fv}", "BEST OF THE REST", "2 WINS, 0 TITLES"], col=TEAM["Ferrari"])
    arrow(d, 1280, cy + 40, fx_ + 30, fy_ + 20, col=TEAM["Ferrari"])
    return im

# ---------------------------------------------------------------- 09 season points progression
def s09():
    im, d = frame(1, "THE SEASON", "CONSTRUCTORS' POINTS, ROUND BY ROUND", "CUMULATIVE POINTS AFTER EACH OF THE 23 ROUNDS, GRANDS PRIX + SPRINTS",
                  "DATA: JOLPICA (FIA CLASSIFICATION). MATCHES THE FINAL FIA STANDINGS.")
    cum, out = {}, []
    for r in range(1, 24):
        for f, k in ((f"res_{r}.json", "Results"), (f"spr_{r}.json", "SprintResults")):
            Rr = _j(f)["RaceTable"]["Races"]
            for x in (Rr[0].get(k, []) if Rr else []): c = x["Constructor"]["name"]; cum[c] = cum.get(c, 0) + float(x["points"])
        out.append(dict(cum))
    X0, X1, Y0, Y1 = 260, 1560, 290, 860
    fx = lambda r: X0 + (r - 1) / 22 * (X1 - X0); fy = lambda v: Y1 - v / 800 * (Y1 - Y0)
    for v in range(0, 801, 200): grid_y(d, X0, X1, fy(v)); text(im, X0 - 20, fy(v) - 12, str(v), 2, B["mute"], "silk", anchor="r", shadow=None)
    flag_row(im, {r: fx(r) for r in range(1, 24)}, Y1 + 30, 3)
    for r in (1, 6, 12, 18, 23): text(im, fx(r), Y1 + 72, f"R{r}", 2, B["mute"], "silk", anchor="c", shadow=None)
    ends = []
    for name in ("McLaren", "Red Bull", "Mercedes", "Ferrari"):
        hl = name in ("Mercedes", "Ferrari"); col = TEAM[name] if hl else B["rule"]
        pts = [(fx(r), fy(out[r - 1].get(name, 0))) for r in range(1, 24)]
        d.line(pts, fill=col, width=7 if hl else 4)
        if hl:
            for p in pts: d.rectangle([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=col)
        ends.append((name, out[-1][name], pts[-1], hl))
    ends.sort(key=lambda e: -e[1]); last = -99
    for name, v, (x, y), hl in ends:                     # end labels, pushed apart so 485/484 do not collide
        y = max(y, last + 34); last = y
        text(im, x + 24, y - 12, f"{SHORT.get(name, name.upper())} {int(v)}", 3 if hl else 2, B["ink"] if hl else B["mute"], "silk", shadow=None)
    for r in (7, 9):                                     # Ferrari wins: neon ring on the line
        x, y = fx(r), fy(out[r - 1]["Ferrari"]); d.ellipse([x - 16, y - 16, x + 16, y + 16], outline=B["acc"], width=4)
    _, cy, cw, ch_ = callout(im, 380, 300, ["2 WINS", "BARCELONA (R7) + SILVERSTONE (R9)"])
    arrow(d, 380 + 200, cy + ch_, fx(7) - 6, fy(out[6]["Ferrari"]) - 24)
    m, f = out[-1]["Mercedes"], out[-1]["Ferrari"]
    xg = fx(23) - 30; d.line([(xg, fy(m)), (xg, fy(f))], fill=B["acc"], width=4)
    for yy in (fy(m), fy(f)): d.line([(xg - 10, yy), (xg + 10, yy)], fill=B["acc"], width=4)
    bx2, cy2, cw2, ch2 = callout(im, 1040, 690, [f"-{int(m - f)}", "FERRARI BEHIND MERCEDES", "AFTER 23 ROUNDS"], col=TEAM["Ferrari"])
    arrow(d, bx2 + cw2 - 40, cy2, xg - 14, (fy(m) + fy(f)) / 2 + 30, col=TEAM["Ferrari"])
    return im

SCENES = dict(zip(["01_title", "09_season_points", "02_lap1_places", "03_silverstone_start", "04_if_lap_n", "05_results", "06_teammates", "07_laps_led", "08_verdict"],
                  [s01, s09, s02, s03, s04, s05, s06, s07, s08]))
if __name__ == "__main__":
    want = sys.argv[1:] or ["all"]
    for k, f in SCENES.items():
        if "all" in want or k[:2] in want: f().save(f"{OUT}/{k}.png"); print("saved", k)
    ORDER = ["03_silverstone_start", "01_title", "09_season_points", "02_lap1_places", "04_if_lap_n", "05_results", "06_teammates", "07_laps_led"]  # video order; 08 superseded by 09 frozen
    ims = [Image.open(f"{OUT}/{k}.png").resize((640, 360), Image.LANCZOS) for k in ORDER if os.path.exists(f"{OUT}/{k}.png")]
    sheet = Image.new("RGB", (1280, 360 * ((len(ims) + 1) // 2)), B["paper"])
    for i, a in enumerate(ims): sheet.paste(a, ((i % 2) * 640, (i // 2) * 360))
    sheet.save(f"{OUT}/sheet.png")
