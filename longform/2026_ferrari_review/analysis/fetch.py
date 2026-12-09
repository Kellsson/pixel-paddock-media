import json,time,urllib.request,pathlib,sys
NR=len(__import__('json').load(open('/home/claude/data/j26/races.json'))['MRData']['RaceTable']['Races'])  # all rounds of the season
out=pathlib.Path('/home/claude/data/j26');B="https://api.jolpi.ca/ergast/f1/2026"
def get(path,name):
    p=out/name
    if p.exists(): return
    for i in range(4):
        try: p.write_bytes(urllib.request.urlopen(f"{B}/{path}",timeout=30).read()); break
        except Exception as e: print(name,e); time.sleep(5)
    time.sleep(0.6)
get("races.json?limit=30","races.json")
get("driverstandings/1.json","ds.json")
for r in range(1,NR+1):
    get(f"{r}/results.json?limit=40",f"res_{r}.json")
    get(f"{r}/qualifying.json?limit=40",f"q_{r}.json")
    get(f"{r}/sprint.json?limit=40",f"spr_{r}.json")
    get(f"{r}/pitstops.json?limit=200",f"pit_{r}.json")
    get(f"{r}/laps.json?limit=2000",f"laps_{r}.json")
    print(r,flush=True)
