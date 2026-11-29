"""F1 TEAM DUEL: Ferrari qualifying head-to-head 2026, Leclerc vs Hamilton (rounds 1-22, up to Qatar).
Data: Jolpica (Ergast-compatible) qualifying results; Qatar times from OpenF1 session 11424. Sources: ../SOURCES_TEAMDUEL.md"""
import os, sys, json, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from teamduel import *

R = json.load(open(f"{HERE}/../data/teamduel_ferrari26/rows.json"))
FLAG = {1: "au", 2: "cn", 3: "jp", 4: "us", 5: "ca", 6: "mc", 7: "es", 8: "at", 9: "gb", 10: "be", 11: "hu", 12: "nl", 13: "it",
        14: "es", 15: "az", 16: "bh", 17: "sg", 18: "us", 19: "mx", 20: "br", 21: "us", 22: "qa"}
TAG = {1: "AUS", 2: "CHN", 3: "JPN", 4: "MIA", 5: "CAN", 6: "MON", 7: "BAR", 8: "AUT", 9: "GBR", 10: "BEL", 11: "HUN", 12: "NED",
       13: "ITA", 14: "MAD", 15: "AZE", 16: "BHR", 17: "SGP", 18: "USA", 19: "MEX", 20: "BRA", 21: "LVG", 22: "QAT"}
rows = []
for r in R:
    row = dict(rnd=r["rnd"], flag=FLAG[r["rnd"]], tag=TAG[r["rnd"]], pa=r["lp"], pb=r["hp"], win=r["win"], gap=r["gap"], seg=r["seg"])
    if r["rnd"] == 7: row.update(gap=None, note="NO TIME")       # LEC set no lap time in Q3 (classified P10)
    rows.append(row)
RED_F, GIALLO = (237, 17, 49), (255, 206, 0)       # Ferrari red / Ferrari shield yellow (Giallo Modena)
S = Season(rows, "LEC", "HAM", RED_F, GIALLO); S.total = 23
TEAMS.setdefault("FER_RED", livery("ED1131")); TEAMS.setdefault("FER_WHITE", livery("D7DCE2"))
S.title_cars = [("LEC", "FER_RED", "LECLERC"), ("HAM", "FER_RED", "HAMILTON")]   # both real red; names carry the colours
na = sum(r["win"] == "LEC" for r in rows); nb = len(rows) - na
med = statistics.median(abs(r["gap"]) for r in rows if r["gap"] is not None and r["seg"] == "Q3")
print("LEC", na, "HAM", nb, "median Q3 gap", round(med, 3))
hl = {10: [("0.002 S", GRN, 3), ("CLOSEST OF 2026", INK, 2)],
      19: [("HAM POLE", GRN, 2), ("1ST FOR FERRARI", INK, 2)],
      20: [("WET QUALI", INK, 2), ("HAM OUT IN Q2", RED, 2)]}
stats = [("AFTER 22 OF 23", MUT, 2), (f"LEC {na} : {nb} HAM", INK, 2), ("MEDIAN Q3 GAP", MUT, 2), (f"{med:.3f} S", GRN, 3),
         ("ABU DHABI", INK, 2), ("STILL TO COME", MUT, 2)]
title = [("F1 TEAM DUEL", "acc", 7), ("FERRARI", "ink", 13), ("QUALI 2026", "mute", 5)]
outro = [("F1 TEAM DUEL", "acc", 6), ("FERRARI", "ink", 11)]
if __name__ == "__main__":
    render(S, "teamduel_ferrari26", title, outro, hl, stats)
