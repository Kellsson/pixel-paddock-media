"""Short (9:16): THE FASTEST SPEEDS OF 2026 - every driver's single fastest measured speed of the season, all sessions
(OpenF1 car telemetry speed + speed traps / intermediate traps), countdown to #1. Sources: ../speeds/2026/SOURCES.md"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longform as LF
LF.set_canvas(1080, 1920)
from longform import *
from longform import W, H, LW, LH

V = json.load(open(f"{HERE}/../data/speed26/validated.json"))
V.sort(key=lambda r: -r["v"]); best = {}
for r in V:
    if r["code"] not in best: best[r["code"]] = r
ranked = sorted(best.values(), key=lambda r: -r["v"])
rank, rows = 0, []
for i, r in enumerate(ranked):
    if i == 0 or r["v"] < ranked[i - 1]["v"]: rank = i + 1
    if rank > 10: break
    tie = sum(1 for q in ranked if q["v"] == r["v"]) > 1
    rows.append(dict(r, rank=rank, tie=tie))
for r in rows: print(r["rank"], r["tie"], r["code"], r["team"], r["v"], r["loc"], r["sess"], r["src"])
LIB = {"Red Bull Racing": "Red Bull", "Haas F1 Team": "Haas", "Kick Sauber": "Audi"}
FLAG = {"Las Vegas": "us", "Mexico City": "mx", "Barcelona": "es", "Lusail": "qa", "Budapest": "hu", "Montréal": "ca"}
SRC = {"car": "CAR TELEMETRY", "st": "SPEED TRAP", "i1": "SPEED TRAP (I1)", "i2": "SPEED TRAP (I2)"}
COLS = {r["code"]: tuple(int((r["col"] or "CCCCCC")[k:k + 2], 16) for k in (0, 2, 4)) for r in rows}
order = list(reversed(rows))                       # countdown: slowest of the top 10 first
STEP = 2.6
NAME = {"ANT": ("KIMI", "ANTONELLI"), "HAD": ("ISACK", "HADJAR"), "GAS": ("PIERRE", "GASLY"), "LAW": ("LIAM", "LAWSON"),
        "HIR": ("RYO", "HIRAKAWA"), "BOR": ("GABRIEL", "BORTOLETO"), "OCO": ("ESTEBAN", "OCON"), "HUL": ("NICO", "HULKENBERG"),
        "LIN": ("ARVID", "LINDBLAD"), "BEA": ("OLIVER", "BEARMAN"), "LEC": ("CHARLES", "LECLERC")}   # Jolpica 2026 driver list

def s_title(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 360, "THE FASTEST", 9, INK, anchor="c", chars=t * 18)
    fr.text(W // 2, 490, "F1 SPEEDS", 12, ACC, anchor="c", chars=max(0, t - .5) * 16)
    fr.text(W // 2, 640, "OF 2026", 9, INK, anchor="c", chars=max(0, t - 1) * 16)
    if t > 1.5: fr.text(W // 2, 800, "EVERY SESSION. EVERY SENSOR.", 4, MUTE, anchor="c", chars=(t - 1.5) * 30)
    if t > 2.0: fr.text(W // 2, 880, "EACH DRIVER'S TOP SPEED", 4, MUTE, anchor="c", chars=(t - 2.0) * 30)
    im = car("Mercedes", 18)
    if t > .8: fr.sprite(im, W // 2 - im.size[0] // 2, int(990 + 300 * (1 - ease(min(1, (t - .8) / .8)))))

def s_rank(r):
    def fn(fr, f, F):
        t = f / FPS; col = COLS[r["code"]]
        rk = ("=" if r["tie"] else "#") + str(r["rank"])
        fr.text(W // 2, 262, "FASTEST F1 SPEEDS 2026", 5, MUTE, "silk", "c")
        fr.text(W // 2, 335, rk, 12, ACC, anchor="c")
        im = car(LIB.get(r["team"], r["team"]), 13)                   # car flies in from the bottom
        y = int(460 + 500 * (1 - ease(min(1, t / .45))))
        fr.sprite(im, W // 2 - im.size[0] // 2, y)
        k = ease(min(1, max(0, t - .25) / .9)); v = int(round(300 + (r["v"] - 300) * k)) if k < 1 else r["v"]
        fr.text(W // 2, 845, str(v), 20, YEL if k < 1 else INK, anchor="c")
        fr.text(W // 2, 1008, "KM/H", 6, MUTE, anchor="c")
        # speed bar 300..365
        x0, x1, yb = 14, 121, 135
        fr.d.rectangle([x0, yb, x1, yb + 5], outline=RULE)
        w = int((x1 - x0 - 2) * (v - 300) / 65); fr.d.rectangle([x0 + 1, yb + 1, x0 + 1 + max(0, w), yb + 3], fill=col)
        fr.d.rectangle([x0 + 1, yb + 1, x0 + 1 + max(0, w), yb + 4], fill=col)
        if t > .5:
            fn_, ln_ = NAME[r["code"]]
            fr.text(W // 2, 1150, fn_, 5, INK, anchor="c", chars=(t - .5) * 20)
            fr.text(W // 2, 1222, ln_, 8, col, anchor="c", chars=(t - .5) * 20)
            fr.text(W // 2, 1300, r["team"].upper().replace(" F1 TEAM", ""), 4, MUTE, anchor="c")
        if t > .9:
            fl = flag(FLAG.get(r["loc"], "us"), 16, 12); fr.g.paste(fl, (16, 173))
            fr.text(36 * S, 174 * S, f"{r['loc'].upper()} · {r['sess'].upper()}", 5, INK, chars=(t - .9) * 30)
            fr.text(36 * S, 180 * S, SRC[r["src"]], 4, MUTE, "silk")
    return fn

def s_board(fr, f, F):
    """Bar chart 340-365 km/h: solid = car telemetry, striped = speed trap."""
    t = f / FPS
    fr.text(W // 2, 262, "TOP 10 · F1 2026", 7, ACC, anchor="c")
    fr.text(W // 2, 335, "FASTEST SPEED PER DRIVER", 4, MUTE, "silk", "c")
    LO, HI = 340, 365; bx0, bx1 = 47, 95                       # logical px
    X = lambda v: bx0 + (bx1 - bx0) * (v - LO) / (HI - LO)
    y0, dy = 49, 10                                              # logical rows
    yax = y0 + len(rows) * dy + 1
    for v in range(LO, HI + 1, 5):                              # grid + axis labels
        x = int(X(v))
        for yy in range(y0 - 2, yax, 2): fr.d.point((x, yy), fill=RULE)
        if v % 10 == 0: fr.text(x * S, (yax + 2) * S, str(v), 3, DIM, "silk", "c")
    fr.d.line([bx0, yax, bx1, yax], fill=RULE)
    for i, r in enumerate(rows):
        k = ease(min(1, max(0, t - .2 - i * .12) / .7))
        if k <= 0: continue
        y = y0 + i * dy; col = COLS[r["code"]]
        dark = tuple(c // 2 for c in col)
        fr.text(44 * S, y * S + 6, NAME[r["code"]][1], 4, col, "ps2p", "r")
        x1 = int(bx0 + (X(r["v"]) - bx0) * k)
        fr.d.rectangle([bx0, y, x1, y + 6], fill=col)
        if r["src"] != "car":                                    # speed trap = striped bar
            for xx in range(bx0 + 1, x1, 3): fr.d.line([xx, y + 1, xx, y + 5], fill=dark)
        if k >= 1: fr.text((x1 + 2) * S, y * S + 6, str(r["v"]), 4, INK)
    if t > 2.2:                                                  # legend
        ly = yax + 9
        fr.d.rectangle([14, ly, 22, ly + 4], fill=MUTE)
        fr.text(25 * S, ly * S, "CAR TELEMETRY", 3, MUTE, "silk")
        fr.d.rectangle([70, ly, 78, ly + 4], fill=MUTE)
        for xx in range(71, 78, 3): fr.d.line([xx, ly + 1, xx, ly + 3], fill=DIM)
        fr.text(81 * S, ly * S, "SPEED TRAP", 3, MUTE, "silk")
    if t > 3: fr.text(W // 2, (yax + 19) * S, "ALL 2026 SESSIONS · KM/H", 3, DIM, "silk", "c")

def s_follow(fr, f, F):
    t = f / FPS; im = car("Mercedes", 18); fr.sprite(im, W // 2 - im.size[0] // 2, 300)
    if t > .4: fr.text(W // 2, 850, "FOLLOW", 9, INK, anchor="c", chars=(t - .4) * 14)
    if t > 1: fr.text(W // 2, 980, "FOR MORE F1 DATA", 5, MUTE, anchor="c", chars=(t - 1) * 22)
    if t > 2.4: fr.text(W // 2, 1300, "DATA: OPENF1 (CC BY-NC-SA 4.0)", 3, DIM, "silk", "c")
    if t > 1.8: fr.text(W // 2, 1120, "THE PIXEL PADDOCK", 6, ACC, anchor="c", chars=(t - 1.8) * 18)

SC = [dict(frames=int(3.4 * FPS), fn=s_title, mood="title")]
SC += [dict(frames=int(STEP * FPS) + (24 if r["rank"] == 1 else 0), fn=s_rank(r), mood="race" if r["rank"] > 3 else "finish") for r in order]
SC += [dict(frames=int(6.5 * FPS), fn=s_board, mood="podium"), dict(frames=int(3.6 * FPS), fn=s_follow, mood="outro")]
st = [0]
for s in SC: st.append(st[-1] + s["frames"] / FPS)
BT = [(st[0] + .3, "pop"), (st[0] + 1.0, "pop")]
for i in range(len(order)): BT += [(st[1 + i] + .05, "tick"), (st[1 + i] + 1.15, "big" if order[i]["rank"] == 1 else "pop")]
BT += [(st[-3] + .9 + i * .12, "tick") for i in range(len(rows))]
if __name__ == "__main__":
    render(SC, "topspeed_2026", f"{HERE}/../speeds/2026", BT)
