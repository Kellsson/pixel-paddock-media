"""YouTube long-form: HOW ANTONELLI WON THE 2026 TITLE (16:9).
Data: Jolpica 2026 results/standings/qualifying (rounds 1-22), Monza lap positions. Facts + sources: ../../longform/2026_antonelli_title/SOURCES.md"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from longform import *

D = json.load(open(f"{HERE}/../data/longform_ant26/season.json"))
MZ = json.load(open(f"{HERE}/../data/longform_ant26/monza_laps.json"))
NR = 22
FLAGS = ["au", "cn", "jp", "us", "ca", "mc", "es", "at", "gb", "be", "hu", "nl", "it", "es", "az", "bh", "sg", "us", "mx", "br", "us", "qa"]
TAGS = ["AUS", "CHN", "JPN", "MIA", "CAN", "MON", "BAR", "AUT", "GBR", "BEL", "HUN", "NED", "ITA", "MAD", "AZE", "BHR", "SGP", "USA", "MEX", "BRA", "LVG", "QAT"]
COL = {"ANT": (39, 244, 210), "RUS": (194, 200, 204), "VER": (92, 128, 240), "HAM": (237, 40, 60)}
# cumulative points after each round (index 0 = before round 1)
PTS = {c: [0] for c in COL}
for r in range(NR):
    st = {x["Driver"]["code"]: float(x["points"]) for x in D["standings"][r][0]["DriverStandings"]}
    for c in COL: PTS[c].append(st.get(c, PTS[c][-1]))
RES = []                                     # ANT race result per round: label + kind
for r in range(NR):
    a = {x["Driver"]["code"]: x for x in D["results"][r][0]["Results"]}["ANT"]
    p = a["position"]; st = a["status"]
    lab = "W" if p == "1" else ("DNF" if st not in ("Finished",) and not st.startswith("+") else f"P{p}")
    RES.append(lab)
print("ANT results", RES, "points", PTS["ANT"][-1])

# ------------------------------------------------------------------ helpers
CX0, CX1, CY0, CY1, YMAX = 30, 226, 30, 112, 440        # points chart area (logical px)
def rx(r): return CX0 + (CX1 - CX0) * r / NR
def ry(p): return CY1 - (CY1 - CY0) * p / YMAX

def chart(fr, upto, show_from=0, lead_bracket=True, labels=True, dim_before=None):
    """season points chart up to round `upto` (float). Flags + result chips along the bottom."""
    d = fr.d
    for p in range(0, YMAX + 1, 100):                    # grid
        y = int(ry(p)); d.line([(CX0, y), (CX1, y)], fill=(34, 31, 26))
        fr.text((CX0 - 2) * S, y * S - 12, str(p), 4, DIM, "silk", "r")
    for r in range(NR):                                  # flags + result chips
        x = int(rx(r + 1)) - 4; on = r + 1 <= upto + .01
        fl = flag(FLAGS[r], 8, 6)
        if not on: fl = Image.blend(fl, Image.new("RGB", fl.size, PAPER), .75)
        fr.g.paste(fl, (x, CY1 + 4))
        if on:
            lab = RES[r]; col = ACC if lab == "W" else RED if lab == "DNF" else INK
            fr.text((x + 4) * S, (CY1 + 12) * S, lab, 3 if lab == "W" else 4, col, "ps2p" if lab == "W" else "silk", "c")
    n = int(math.floor(upto)); u = upto - n
    for c in ("HAM", "VER", "RUS", "ANT"):               # ANT drawn last (on top)
        pts = [(rx(r), ry(PTS[c][r])) for r in range(0, n + 1)]
        if n < NR and u > 0: pts.append((lerp(rx(n), rx(n + 1), u), lerp(ry(PTS[c][n]), ry(PTS[c][n + 1]), u)))
        if len(pts) > 1: d.line(pts, fill=COL[c] if c == "ANT" else mix(COL[c], PAPER, .25), width=2 if c == "ANT" else 1)
        hx, hy = pts[-1]; d.rectangle([hx - 1, hy - 1, hx + 1, hy + 1], fill=COL[c])
        if labels:
            val = int(round(lerp(PTS[c][n], PTS[c][min(NR, n + 1)], u))) if n < NR else int(PTS[c][NR])
            fr.text((hx + 3) * S, hy * S - 12 + {"ANT": -10, "RUS": 4, "VER": 14, "HAM": 24}[c], f"{c} {val}", 4, COL[c], "silk")
    if lead_bracket and upto >= 1:
        r = min(NR, int(round(upto)))
        others = sorted(((PTS[c][r], c) for c in COL if c != "ANT"), reverse=True)
        p2, c2 = others[0]; lead = PTS["ANT"][r] - p2
        if lead > 0:
            x = rx(r) - 4; y1, y2 = ry(PTS["ANT"][r]), ry(p2)
            d.line([(x, y1), (x, y2)], fill=ACC); d.line([(x, y1), (x + 1, y1)], fill=ACC); d.line([(x, y2), (x + 1, y2)], fill=ACC)
            fr.text((x - 2) * S, ((y1 + y2) / 2) * S - 16, f"+{int(lead)}", 4, ACC, anchor="r")


def note(fr, lines, k, x=None, y=150, w=None):
    """fact box (full-res coords), lines = [(text, p, col, font)]"""
    if k <= 0: return
    pad = 36
    ws = [fr.text_w(t, p, f) for t, p, c, f in lines]; hs = [(7 if f == "ps2p" else 5) * p for t, p, c, f in lines]
    bw = (w or max(ws) + 2 * pad); bh = sum(hs) + 22 * (len(lines) - 1) + 2 * pad
    x = x if x is not None else W - bw - 120
    kk = ease(k); x0 = int(x + (1 - kk) * 60)
    lx0, ly0 = x0 // S, y // S; lx1, ly1 = (x0 + bw) // S, (y + bh) // S
    fr.d.rectangle([lx0, ly0, lx1, ly1], fill=PAPER, outline=ACC)
    yy = y + pad
    for (t, p, c, f), h in zip(lines, hs):
        fr.text(x0 + pad, yy, t, p, c, f, chars=len(t) * min(1, k * 1.6)); yy += h + 22

# ------------------------------------------------------------------ scenes
T = lambda f: f / FPS
BEATS = []                                                # (time, kind) – filled while building scene list
def beat(scene_start, t, kind="pop"): BEATS.append((scene_start + t, kind))

def s_cold(fr, f, F):
    t = T(f)
    fr.text(W // 2, 300, "20 YEARS", 14, INK, anchor="c", chars=t * 12)
    if t > 1.4: fr.text(W // 2, 440, "68 DAYS", 14, ACC, anchor="c", chars=(t - 1.4) * 12)
    if t > 3.2: fr.text(W // 2, 640, "THE YOUNGEST WORLD CHAMPION IN F1 HISTORY", 7, MUTE, "silk", "c", chars=(t - 3.2) * 30)
    if t > 5.6: fr.text(W // 2, 760, "KIMI ANTONELLI  ·  MERCEDES  ·  2026", 4, INK, anchor="c", chars=(t - 5.6) * 30)

def s_title(fr, f, F):
    t = T(f); k = ease(t / 1.0)
    im = car("Mercedes", 10); fr.sprite(im, W // 2 - im.size[0] // 2, int(130 + (1 - k) * 300))
    if t > .6: fr.text(W // 2, 430, "HOW ANTONELLI", 10, ACC, anchor="c", chars=(t - .6) * 22)
    if t > 1.4: fr.text(W // 2, 560, "WON THE 2026 TITLE", 8, INK, anchor="c", chars=(t - 1.4) * 22)
    if t > 2.6:
        fl = flag("it", 18, 13); fr.g.paste(fl, (LW // 2 - 9, 88))
        fr.text(W // 2, 840, "AN F1 SEASON STORY IN PIXELS", 6, MUTE, "silk", "c", chars=(t - 2.6) * 30)
    fr.text(W // 2, 990, "THE PIXEL PADDOCK", 4, DIM, "silk", "c")

def s_rookie(fr, f, F):
    t = T(f); chapter_tag(fr, 1, "THE ROOKIE", t / 1.2)
    im = car("Mercedes", 12); fr.sprite(im, 210, int(250 + 20 * math.sin(t * 1.3)))
    type_lines(fr, [("2025: ROOKIE SEASON", 5, ACC, "ps2p"), ("AT MERCEDES, IN THE SEAT", 4, INK, "ps2p"),
                    ("OF LEWIS HAMILTON", 4, INK, "ps2p")], t - .8, 640, 250, step=.9)
    if t > 4.2:
        fr.text(640, 470, "2025 FINAL STANDINGS", 5, MUTE, "silk")
        for i, (b, l) in enumerate((("P7", "STANDING"), ("150", "POINTS"), ("0", "WINS"))):
            tile(fr, 80 + i * 50, 66, 44, 30, b, l, (t - 4.6 - i * .5) / .5, ACC if i < 2 else INK)
    if t > 10.5:
        type_lines(fr, [("2026: NEW CARS, NEW ENGINES,", 4, INK, "ps2p"), ("NEW RULES FOR EVERYONE.", 4, INK, "ps2p"),
                        ("ANTONELLI IS 19.", 5, ACC, "ps2p")], t - 10.5, 640, 820, step=1.6)

def chart_scene(chap, title, r0, r1, sec_per_round, intro, notes, hold):
    """chart animates from round r0 to r1; notes = {round: (lines, dur)} shown when that round is reached"""
    def fn(fr, f, F):
        t = T(f); chapter_tag(fr, chap, title, t / 1.2)
        u = max(0.0, t - intro) / sec_per_round; upto = min(r1, r0 + u)
        chart(fr, upto)
        for r, (lines, dur) in notes.items():
            t0 = intro + (r - r0) * sec_per_round
            if t0 <= t < t0 + dur: note(fr, lines, (t - t0) / .5, y=150)
    F = int((intro + (r1 - r0) * sec_per_round + hold) * FPS)
    return fn, F

def s_monza():
    a = dict((l, p) for l, p in MZ["antonelli"]); r = dict((l, p) for l, p in MZ["russell"])
    A = [19] + [a[l] for l in range(1, 54)]; R = [2] + [r[l] for l in range(1, 54)]   # lap 0 = grid
    X0, X1, Y0, Y1 = 30, 226, 34, 118
    lx = lambda l: X0 + (X1 - X0) * l / 53; py = lambda p: Y0 + (Y1 - Y0) * (p - 1) / 19
    def fn(fr, f, F):
        t = T(f); chapter_tag(fr, 4, "MONZA", t / 1.2)
        if t < 7:
            fl = flag("it", 24, 18); fr.g.paste(fl, (LW // 2 - 12, 34))
            fr.text(W // 2, 450, "ITALIAN GRAND PRIX", 6, INK, anchor="c", chars=t * 20)
            if t > 1.6: fr.text(W // 2, 560, "ENGINE CHANGE:", 5, MUTE, anchor="c", chars=(t - 1.6) * 20)
            if t > 2.6: fr.text(W // 2, 660, "30-PLACE GRID PENALTY", 6, RED, anchor="c", chars=(t - 2.6) * 20)
            if t > 4.2: fr.text(W // 2, 800, "HE STARTS 19TH.", 7, ACC, anchor="c", chars=(t - 4.2) * 16)
            return
        tt = t - 7; L = min(53, tt / 18 * 53)
        d = fr.d
        for p in (1, 5, 10, 15, 20):
            y = int(py(p)); d.line([(X0, y), (X1, y)], fill=(34, 31, 26)); fr.text((X0 - 2) * S, y * S - 14, f"P{p}", 3, DIM, "silk", "r")
        for l in (0, 10, 20, 30, 40, 50):
            fr.text(lx(l) * S, (Y1 + 4) * S, f"L{l}", 3, DIM, "silk", "c")
        n = int(L); u = L - n
        for code, arr, c in (("RUS", R, COL["RUS"]), ("ANT", A, COL["ANT"])):
            pts = [(lx(i), py(arr[i])) for i in range(n + 1)]
            if n < 53: pts.append((lerp(lx(n), lx(n + 1), u), lerp(py(arr[n]), py(arr[n + 1]), u)))
            if len(pts) > 1: d.line(pts, fill=c, width=2 if code == "ANT" else 1)
            hx, hy = pts[-1]; d.rectangle([hx - 1, hy - 1, hx + 1, hy + 1], fill=c)
            fr.text((hx + 3) * S, hy * S - 14 + (18 if code == "RUS" else -18), code, 3, c, "silk")
        if 18 <= L < 30: note(fr, [("LAP 18:", 4, MUTE, "ps2p"), ("ANTONELLI LEADS", 5, ACC, "ps2p")], (L - 18) / 2, y=620)
        if L >= 50 and tt < 26: note(fr, [("LAP 50 OF 53:", 4, MUTE, "ps2p"), ("PAST RUSSELL", 5, ACC, "ps2p"), ("FOR THE WIN", 5, ACC, "ps2p")], (L - 50) / 1.5, y=620)
        if tt >= 26:
            k = (tt - 26) / .6
            note(fr, [("FIRST ITALIAN TO WIN", 4, INK, "ps2p"), ("AT MONZA SINCE 1966", 5, ACC, "ps2p")], k, y=520)
        if tt >= 32:
            note(fr, [("P19 TO P1: ONLY JOHN WATSON", 4, INK, "ps2p"), ("WON FROM FURTHER BACK", 4, INK, "ps2p"), ("(22ND, LONG BEACH 1983)", 3, MUTE, "ps2p")], (tt - 32) / .6, y=760)
    return fn, int(45 * FPS)

def s_teammates(fr, f, F):
    t = T(f); chapter_tag(fr, 5, "TEAM-MATE WAR", t / 1.2)
    im = car("Mercedes", 9)
    fr.sprite(im, 260, 230); fr.sprite(im, W - 260 - im.size[0], 230)
    fr.text(260 + im.size[0] // 2, 440, "ANTONELLI", 4, COL["ANT"], anchor="c"); fr.text(W - 260 - im.size[0] // 2, 440, "RUSSELL", 4, COL["RUS"], anchor="c")
    fr.text(W // 2, 300, "SAME CAR.", 6, INK, anchor="c", chars=t * 14)
    if t > 1.2: fr.text(W // 2, 390, "WHO WAS FASTER?", 5, MUTE, anchor="c", chars=(t - 1.2) * 14)
    rows = [("QUALIFYING", 12, 10), ("RACE FINISH", 16, 6), ("WINS", 10, 3), ("POINTS", 427, 282)]
    for i, (lab, a, b) in enumerate(rows):
        t0 = 3 + i * 3.2
        if t < t0: continue
        k = ease((t - t0) / 1.2); y = 68 + i * 15
        fr.text(W // 2, y * S - 56, lab, 4, MUTE, "silk", "c")
        x0, x1 = 50, 190; tot = a + b; sp = x0 + (x1 - x0) * (lerp(.5, a / tot, k))
        fr.d.rectangle([x0, y, x1, y + 4], outline=RULE)
        fr.d.rectangle([x0 + 1, y + 1, int(sp), y + 3], fill=COL["ANT"]); fr.d.rectangle([int(sp) + 1, y + 1, x1 - 1, y + 3], fill=COL["RUS"])
        fr.d.line([((x0 + x1) // 2, y - 1), ((x0 + x1) // 2, y + 5)], fill=MUTE)
        fr.text((x0 - 3) * S, y * S - 4, str(int(round(a * k))), 4, COL["ANT"], anchor="r"); fr.text((x1 + 3) * S, y * S - 4, str(int(round(b * k))), 4, COL["RUS"])
    if t > 17: fr.text(W // 2, 1000, "AFTER 22 OF 23 RACES · QUALIFYING = GRAND PRIX QUALIFYING ONLY", 3, DIM, "silk", "c")

def s_mexico():
    def fn(fr, f, F):
        t = T(f); chapter_tag(fr, 6, "MEXICO CITY", t / 1.2)
        fl = flag("mx", 24, 18); fr.g.paste(fl, (LW // 2 - 12, 26))
        if t > 8: return champ(fr, f, t)
        fr.text(W // 2, 380, "AFTER MEXICO, ROUND 19 OF 23", 5, MUTE, "silk", "c", chars=t * 30)
        if t > 1.5:
            k = ease((t - 1.5) / 1.5)
            for i, (lab, val, col) in enumerate((("ANTONELLI'S LEAD", 119, ACC), ("MOST POINTS STILL AVAILABLE", 100, INK))):
                y = 62 + i * 18; w = int(150 * val / 119 * k)
                fr.d.rectangle([45, y, 45 + w, y + 7], fill=col if i == 0 else RULE)
                fr.text(45 * S, (y - 6) * S, lab, 4, MUTE, "silk")
                fr.text((45 + w + 4) * S, y * S + 4, f"{int(val * k)} PTS", 4, col)
        if t > 5:
            fr.text(W // 2, 880, "4 RACES x 25 PTS = 100 < 119", 4, MUTE, anchor="c", chars=(t - 5) * 26)
    def champ(fr, f, t):
        if True:
            k = ease((t - 8) / .8)
            fr.d.rectangle([20, 46, LW - 20, 100], fill=PAPER, outline=ACC)
            fr.text(W // 2, 420, "P3 IN MEXICO =", 6, INK, anchor="c", chars=(t - 8) * 18)
            if t > 9: fr.text(W // 2, 560, "WORLD CHAMPION", 10, ACC, anchor="c", chars=(t - 9) * 14)
            if t > 10.5: fr.text(W // 2, 700, "WITH 4 RACES TO SPARE", 5, MUTE, anchor="c", chars=(t - 10.5) * 20)
            rr = np.random.default_rng(int(f))                        # confetti
            for _ in range(int(40 * k)):
                x = int(rr.integers(0, LW)); y = int((rr.integers(0, LH) + f * 1.5) % LH)
                fr.d.point((x, y), fill=[ACC, COL["ANT"], INK, YEL][int(rr.integers(0, 4))])
    return fn, int(15 * FPS)

def s_record(fr, f, F):
    t = T(f); chapter_tag(fr, 7, "THE RECORD", t / 1.2)
    fr.text(W // 2, 200, "AGE AT FIRST WORLD TITLE", 5, MUTE, "silk", "c")
    rows = [("ANTONELLI", 2026, 20, 68, COL["ANT"]), ("VETTEL", 2010, 23, 134, INK), ("HAMILTON", 2008, 23, 300, INK),
            ("ALONSO", 2005, 24, 58, INK), ("VERSTAPPEN", 2021, 24, 73, INK)]
    for i, (n, yr, y_, d_, col) in enumerate(rows):
        t0 = .8 + i * .7
        if t < t0: continue
        k = ease((t - t0) / 1.0); age = y_ + d_ / 365.25; yy = 40 + i * 14
        w = int((age - 18) / 7 * 120 * k)
        fr.text(80 * S - 30, yy * S + 2, f"{n} {yr}", 4, col if i == 0 else MUTE, "silk", "r")
        fr.d.rectangle([82, yy, 82 + w, yy + 6], fill=col if i == 0 else RULE)
        fr.text((82 + w + 4) * S, yy * S + 6, f"{y_}Y {d_}D", 4, col)
    fr.text(80 * S - 30, 112 * S, "", 3, DIM)
    if 7 < t <= 12: fr.text(W // 2, 900, "MORE THAN 3 YEARS YOUNGER THAN VETTEL", 4, ACC, anchor="c", chars=(t - 7) * 26)
    if t > 12:
        fl = flag("it", 16, 12); fr.g.paste(fl, (LW // 2 - 8, 108))
        fr.text(W // 2, 1000, "FIRST ITALIAN CHAMPION SINCE ALBERTO ASCARI, 1953", 4, INK, anchor="c", chars=(t - 13) * 30)

def s_numbers(fr, f, F):
    t = T(f); chapter_tag(fr, 8, "BY THE NUMBERS", t / 1.2)
    tiles = (("10", "WINS"), ("17", "PODIUMS"), ("8", "FASTEST IN QUALI"), ("427", "POINTS"))
    for i, (b, l) in enumerate(tiles):
        tile(fr, 22 + i * 51, 30, 46, 34, b, l, (t - .8 - i * .6) / .5, ACC)
    if t > 4:
        for r in range(NR):                                   # result strip: every race
            x = 14 + r * 9.6; k = (t - 4 - r * .12) / .3
            if k <= 0: continue
            fl = flag(FLAGS[r], 8, 6); fr.g.paste(fl, (int(x), 80))
            lab = RES[r]; col = ACC if lab == "W" else RED if lab == "DNF" else INK
            fr.text(int((x + 4) * S), 90 * S, lab, 3 if lab != "DNF" else 2, col, "ps2p" if lab == "W" else "silk", "c")
    if t > 8: fr.text(W // 2, 880, "AFTER 22 OF 23 RACES · ONLY TWO RACES WITHOUT POINTS", 4, MUTE, "silk", "c", chars=(t - 8) * 30)

def s_outro(fr, f, F):
    t = T(f)
    fl = flag("ae", 24, 18); fr.g.paste(fl, (LW // 2 - 12, 28))
    fr.text(W // 2, 420, "ONE RACE TO GO:", 5, MUTE, anchor="c", chars=t * 18)
    if t > 1: fr.text(W // 2, 520, "ABU DHABI · 6 DECEMBER", 6, INK, anchor="c", chars=(t - 1) * 18)
    if t > 3.5:
        im = car("Mercedes", 6); fr.sprite(im, W // 2 - im.size[0] // 2, 640)
    if t > 5: fr.text(W // 2, 880, "THE PIXEL PADDOCK", 7, ACC, anchor="c", chars=(t - 5) * 18)
    if t > 6.5: fr.text(W // 2, 980, "F1 DATA STORIES IN PIXELS · SUBSCRIBE", 4, MUTE, "silk", "c", chars=(t - 6.5) * 30)

# ------------------------------------------------------------------ assemble
def B(lines): return [(s, 5 if i == 0 else 4, ACC if i == 0 else INK, "ps2p") for i, s in enumerate(lines)]
n2 = {1: (B(["MELBOURNE: P2", "BEHIND RUSSELL"]), 4.0), 2: (B(["CHINA:", "FIRST F1 WIN"]), 4.5),
      3: (B(["JAPAN: WIN", "YOUNGEST EVER", "CHAMPIONSHIP LEADER"]) + [("AGED 19 YEARS, 7 MONTHS", 3, MUTE, "ps2p")], 5.0),
      4: (B(["MIAMI: WIN #3"]), 3.5), 5: (B(["CANADA: WIN #4"]), 3.5), 6: (B(["MONACO: WIN #5", "FIVE IN A ROW"]), 7.0)}
n3 = {7: (B(["BARCELONA:", "RETIRES FROM P2,", "4 LAPS FROM THE END"]), 5.5), 8: (B(["AUSTRIA: P3"]), 4.0),
      9: (B(["SILVERSTONE: POLE", "AND SPRINT WIN ...", "CAR FAILURE LATE ON"]) + [("FINISHES 15TH, NO POINTS", 3, RED, "ps2p")], 9.0)}
n6 = {10: (B(["SPA: WIN #6"]), 3.0), 12: (B(["ZANDVOORT: P2"]), 3.0), 13: (B(["MONZA: WIN #7", "FROM 19TH"]), 3.0),
      14: (B(["MADRID: WIN #8"]), 3.0), 15: (B(["BAKU: FROM 16TH", "TO 5TH"]), 3.0),
      16: (B(["VERSTAPPEN WINS", "3 OF THE NEXT 4"]), 6.0), 18: (B(["AUSTIN: WIN #9"]), 3.0)}
f2, F2 = chart_scene(2, "THE PERFECT START", 0, 6, 5.2, 2.0, n2, 5.0)
f3, F3 = chart_scene(3, "THE WOBBLE", 6, 9, 5.0, 1.5, n3, 6.0)
f6, F6 = chart_scene(6, "CLOSING IT OUT", 9, 19, 3.8, 1.5, n6, 2.0)
fm, Fm = s_monza(); fx, Fx = s_mexico()
SCENES = [dict(frames=int(9 * FPS), fn=s_cold, mood="tension"),
          dict(frames=int(7 * FPS), fn=s_title, mood="title"),
          dict(frames=int(17 * FPS), fn=s_rookie, mood="title", chapter="The rookie"),
          dict(frames=F2, fn=f2, mood="race", chapter="The perfect start"),
          dict(frames=F3, fn=f3, mood="tension", chapter="The wobble"),
          dict(frames=Fm, fn=fm, mood="finish", chapter="Monza: P19 to P1"),
          dict(frames=int(20 * FPS), fn=s_teammates, mood="race", chapter="Team-mate war"),
          dict(frames=F6, fn=f6, mood="race", chapter="Closing it out"),
          dict(frames=Fx, fn=fx, mood="podium", chapter="Mexico: champion"),
          dict(frames=int(17 * FPS), fn=s_record, mood="podium", chapter="The record"),
          dict(frames=int(13 * FPS), fn=s_numbers, mood="finish", chapter="By the numbers"),
          dict(frames=int(10 * FPS), fn=s_outro, mood="outro", chapter="One race to go")]
# sound beats
acc = 0; starts = []
for s in SCENES: starts.append(acc / FPS); acc += s["frames"]
beat(starts[0], .3); beat(starts[0], 1.4); beat(starts[0], 3.2, "big")
beat(starts[1], .6); beat(starts[1], 1.4)
for k in range(3): beat(starts[2], 4.6 + k * .5)
for sc, r0, spr, intro, notes in ((3, 0, 5.2, 2.0, n2), (4, 6, 5.0, 1.5, n3), (7, 9, 3.8, 1.5, n6)):
    r1 = max(notes) if notes else r0
    for r in range(r0 + 1, (6 if sc == 3 else 9 if sc == 4 else 19) + 1): beat(starts[sc], intro + (r - r0) * spr, "tick")
    for r in notes: beat(starts[sc], intro + (r - r0) * spr, "pop")
beat(starts[5], 2.6, "pop"); beat(starts[5], 4.2, "pop"); beat(starts[5], 7 + 18 / 53 * 18, "pop"); beat(starts[5], 7 + 50 / 53 * 18, "big")
for k in range(4): beat(starts[6], 3 + k * 3.2)
beat(starts[8], 9, "big")
for k in range(5): beat(starts[9], .8 + k * .7)
for k in range(4): beat(starts[10], .8 + k * .6)

if __name__ == "__main__":
    OUTD = f"{HERE}/../../longform/2026_antonelli_title"
    ch = render(SCENES, "antonelli_2026", OUTD, BEATS)
    for t, c in ch: print(f"{int(t // 60)}:{int(t % 60):02d} {c}")
