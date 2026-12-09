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
        fr.text(W // 2, 330, rk, 12, ACC, anchor="c")
        im = car(LIB.get(r["team"], r["team"]), 18)                   # car flies in from the bottom
        y = int(470 + 500 * (1 - ease(min(1, t / .45))))
        fr.sprite(im, W // 2 - im.size[0] // 2, y)
        k = ease(min(1, max(0, t - .25) / .9)); v = int(round(300 + (r["v"] - 300) * k)) if k < 1 else r["v"]
        fr.text(W // 2, 915, str(v), 20, YEL if k < 1 else INK, anchor="c")
        fr.text(W // 2, 1070, "KM/H", 6, MUTE, anchor="c")
        # speed bar 300..365
        x0, x1, yb = 14, 121, 141
        fr.d.rectangle([x0, yb, x1, yb + 5], outline=RULE)
        w = int((x1 - x0 - 2) * (v - 300) / 65); fr.d.rectangle([x0 + 1, yb + 1, x0 + 1 + max(0, w), yb + 3], fill=col)
        fr.d.rectangle([x0 + 1, yb + 1, x0 + 1 + max(0, w), yb + 4], fill=col)
        if t > .5:
            fr.text(W // 2, 1220, r["code"], 10, col, anchor="c", chars=(t - .5) * 12)
            fr.text(W // 2, 1305, r["team"].upper().replace(" F1 TEAM", ""), 5, MUTE, anchor="c")
        if t > .9:
            fl = flag(FLAG.get(r["loc"], "us"), 16, 12); fr.g.paste(fl, (16, 170))
            fr.text(36 * S, 171 * S, f"{r['loc'].upper()} · {r['sess'].upper()}", 5, INK, chars=(t - .9) * 30)
            fr.text(36 * S, 177 * S, SRC[r["src"]], 4, MUTE, "silk")
    return fn

def s_board(fr, f, F):
    t = f / FPS
    fr.text(W // 2, 280, "TOP 10 · F1 2026", 7, ACC, anchor="c")
    for i, r in enumerate(rows):
        if t < .2 + i * .15: continue
        y = 400 + i * 92; col = COLS[r["code"]]
        rk = ("=" if r["tie"] else "") + str(r["rank"])
        fr.text(100, y, rk, 6, MUTE); fr.text(250, y, r["code"], 6, col)
        fr.g.paste(flag(FLAG.get(r["loc"], "us"), 12, 9), (62, y // S))
        fr.text(800, y, f"{r['v']}", 6, INK, anchor="r"); fr.text(920, y + 8, "KM/H", 3, DIM, "silk", "r")
    if t > 3: fr.text(W // 2, 1420, "ALL SESSIONS · CAR TELEMETRY + SPEED TRAPS", 3, DIM, "silk", "c")

def s_follow(fr, f, F):
    t = f / FPS; im = car("Mercedes", 18); fr.sprite(im, W // 2 - im.size[0] // 2, 300)
    if t > .4: fr.text(W // 2, 850, "FOLLOW", 9, INK, anchor="c", chars=(t - .4) * 14)
    if t > 1: fr.text(W // 2, 980, "FOR MORE F1 DATA", 5, MUTE, anchor="c", chars=(t - 1) * 22)
    if t > 2.4: fr.text(W // 2, 1300, "DATA: OPENF1 (CC BY-NC-SA 4.0)", 3, DIM, "silk", "c")
    if t > 1.8: fr.text(W // 2, 1120, "THE PIXEL PADDOCK", 6, ACC, anchor="c", chars=(t - 1.8) * 18)

SC = [dict(frames=int(3.4 * FPS), fn=s_title, mood="title")]
SC += [dict(frames=int(STEP * FPS) + (24 if r["rank"] == 1 else 0), fn=s_rank(r), mood="race" if r["rank"] > 3 else "finish") for r in order]
SC += [dict(frames=int(5.5 * FPS), fn=s_board, mood="podium"), dict(frames=int(3.6 * FPS), fn=s_follow, mood="outro")]
st = [0]
for s in SC: st.append(st[-1] + s["frames"] / FPS)
BT = [(st[0] + .3, "pop"), (st[0] + 1.0, "pop")]
for i in range(len(order)): BT += [(st[1 + i] + .05, "tick"), (st[1 + i] + 1.15, "big" if order[i]["rank"] == 1 else "pop")]
BT += [(st[-3] + .2 + i * .15, "tick") for i in range(len(rows))]
if __name__ == "__main__":
    render(SC, "topspeed_2026", f"{HERE}/../speeds/2026", BT)
