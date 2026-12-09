import json,time,urllib.request,pathlib
NR=len(__import__('json').load(open('/home/claude/data/j26/races.json'))['MRData']['RaceTable']['Races'])  # all rounds of the season
out=pathlib.Path('/home/claude/data/j26');B="https://api.jolpi.ca/ergast/f1/2026"
for r in range(1,NR+1):
    p=out/f'lapsall_{r}.json'
    if p.exists(): continue
    laps={}
    off=0
    while True:
        for i in range(5):
            try: d=json.loads(urllib.request.urlopen(f"{B}/{r}/laps.json?limit=100&offset={off}",timeout=30).read())['MRData'];break
            except Exception as e: print(r,off,e,flush=True);time.sleep(8)
        tot=int(d['total'])
        for Lp in d['RaceTable']['Races'][0]['Laps'] if d['RaceTable']['Races'] else []:
            laps.setdefault(Lp['number'],[]).extend(Lp['Timings'])
        off+=100; time.sleep(0.7)
        if off>=tot: break
    p.write_text(json.dumps(laps)); print(r,len(laps),flush=True)
