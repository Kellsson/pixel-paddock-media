"""Brake boards (300 / 200 / 100 m) for the heavy-braking corners of a track, stored in track.json.

Which corners: every place where a reference lap (e.g. the pole lap) brakes and loses >= 80 km/h (OpenF1 car_data).
Where: the boards count down to the next official corner position (track.json -> corners, from MultiViewer),
placed on the outside of that bend. Real boards are not in OSM, so the distances are to the official corner point
(stylised, but every board stands where a heavy braking zone really is).
Usage: brake_boards.py <track_dir> <location.json> <car_data.json> <lap_date_start ISO> <lap_duration s>
"""
import sys, json, datetime as dt
import numpy as np
TD, LOCF, CARF, T0s, LAP = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
T0 = dt.datetime.fromisoformat(T0s)
C = np.loadtxt(f"{TD}/centreline.csv", delimiter=",", skiprows=1)[:, 1:3]; n = len(C)
cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([C, C[:1]]), axis=0).T))]); LEN = cum[-1]
loc = json.load(open(LOCF)); car = json.load(open(CARF))
t = np.array([(dt.datetime.fromisoformat(x["date"]) - T0).total_seconds() for x in loc]); P = np.array([[x["x"], x["y"]] for x in loc]) * 0.1
last = int(np.argmin(np.hypot(*(C - P[np.argmin(np.abs(t))]).T))); s = []
for p in P:
    win = (last + np.arange(-30, 91)) % n; k = win[np.argmin(np.hypot(*(C[win] - p).T))]; s.append(cum[k]); last = k
s = np.array(s)
ct = np.array([(dt.datetime.fromisoformat(x["date"]) - T0).total_seconds() for x in car])
v = np.array([x["speed"] for x in car], float); br = np.array([x["brake"] for x in car])
T = json.load(open(f"{TD}/track.json")); corners = T["corners"]["list"]
k_ = np.gradient(np.unwrap(np.arctan2(*np.gradient(C, axis=0).T[::-1])))
out = []
for i in np.nonzero((br[1:] > 0) & (br[:-1] == 0))[0] + 1:
    j = i
    while j < len(br) - 1 and br[j] > 0: j += 1
    if not (0 <= ct[i] <= LAP) or v[i] - v[j] < 80: continue
    sb = float(np.interp(ct[i], t, s)) % LEN
    nxt = min(corners, key=lambda c: (c[1] - sb) % LEN)                  # next official corner after the brake point
    sc = nxt[1]; side = -1.0 if np.sum(k_[max(0, sc - 20):sc + 20]) > 0 else 1.0   # outside of the bend
    out.append(dict(corner=nxt[0], s_corner=int(sc), s_brake=int(sb), side=side, boards=[[d, int((sc - d) % LEN)] for d in (300, 200, 100)],
                    v_from=int(v[i]), v_to=int(v[j])))
    print(f"T{nxt[0]}: brake at s {sb:.0f} ({v[i]:.0f} -> {v[j]:.0f} km/h), corner at s {sc}, boards {[b[1] for b in out[-1]['boards']]}")
T["brake_boards"] = dict(source="heavy braking (>= 80 km/h) on the reference lap (OpenF1 car_data), boards = 300/200/100 m to the official corner position",
                         list=out)
T.setdefault("render_style", {})["brake_boards"] = out
json.dump(T, open(f"{TD}/track.json", "w"), indent=1)
