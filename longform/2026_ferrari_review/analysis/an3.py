import json,collections as C,statistics as S
NR=len(__import__('json').load(open('/home/claude/data/j26/races.json'))['MRData']['RaceTable']['Races'])  # all rounds of the season
D='/home/claude/data/j26/'
def L(n): return json.load(open(D+n))['MRData']
# pit lane time per team, relative to race median (removes pit-lane-length effect)
rel=C.defaultdict(list); n=C.Counter()
for r in range(1,NR+1):
    R=L(f'res_{r}.json')['RaceTable']['Races'][0]['Results']; tm={x['Driver']['driverId']:x['Constructor']['name'] for x in R}
    P=L(f'pit_{r}.json')['RaceTable']['Races']
    if not P: print('nopit',r);continue
    ps=[(p['driverId'],float(p['duration'])) for p in P[0]['PitStops'] if ':' not in p['duration']]
    med=S.median(d for _,d in ps)
    for d,t in ps:
        if t<med+5: rel[tm[d]].append(t-med); n[tm[d]]+=1
for k,v in sorted(rel.items(),key=lambda x:S.median(x[1])): print(f'{k:16} median {S.median(v):+.2f}s  n={len(v)}')
# sprints
sp=C.Counter()
for r in range(1,NR+1):
    s=L(f'spr_{r}.json')['RaceTable']['Races']
    if s:
        for x in s[0]['SprintResults']:
            if x['Constructor']['constructorId']=='ferrari': sp[x['Driver']['code']]+=float(x['points']); 
        print('sprint',r,[ (x['Driver']['code'],x['position']) for x in s[0]['SprintResults'] if x['Constructor']['constructorId']=='ferrari'])
print(sp)
