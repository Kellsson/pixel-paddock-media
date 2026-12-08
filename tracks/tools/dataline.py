"""OpenF1 data line for a new track: one clean lap (lap 2 of a few cars, averaged along the lap) in the OpenF1 frame (metres),
s = 0 at the timing line. Usage: dataline.py <race_dir from fetch_start.py> <out dataline.csv> [driver acronyms...]
OpenF1 data is CC BY-NC-SA: the output stays local (git-ignored)."""
import numpy as np, json, sys, datetime as dt
from scipy.ndimage import median_filter, gaussian_filter1d
from scipy.spatial import cKDTree
D, out = sys.argv[1], sys.argv[2]; who = sys.argv[3:] or ["VER", "PIA", "NOR", "LEC"]
L = np.load(f"{D}/loc.npz"); T0 = dt.datetime.fromisoformat(open(f"{D}/T0.txt").read().strip())
dr = {x["name_acronym"]: x["driver_number"] for x in json.load(open(f"{D}/drivers.json"))}
laps = json.load(open(f"{D}/laps.json"))
lines = []
for c in who:
    n = dr[c]; ls = {x["lap_number"]: x for x in laps if x["driver_number"] == n and x["date_start"]}
    if 2 not in ls or 3 not in ls: continue
    a = (dt.datetime.fromisoformat(ls[2]["date_start"]) - T0).total_seconds(); b = (dt.datetime.fromisoformat(ls[3]["date_start"]) - T0).total_seconds()
    t, p = L[f"t{n}"], L[f"p{n}"] * 0.1; m = (t >= a) & (t <= b); p = p[m]
    if len(p) < 100: continue
    p = np.stack([median_filter(p[:, k], 5, mode="nearest") for k in (0, 1)], 1)
    seg = np.hypot(*np.diff(p, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.arange(0, cum[-1], 2.0); lines.append(np.stack([np.interp(s, cum, p[:, k]) for k in (0, 1)], 1)); print(c, round(cum[-1]))
ref = lines[0]; kd = cKDTree(ref); acc = np.zeros_like(ref); cnt = np.zeros(len(ref))
for q in lines:
    d, j = kd.query(q); ok = d < 15
    np.add.at(acc, j[ok], q[ok]); np.add.at(cnt, j[ok], 1)
C = np.where(cnt[:, None] > 0, acc / np.maximum(cnt, 1)[:, None], ref)
C = np.stack([gaussian_filter1d(C[:, k], 2, mode="wrap") for k in (0, 1)], 1)
seg = np.hypot(*np.diff(np.vstack([C, C[:1]]), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
s = np.arange(0, cum[-2], 1.0); Q = np.vstack([C, C[:1]])
R = np.stack([np.interp(s, cum, Q[:, k]) for k in (0, 1)], 1)
np.savetxt(out, np.column_stack([s, R]), delimiter=",", header="s_m,x_m,y_m", comments="", fmt=["%d", "%.2f", "%.2f"])
print("data line", out, "length", len(R), "m from", len(lines), "laps")
