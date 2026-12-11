"""Short (9:16): F1 CONSTRUCTORS 2026 - THE FIGHT FOR P3. McLaren vs Red Bull, points after each of the 23 rounds
(Jolpica constructor standings, sprints included) with the key moments. Sources: ../cons/2026/SOURCES.md"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longform as LF
LF.set_canvas(1080, 1920)
from longform import *
from longform import W, H, LW, LH
from PIL import Image, ImageDraw

D = f"{HERE}/../data/cons26"
MCL, RBR = [0.0], [0.0]
for r in range(1, 24):
    St = json.load(open(f"{D}/st{r}.json"))["MRData"]["StandingsTable"]["StandingsLists"][0]["ConstructorStandings"]
    p = {x["Constructor"]["name"]: float(x["points"]) for x in St}
    MCL.append(p["McLaren"]); RBR.append(p["Red Bull"])
assert (MCL[23], RBR[23]) == (484, 485)
MCL_ROAD = MCL[:23] + [486.0]                     # on the road, before Norris' 5 s penalty (P4 -> P5 = -2 pts)
C_M, C_R = (0xF4, 0x76, 0x00), (0x47, 0x81, 0xD7)
GP = {13: ("it", "MONZA"), 15: ("az", "BAKU"), 16: ("my", "SEPANG"), 18: ("us", "AUSTIN"), 19: ("mx", "MEXICO CITY"),
      22: ("qa", "LUSAIL"), 23: ("ae", "ABU DHABI")}
# beats: (round, hold seconds, headline, sub, sub colour)
BEATS = [(13, 2.7, "McLAREN +83", "BIGGEST LEAD OF THE SEASON", MUTE),
         (15, 2.7, "McLAREN 0 · RED BULL 33", "PIASTRI P13 · NORRIS DNF", MUTE),
         (16, 2.5, "RED BULL 35 · McLAREN 10", "VERSTAPPEN WINS AT SEPANG", MUTE),
         (18, 2.8, "LEVEL: 355-355", "83-POINT LEAD GONE IN 5 ROUNDS", MUTE),
         (19, 2.7, "RED BULL AHEAD", "FIRST TIME ON POINTS IN 2026", MUTE),
         (22, 2.7, "LEVEL AGAIN: 456-456", "ONE RACE TO GO", MUTE),
         (23, 2.9, "ON THE ROAD: McL P3", "McLAREN 486 · RED BULL 485", MUTE),
         (23.5, 3.4, "NORRIS 5 S PENALTY", "P4 TO P5 = -2 POINTS FOR McLAREN", RED)]
MOVE = .34                                         # s per round
# timeline of segments: (t0, t1, p0, p1, beat or None)
TL, t, p = [], 0.6, 1.0
for rnd, hold, *txt in BEATS:
    tgt = min(rnd, 23)
    if tgt > p: TL.append((t, t + (tgt - p) * MOVE, p, tgt, None)); t += (tgt - p) * MOVE; p = tgt
    hold += 1.0                                    # feedback: callouts stay a bit longer
    TL.append((t, t + hold, p, p, (rnd, hold, *txt))); t += hold
CHART_T = t + .4

def state(tt):
    p, beat, bt = 1.0, None, 0
    if tt < .6: return 1.0 * 0 + 1.0, None, 0, (tt / .6)
    for t0, t1, p0, p1, b in TL:
        if tt >= t0:
            p = p0 + (p1 - p0) * min(1, (tt - t0) / max(1e-6, t1 - t0)); beat, bt = (b, tt - t0) if b and tt < t1 else (None, 0)
    return p, beat, bt, 1.0

def view(p, tt):
    """axis range eases in as the fight tightens"""
    A = (1, 23, 0, 500); B = (9, 23, 150, 500); C = (16, 23.4, 300, 500)
    k1 = ease((p - 16.5) / 1.5); k2 = ease((p - 20.8) / 1.2)
    v = [lerp(a, b, k1) for a, b in zip(A, B)]
    return [lerp(a, b, k2) for a, b in zip(v, C)]

CX0, CX1, CY0, CY1 = 17, 113, 64, 142                # chart box in logical px

def draw_chart(fr, p, tt, pen):
    x0, x1, y0, y1 = view(p, tt)
    X = lambda r: CX0 + (CX1 - CX0) * (r - x0) / (x1 - x0)
    Y = lambda v: CY1 - (CY1 - CY0) * (v - y0) / (y1 - y0)
    step = 100 if y1 - y0 > 260 else 50
    for v in range(0, 501, step):
        if v < y0 - 1: continue
        y = int(round(Y(v)))
        for xx in range(CX0, CX1 + 1, 2): fr.d.point((xx, y), fill=RULE)
        fr.text((CX0 - 2) * S, y * S - 10, str(v), 3, DIM, "silk", "r")
    ks = 5 if x1 - x0 > 14 else 2 if x1 - x0 > 8 else 1
    for r in range(1, 24):
        if r < x0 - .01 or r > x1 + .01 or (23 - r) % ks: continue
        fr.text(int(X(r)) * S, (CY1 + 3) * S, f"R{r}", 3, DIM, "silk", "c")
    fr.d.line([CX0, CY1, CX1, CY1], fill=MUTE)
    ch = Image.new("RGBA", (LW, LH), (0, 0, 0, 0)); cd = ImageDraw.Draw(ch)
    pen_k = 0 if pen is None else pen
    for arr, col in ((RBR, C_R), (MCL, C_M)):
        pts = []
        for r in range(1, 24):
            if r > p + 1e-6: break
            v = arr[r]
            if arr is MCL and r == 23: v = lerp(486, 484, pen_k)
            pts.append((X(r), Y(v)))
        if p < 23 and int(p) < p:                          # partial segment towards next round
            r = int(p); a = arr[r]; b = arr[r + 1]; u = p - r
            pts.append((X(r + u), Y(a + (b - a) * u)))
        if len(pts) > 1: cd.line([(round(a), round(b)) for a, b in pts], fill=col + (255,), width=1)
        ex, ey = pts[-1]; cd.rectangle([round(ex) - 1, round(ey) - 1, round(ex) + 1, round(ey) + 1], fill=col + (255,))
    m = Image.new("L", (LW, LH), 0); ImageDraw.Draw(m).rectangle([CX0, CY0 - 3, CX1 + 2, CY1], fill=255)
    a = ch.split()[3]; a = Image.composite(a, m, m) if False else Image.fromarray((np.minimum(np.asarray(a), np.asarray(m))))
    fr.g.paste(ch.convert("RGB"), (0, 0), a)
    return X, Y

def vals(p, pen):
    r = int(p); u = p - r
    if r >= 23: return lerp(486, 484, pen or 0), RBR[23]
    return MCL[r] + (MCL[r + 1] - MCL[r]) * u, RBR[r] + (RBR[r + 1] - RBR[r]) * u

def s_title(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 300, "F1 CONSTRUCTORS 2026", 6, MUTE, "silk", "c", chars=t * 30)
    fr.text(W // 2, 380, "THE FIGHT", 10, INK, anchor="c", chars=max(0, t - .3) * 16)
    fr.text(W // 2, 500, "FOR P3", 12, ACC, anchor="c", chars=max(0, t - .7) * 12)
    for i, (team, col, nm) in enumerate((("McLaren", C_M, "McLAREN"), ("Red Bull", C_R, "RED BULL"))):
        k = ease((t - .9 - i * .25) / .6)
        if k <= 0: continue
        im = car(team, 14); x = (290 if i == 0 else 790) - im.size[0] // 2
        fr.sprite(im, x, int(720 + 260 * (1 - k)))
        if k >= 1: fr.text(290 if i == 0 else 790, 1140, nm, 5, col, anchor="c")
    if t > 1.7: fr.text(W // 2, 900, "VS", 7, MUTE, anchor="c")
    if t > 2.1: fr.text(W // 2, 1260, "ALL 23 ROUNDS · POINTS", 4, MUTE, "silk", "c", chars=(t - 2.1) * 30)

def s_chart(fr, f, F):
    tt = f / FPS
    p, beat, bt, _ = state(tt)
    pen = None
    if beat and beat[0] == 23.5: pen = ease(bt / .8)
    elif p >= 23 and tt > TL[-1][0]: pen = 1
    if tt >= TL[-1][0]: pen = ease((tt - TL[-1][0]) / .8)
    fr.text(W // 2, 262, "FIGHT FOR P3 · F1 2026", 6, MUTE, "silk", "c")
    vm, vr = vals(p, pen)
    lead = vm - vr
    fr.text(60, 330, "McLAREN", 4, C_M, "silk"); fr.text(60, 372, f"{int(round(vm))}", 7, C_M)
    fr.text(920, 330, "RED BULL", 4, C_R, "silk", "r"); fr.text(920, 372, f"{int(round(vr))}", 7, C_R, anchor="r")
    gtxt = "LEVEL" if abs(round(lead)) < 1 else f"{'McL' if lead > 0 else 'RBR'} +{int(round(abs(lead)))}"
    fr.text(W // 2 - 30, 340, "GAP", 3, DIM, "silk", "c"); fr.text(W // 2 - 30, 378, gtxt, 5, C_M if round(lead) >= 1 else C_R if round(lead) <= -1 else INK, anchor="c")
    fr.text(W // 2 - 30, 430, f"AFTER ROUND {min(23, int(p))}", 3, DIM, "silk", "c")
    X, Y = draw_chart(fr, p, tt, pen)
    if beat:
        rnd, hold, head, sub, sc = beat
        r = min(23, int(rnd)); cc, place = GP[r]
        x = int(round(X(r)))
        for yy in range(CY0 - 2, CY1, 3): fr.d.point((x, yy), fill=YEL)
        k = ease(bt / .35); kk = 1 - ease((bt - hold + .3) / .3)
        if k * kk > .05:
            y0 = 152; panel(fr, 6, y0, 116, y0 + int(26 * min(k, kk)))
            if bt > .3 and bt < hold - .25:
                fr.g.paste(flag(cc, 12, 9), (10, y0 + 3))
                fr.text(26 * S, (y0 + 3) * S + 4, f"R{r} · {place}", 3, MUTE, "silk")
                fr.text(10 * S, (y0 + 13) * S, head, 4, YEL if rnd != 23.5 else RED, chars=(bt - .3) * 40)
                fr.text(10 * S, (y0 + 19) * S + 2, sub, 4, INK if sc == MUTE else sc, "silk", chars=(bt - .5) * 45)

def s_final(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 262, "FINAL STANDINGS · F1 2026", 6, MUTE, "silk", "c")
    rows = [("3", "RED BULL", "Red Bull", C_R, 485), ("4", "McLAREN", "McLaren", C_M, 484)]
    for i, (pos, nm, team, col, pts) in enumerate(rows):
        k = ease((t - .2 - i * .35) / .5)
        if k <= 0: continue
        y = 360 + i * 380
        im = car(team, 9); fr.sprite(im, int(70 - 300 * (1 - k)), y)
        fr.text(330, y + 40, f"P{pos}", 7, ACC if i == 0 else MUTE)
        fr.text(330, y + 140, nm, 5, col)
        fr.text(930, y + 40, str(pts), 8, INK, anchor="r"); fr.text(930, y + 140, "PTS", 4, MUTE, "silk", "r")
    if t > 1.3: fr.text(W // 2, 1150, "BY ONE POINT", 8, YEL, anchor="c", chars=(t - 1.3) * 14)
    if t > 2.2: fr.text(W // 2, 1260, "AFTER 23 ROUNDS", 4, MUTE, "silk", "c", chars=(t - 2.2) * 30)

def s_follow(fr, f, F):
    t = f / FPS; im = car("Red Bull", 14); fr.sprite(im, W // 2 - im.size[0] // 2, 330)
    if t > .4: fr.text(W // 2, 850, "FOLLOW", 9, INK, anchor="c", chars=(t - .4) * 14)
    if t > 1: fr.text(W // 2, 980, "FOR MORE F1 DATA", 5, MUTE, anchor="c", chars=(t - 1) * 22)
    if t > 1.8: fr.text(W // 2, 1120, "THE PIXEL PADDOCK", 6, ACC, anchor="c", chars=(t - 1.8) * 18)
    if t > 2.4: fr.text(W // 2, 1300, "RESULTS: JOLPICA-F1 / FIA", 3, DIM, "silk", "c")

SC = [dict(frames=int(4.6 * FPS), fn=s_title, mood="title"), dict(frames=int(CHART_T * FPS), fn=s_chart, mood="race"),
      dict(frames=int(4.6 * FPS), fn=s_final, mood="podium"), dict(frames=int(3.6 * FPS), fn=s_follow, mood="outro")]
st = [0]
for s in SC: st.append(st[-1] + s["frames"] / FPS)
BT = [(st[0] + .4, "pop"), (st[0] + 1.0, "pop")]
for t0, t1, p0, p1, b in TL:
    if b: BT.append((st[1] + t0 + .3, "big" if b[0] == 23.5 else "pop"))
BT += [(st[2] + .2, "pop"), (st[2] + .55, "pop"), (st[2] + 1.3, "big")]
if __name__ == "__main__":
    render(SC, "cons_2026", f"{HERE}/../cons/2026", BT)
