"""QUALI DUEL Qatar 2026: Russell (pole, 1:21.695, first Q3 run) vs Antonelli (1:21.823, final Q3 run).
OpenF1 session 11424. Facts + sources in ../SOURCES_DUEL.md"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duel
from duel import *
apply_brand()
from replay import INK, MUT, GRN, RED, YEL

HERE = os.path.dirname(os.path.abspath(__file__))
du = Duel(f"{HERE}/../data/2026_qatar_q", "RUS", "ANT")
du.track_m, du.car_m, du.zoom_px = 30, 18, 12
A, B = du.cars
# team mates share a team colour: ANT is drawn in silver so the overlay stays readable (not a livery claim)
TEAMS.setdefault("MER_SILVER", livery("C9CED3")); B["team"] = "MER_SILVER"
cA = lambda k: sum(A["secs"][:k]); cB = lambda k: sum(B["secs"][:k])
g1, g2, g3 = B["secs"][0] - A["secs"][0], B["secs"][1] - A["secs"][1], B["secs"][2] - A["secs"][2]   # + = RUS faster
print("sector gaps RUS vs ANT", round(g1, 3), round(g2, 3), round(g3, 3), "lap", round(B["lap"] - A["lap"], 3))
sec = lambda n, g: (f"S{n}: {'RUS' if g > 0 else 'ANT'}", f"-{abs(g):.3f} S", "RUS" if g > 0 else "ANT")

plan = [(-1.0, None), (40.0, 4.0), (62.0, 2.4), (76.0, 3.2), (A["lap"], 1.2)]
s1, s2 = sec(1, g1), sec(2, g2)
calls = [
    (max(cA(1), cB(1)) + .2, s1[2], [(s1[0], INK, 2), (s1[1], GRN, 2)], "up", max(cA(1), cB(1)) + 10),
    (44.0, "RUS", [("RUS GAINS", INK, 2), ("IN S2", GRN, 2)], "up", max(cA(2), cB(2))),
    (max(cA(2), cB(2)) + .2, s2[2], [(s2[0], INK, 2), (s2[1], GRN, 2)], "up"),
    (64.5, "ANT", [("ANT CLOSES IN", INK, 2), ("T13 - T16", GRN, 2)], "up", 75.0),
    (75.2, "RUS", [("MAIN STRAIGHT:", INK, 2), ("RUS PULLS AWAY", GRN, 2)], "up", A["lap"]),
    (A["lap"] + 1.0, "RUS", [("RUSSELL", INK, 2), (f"POLE BY {B['lap'] - A['lap']:.3f}", GRN, 2)], "down"),
    (A["lap"] + 3.2, "RUS", [("S2 DECIDED IT", INK, 2), (f"RUS -{g2:.3f} S", GRN, 2)], "down"),
]
calls = [c_ if c_[0] >= A["lap"] or len(c_) > 4 else c_ + (A["lap"],) for c_ in calls]
before = [dict(frames=110, brand=[("F1 QUALI", "acc", 11), ("DUEL", "acc", 11), ("QATAR 2026", "ink", 7)], logo=False, cars=900)]
after = [
    dict(frames=150, table=True, mood="podium"),
    dict(frames=110, mood="podium", note=[("ANT TOPPED", INK, 2), ("ALL 3 PRACTICES", GRN, 2), ("RUS TOOK POLE", INK, 2)]),
    dict(frames=110, mood="podium", note=[("RUS: 6TH POLE", GRN, 2), ("OF 2026", INK, 2), ("MERCEDES", INK, 2), ("FRONT ROW", GRN, 2)]),
    dict(frames=140, brand=[("F1 QUALI", "acc", 9), ("DUEL", "acc", 9), ("QATAR 2026", "ink", 5)], follow=True),
]

if __name__ == "__main__":
    render_duel(du, plan, "duel_2026_qatar", before, after, calls, mood_split=62.0, hold_s=6.0)
