import json, urllib.request, time, os, sys
B = "https://api.openf1.org/v1"; OUT = "/home/claude/data/speed26"
def get(q, tries=5):
    for k in range(tries):
        try: return json.load(urllib.request.urlopen(f"{B}/{q}", timeout=120))
        except Exception as e:
            time.sleep(3 + 3 * k)
    print("FAIL", q, flush=True); return None
S = get("sessions?year=2026"); json.dump(S, open(f"{OUT}/sessions.json", "w"))
S = [s for s in S if not s["session_name"].startswith("Day")]
for s in S:
    k = s["session_key"]; f = f"{OUT}/s{k}.json"
    if os.path.exists(f): continue
    laps = get(f"laps?session_key={k}") or []
    drv = get(f"drivers?session_key={k}") or []
    trap = max([l.get("st_speed") or 0 for l in laps] + [l.get("i1_speed") or 0 for l in laps] + [l.get("i2_speed") or 0 for l in laps] + [0])
    thr = max(250, trap - 30) if trap else 300
    cd = get(f"car_data?session_key={k}&speed>={thr}") or []
    cd = [dict(d=x["date"], n=x["driver_number"], v=x["speed"], g=x.get("n_gear"), t=x.get("throttle"), drs=x.get("drs")) for x in cd]
    json.dump(dict(session=s, laps=[dict(n=l["driver_number"], lap=l["lap_number"], st=l.get("st_speed"), i1=l.get("i1_speed"), i2=l.get("i2_speed"), ds=l.get("date_start"), pit=l.get("is_pit_out_lap")) for l in laps],
                   drivers=[dict(n=d["driver_number"], code=d["name_acronym"], team=d["team_name"], col=d["team_colour"]) for d in drv], thr=thr, cd=cd), open(f, "w"))
    print(s["session_key"], s["country_name"], s["session_name"], "laps", len(laps), "trap", trap, "cd>=", thr, len(cd), flush=True)
    time.sleep(1)
print("DONE", flush=True)
