"""Short (9:16): ANTONELLI'S TITLE JOURNEY 2026 in ~60 s. Same data/sources as the long-form video
(longform/2026_antonelli_title/SOURCES.md). Safe zone: nothing important below y=172 (logical) or right of x=129."""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longform as LF
LF.set_canvas(1080, 1920)
from longform import *
from longform import W, H, LW, LH

D = json.load(open(f"{HERE}/../data/longform_ant26/season.json"))
NR, RT = 22, 19                                     # chart runs to Mexico (round 19)
FLAGS = ["au", "cn", "jp", "us", "ca", "mc", "es", "at", "gb", "be", "hu", "nl", "it", "es", "az", "bh", "sg", "us", "mx", "br", "us", "qa"]
COL = {"ANT": (39, 244, 210), "RUS": (194, 200, 204), "VER": (92, 128, 240), "HAM": (237, 40, 60)}
PTS = {c: [0] for c in COL}
for r in range(NR):
    st = {x["Driver"]["code"]: float(x["points"]) for x in D["standings"][r][0]["DriverStandings"]}
    for c in COL: PTS[c].append(st.get(c, PTS[c][-1]))
RES = []
for r in range(NR):
    a = {x["Driver"]["code"]: x for x in D["results"][r][0]["Results"]}["ANT"]
    RES.append("W" if a["position"] == "1" else "DNF" if a["status"] not in ("Finished",) and not a["status"].startswith("+") else int(a["position"]))

X0, X1, Y0, Y1, YM = 20, 100, 30, 118, 400
rx = lambda r: X0 + (X1 - X0) * r / RT
ry = lambda p: Y1 - (Y1 - Y0) * p / YM
SX0, SX1 = 6, 129

def chart(fr, upto):
    d = fr.d
    for p in (0, 100, 200, 300, 400):
        y = int(ry(p)); d.line([(X0, y), (SX1 - 1, y)], fill=(34, 31, 26)); fr.text((X0 - 2) * S, y * S - 12, str(p), 4, DIM, "silk", "r")
    for r in range(RT):                                           # result squares per round
        if r + 1 > upto + .01: break
        x = int(rx(r + 1)) - 2; lab = RES[r]
        col = ACC if lab == "W" else RED if lab == "DNF" else INK if lab <= 3 else DIM
        d.rectangle([x, Y1 + 4, x + 3, Y1 + 7], fill=col)
    fr.text(X0 * S, (Y1 + 10) * S, "WIN", 4, ACC, "silk"); fr.text((X0 + 14) * S, (Y1 + 10) * S, "PODIUM", 4, INK, "silk")
    fr.text((X0 + 36) * S, (Y1 + 10) * S, "DNF", 4, RED, "silk")
    n = int(upto); u = upto - n; heads = []
    for c in ("HAM", "VER", "RUS", "ANT"):
        pts = [(rx(r), ry(PTS[c][r])) for r in range(n + 1)]
        if n < RT and u > 0: pts.append((lerp(rx(n), rx(n + 1), u), lerp(ry(PTS[c][n]), ry(PTS[c][n + 1]), u)))
        if len(pts) > 1: d.line(pts, fill=COL[c] if c == "ANT" else mix(COL[c], PAPER, .25), width=2 if c == "ANT" else 1)
        hx, hy = pts[-1]; d.rectangle([hx - 1, hy - 1, hx + 1, hy + 1], fill=COL[c])
        val = int(round(lerp(PTS[c][n], PTS[c][min(RT, n + 1)], u))); heads.append([hy * S - 12, hx, c, val])
    heads.sort(); prev = -999                                        # stack labels so they never overlap
    for h_ in heads:
        h_[0] = max(h_[0], prev + 34); prev = h_[0]
        fr.text((h_[1] + 3) * S, h_[0], f"{h_[2]} {h_[3]}", 4, COL[h_[2]], "silk")
    r = min(RT, int(round(upto)))
    if r >= 1:
        p2 = max(PTS[c][r] for c in COL if c != "ANT"); lead = PTS["ANT"][r] - p2
        if lead > 0:
            x = rx(r) - 4; y1, y2 = ry(PTS["ANT"][r]), ry(p2)
            d.line([(x, y1), (x, y2)], fill=ACC); fr.text((x - 2) * S, ((y1 + y2) / 2) * S - 16, f"+{int(lead)}", 4, ACC, anchor="r")

def beat_box(fr, fl, lines, k):
    """top fact box: flag + up to 3 lines, slides in"""
    if k <= 0: return
    kk = ease(k); y0 = 134; th = sum(p * 7 for t, p, c in lines) + 22 * (len(lines) - 1)   # text block height (full res)
    h = max(th // S, 12) + 10; x0 = int(SX0 + (1 - kk) * 30); bw = SX1 - 1 - SX0
    fr.d.rectangle([x0, y0, x0 + bw, y0 + h], fill=PAPER, outline=ACC)
    tw_ = max(fr.text_w(t, p) for t, p, c in lines); gw = tw_ + (20 * S if fl else 0)
    gx = (x0 + bw / 2) * S - gw / 2                                   # centred group: flag + lines
    if fl: fr.g.paste(flag(fl, 16, 12), (int(gx / S), y0 + h // 2 - 6))
    yy = (y0 + h / 2) * S - th / 2
    for i, (t, p, c) in enumerate(lines):
        fr.text(gx + (20 * S if fl else 0), yy, t, p, c, chars=len(t) * min(1, k * 1.8)); yy += p * 7 + 22
    if len(lines) == 1: pass

# per-round durations (s): beat rounds get time for their fact box
BEATS = {2: ("cn", [("CHINA", 5, ACC), ("FIRST F1 WIN", 4, INK)]),
         6: ("mc", [("MONACO", 5, ACC), ("5 WINS IN A ROW", 4, INK)]),
         7: ("es", [("BARCELONA", 5, RED), ("OUT FROM P2,", 4, INK), ("4 LAPS FROM END", 4, INK)]),
         9: ("gb", [("SILVERSTONE", 5, RED), ("POLE, THEN CAR", 4, INK), ("FAILURE: P15", 4, INK)]),
         13: ("it", [("MONZA", 5, ACC), ("30-PLACE PENALTY", 4, INK), ("P19 -> WIN", 4, ACC)]),
         17: ("sg", [("VERSTAPPEN", 5, COL["VER"]), ("BACK-TO-BACK", 4, INK), ("WINS", 4, INK)]),
         19: ("mx", [("MEXICO", 5, ACC), ("P3 IS ENOUGH", 4, INK)])}
DUR = [2.8 if r in BEATS else .9 for r in range(1, RT + 1)]
T0 = [0.0]
for dd in DUR: T0.append(T0[-1] + dd)          # T0[r-1] = time round r starts animating

def round_at(t):                               # float round position for chart time t
    for r in range(RT):
        if t < T0[r + 1]: return r + min(1, (t - T0[r]) / min(.8, DUR[r]))
    return RT

def s_hook(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 300, "THE YOUNGEST", 7, INK, anchor="c", chars=t * 22)
    fr.text(W // 2, 400, "F1 CHAMPION EVER", 7, INK, anchor="c", chars=max(0, t - .5) * 22)
    if t > 1.6: fr.text(W // 2, 580, "20 YEARS", 11, ACC, anchor="c", chars=(t - 1.6) * 12)
    if t > 2.5: fr.text(W // 2, 700, "68 DAYS", 11, ACC, anchor="c", chars=(t - 2.5) * 12)
    im = car("Mercedes", 9)
    if t > 3.2: fr.sprite(im, W // 2 - im.size[0] // 2, int(880 + 200 * (1 - ease((t - 3.2) / .8))))

def s_title(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 300, "F1 TITLE", 10, ACC, anchor="c", chars=t * 14)
    fr.text(W // 2, 420, "JOURNEY", 10, ACC, anchor="c", chars=max(0, t - .4) * 14)
    if t > .9: fr.text(W // 2, 560, "ANTONELLI 2026", 6, INK, anchor="c", chars=(t - .9) * 20)
    if t > 1.4: fr.g.paste(flag("it", 18, 13), (LW // 2 - 9, 82))
    im = car("Mercedes", 10); fr.sprite(im, W // 2 - im.size[0] // 2, 860)

def s_chart(fr, f, F):
    t = f / FPS - 1.0
    up = round_at(max(0, t))
    rnow = max(1, min(RT, int(math.ceil(up - 1e-6)) or 1))
    fr.text(SX0 * S + 8, 12 * S, "DRIVERS' POINTS", 4, INK)
    fr.text(SX1 * S - 8, 12 * S, f"ROUND {rnow}/23", 4, ACC, anchor="r")
    fr.d.line([(SX0 + 1, 19), (SX1 - 2, 19)], fill=RULE)
    chart(fr, up)
    for r, (fl, lines) in BEATS.items():
        ts = T0[r - 1] + .5
        if ts <= t < T0[r] + (1.2 if r == RT else .3): beat_box(fr, fl, lines, (t - ts) / .4)

def s_maths(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 150, "AFTER MEXICO", 7, INK, anchor="c")
    if t < 3.6:
        k = ease(t / 1.2)
        for i, (lab, val, col) in enumerate((("HIS LEAD", 119, ACC), ("STILL TO WIN", 100, INK))):
            y = 50 + i * 34; w = int(100 * val / 119 * k)
            fr.d.rectangle([SX0 + 10, y, SX0 + 10 + w, y + 9], fill=col if i == 0 else RULE)
            fr.text((SX0 + 10) * S, (y - 8) * S, lab, 6, MUTE, "silk"); fr.text((SX0 + 10) * S, (y + 12) * S, f"{int(val * k)} PTS", 5, col)
        if t > 1.6: fr.text(W // 2, 1060, "4 RACES x 25 = 100", 4, MUTE, anchor="c", chars=(t - 1.6) * 24)
        return
    tt = t - 3.6; k = ease(tt / .6)
    fr.text(W // 2, 420, "P3 IN MEXICO", 6, INK, anchor="c", chars=tt * 18)
    if tt > .6: fr.text(W // 2, 560, "WORLD", 10, ACC, anchor="c", chars=(tt - .6) * 14)
    if tt > 1.0: fr.text(W // 2, 680, "CHAMPION", 10, ACC, anchor="c", chars=(tt - 1.0) * 14)
    if tt > 1.8: fr.text(W // 2, 840, "4 RACES TO SPARE", 5, MUTE, anchor="c", chars=(tt - 1.8) * 20)
    rr = np.random.default_rng(int(f))
    for _ in range(int(60 * k)):
        x = int(rr.integers(0, LW)); y = int((rr.integers(0, 170) + f * 1.5) % 170)
        fr.d.point((x, y), fill=[ACC, COL["ANT"], INK, YEL][int(rr.integers(0, 4))])

def s_record(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 170, "AGE AT FIRST", 6, INK, anchor="c"); fr.text(W // 2, 240, "F1 TITLE", 6, INK, anchor="c")
    rows = [("ANTONELLI", 20, 68, COL["ANT"]), ("VETTEL", 23, 134, INK), ("HAMILTON", 23, 300, INK), ("ALONSO", 24, 58, INK), ("VERSTAPPEN", 24, 73, INK)]
    for i, (n, y_, d_, col) in enumerate(rows):
        t0 = .4 + i * .5
        if t < t0: continue
        k = ease((t - t0) / .8); yy = 52 + i * 21; w = int((y_ + d_ / 365.25 - 18) / 7 * 95 * k)
        fr.text((SX0 + 8) * S, (yy - 7) * S, n, 4, col if i == 0 else MUTE, "silk")
        fr.d.rectangle([SX0 + 8, yy, SX0 + 8 + w, yy + 7], fill=col if i == 0 else RULE)
        fr.text((SX0 + 8 + w + 3) * S, yy * S + 6, f"{y_}Y {d_}D", 4, col)
    if t > 4: fr.text(W // 2, 1200, "FIRST ITALIAN CHAMPION", 4, INK, anchor="c", chars=(t - 4) * 24)
    if t > 4.6: fr.text(W // 2, 1260, "SINCE ASCARI, 1953", 4, ACC, anchor="c", chars=(t - 4.6) * 24)

def s_numbers(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 220, "HIS 2026 SO FAR", 5, MUTE, "silk", "c")
    for i, (b, l) in enumerate((("10", "WINS"), ("17", "PODIUMS"), ("427", "POINTS"))):
        tile(fr, 20, 40 + i * 38, 95, 32, b, l, (t - .3 - i * .4) / .4, ACC)
    if t > 2: fr.text(W // 2, 1300, "AFTER 22 OF 23 RACES", 4, MUTE, "silk", "c")

def s_outro(fr, f, F):
    t = f / FPS
    fr.g.paste(flag("ae", 24, 18), (LW // 2 - 12, 40))
    fr.text(W // 2, 560, "LAST RACE:", 5, MUTE, anchor="c", chars=t * 18)
    if t > .6: fr.text(W // 2, 660, "ABU DHABI", 7, INK, anchor="c", chars=(t - .6) * 18)
    if t > 1.2: fr.text(W // 2, 760, "6 DECEMBER", 5, INK, anchor="c", chars=(t - 1.2) * 18)
    if t > 2: fr.text(W // 2, 1000, "THE PIXEL PADDOCK", 5, ACC, anchor="c", chars=(t - 2) * 20)

def s_follow(fr, f, F):
    t = f / FPS; k = ease(t / 1.2)
    im = car("Mercedes", 7); fr.sprite(im, W // 2 - im.size[0] // 2, int(260 + 30 * (1 - k)))
    if t > .5: fr.text(W // 2, 560, "FOLLOW", 7, INK, anchor="c", chars=(t - .5) * 14)
    if t > 1.1: fr.text(W // 2, 660, "FOR MORE F1 STORIES", 4, MUTE, anchor="c", chars=(t - 1.1) * 22)
    if t > 1.8: fr.text(W // 2, 740, "IN PIXELS", 4, MUTE, anchor="c", chars=(t - 1.8) * 22)
    if t > 2.6: fr.text(W // 2, 900, "THE PIXEL PADDOCK", 5, ACC, anchor="c", chars=(t - 2.6) * 18)

CH = T0[-1] + 1.0 + 1.6
SC = [dict(frames=int(4.6 * FPS), fn=s_hook, mood="tension"), dict(frames=int(3.4 * FPS), fn=s_title, mood="title"),
      dict(frames=int(CH * FPS), fn=s_chart, mood="race"), dict(frames=int(6.6 * FPS), fn=s_maths, mood="podium"),
      dict(frames=int(7.0 * FPS), fn=s_record, mood="podium"),
      dict(frames=int(5.0 * FPS), fn=s_follow, mood="outro")]
st = [0]
for s in SC: st.append(st[-1] + s["frames"] / FPS)
BT = [(st[0] + .2, "pop"), (st[0] + 1.6, "big"), (st[1] + .2, "pop")]
for r in range(1, RT + 1): BT.append((st[2] + 1.0 + T0[r - 1], "tick"))
for r in BEATS: BT.append((st[2] + 1.0 + T0[r - 1] + .5, "pop"))
BT += [(st[3] + 4.2, "big")] + [(st[4] + .4 + i * .5, "tick") for i in range(5)]

if __name__ == "__main__":
    render(SC, "short_ant26_journey", f"{HERE}/../journeys/2026_antonelli", BT)
