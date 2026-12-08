"""F1 QUALI GAPS: Abu Dhabi 2026 Q3 top 10 on track (OpenF1 session 11432). Sources: ../SOURCES_GAPS.md"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quali_gaps import *
R = f"{os.path.dirname(os.path.abspath(__file__))}/../data/2026_abudhabi_q"
D = {d["driver_number"]: d for d in json.load(open(f"{R}/drivers.json"))}
res = sorted([x for x in json.load(open(f"{R}/session_result.json")) if x["position"] and x["position"] <= 10], key=lambda x: x["position"])
rows = [(x["position"], D[x["driver_number"]]["name_acronym"], round(x["duration"][2] - res[0]["duration"][2], 3), D[x["driver_number"]]["team_colour"]) for x in res]
print(rows)
TEAMS_ = {D[x["driver_number"]]["name_acronym"]: D[x["driver_number"]]["team_name"] for x in res}
G = Gaps(R, "HAD", "ANT", rows, TEAMS_); G.sub = "ABU DHABI 2026"; G.pole_time = "1:23.956"; G.track_draw = 15.0
for c in G.cars: print(c["pos"], c["code"], c["gap"], round(c["m"], 1), c["lat"], c["lib"])
title = [("F1 QUALI", "acc", 11), ("GAPS", "acc", 11), ("ABU DHABI 2026", "ink", 6)]
outro = [("F1 QUALI", "acc", 9), ("GAPS", "acc", 9), ("ABU DHABI 2026", "ink", 4)]
notes = [("MAIDEN POLE FOR HADJAR", GRN), ("ONLY 1:23 OF THE WEEKEND", INK)]
if __name__ == "__main__":
    render(G, "gaps_2026_abudhabi", title, outro, notes)
