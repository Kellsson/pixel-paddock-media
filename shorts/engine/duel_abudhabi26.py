"""QUALI DUEL Abu Dhabi 2026: Hadjar (pole, 1:23.956, first Q3 run) vs Antonelli (1:24.073).
OpenF1 qualifying session 05.12.26. Facts + sources in ../SOURCES_DUEL.md"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duel
from duel import *
apply_brand()
from replay import INK, MUT, GRN, RED, YEL

HERE = os.path.dirname(os.path.abspath(__file__))
du = Duel(f"{HERE}/../data/2026_abudhabi_q", "HAD", "ANT")
du.track_m, du.car_m, du.zoom_px = 30, 18, 12
A, B = du.cars
cA = lambda k: sum(A["secs"][:k]); cB = lambda k: sum(B["secs"][:k])
g1, g2, g3 = B["secs"][0] - A["secs"][0], B["secs"][1] - A["secs"][1], B["secs"][2] - A["secs"][2]   # + = HAD faster
print("sector gaps HAD vs ANT", round(g1, 3), round(g2, 3), round(g3, 3), "lap", round(B["lap"] - A["lap"], 3))
sec = lambda n, g: (f"S{n}: {'HAD' if g > 0 else 'ANT'}", f"-{abs(g):.3f} S", "HAD" if g > 0 else "ANT")

plan = [(-1.0, None), (30.0, 4.0), (54.5, 2.6), (78.0, 3.2), (A["lap"], 1.2)]   # lap time -> playback speed
s1, s2, s3 = sec(1, g1), sec(2, g2), sec(3, g3)
calls = [
    (max(cA(1), cB(1)) + .2, s1[2], [(s1[0], INK, 2), (s1[1], GRN, 2)], "up", max(cA(1), cB(1)) + 10),
    (max(cA(2), cB(2)) + .2, s2[2], [(s2[0], INK, 2), (s2[1], GRN, 2)], "up", max(cA(2), cB(2)) + 12),
    (A["lap"] + 1.0, "HAD", [("HADJAR", INK, 2), (f"POLE BY {B['lap'] - A['lap']:.3f}", GRN, 2)], "down"),
    (A["lap"] + 3.2, "HAD", [(s3[0], INK, 2), (s3[1], GRN, 2)], "down"),
]
calls = [c_ if c_[0] >= A["lap"] or len(c_) > 4 else c_ + (A["lap"],) for c_ in calls]
before = [dict(frames=110, brand=[("F1 QUALI", "acc", 11), ("DUEL", "acc", 11), ("ABU DHABI 2026", "ink", 7)], logo=False, cars=900)]
after = [
    dict(frames=150, table=True, mood="podium"),
    dict(frames=120, mood="podium", note=[("HADJAR:", INK, 2), ("FIRST F1 POLE", GRN, 2), ("FROM HIS FIRST", INK, 2), ("Q3 RUN", INK, 2)]),
    dict(frames=140, brand=[("F1 QUALI", "acc", 9), ("DUEL", "acc", 9), ("ABU DHABI 2026", "ink", 5)], follow=True),
]

if __name__ == "__main__":
    render_duel(du, plan, "duel_2026_abudhabi", before, after, calls, mood_split=54.5, hold_s=6.0)
