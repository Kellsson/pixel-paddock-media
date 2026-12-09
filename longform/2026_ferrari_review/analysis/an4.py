import json,collections as C
NR=len(__import__('json').load(open('/home/claude/data/j26/races.json'))['MRData']['RaceTable']['Races'])  # all rounds of the season
D='/home/claude/data/j26/'
def L(n): return json.load(open(D+n))['MRData']
PTS=[25,18,15,12,10,8,6,4,2,1]
FR=[0,0.02,0.1,0.25,0.5,0.75,0.9,1.0]
curve={f:C.Counter() for f in FR}; led=C.Counter(); ledd=C.Counter(); tot=0; ferlead=[]
for r in range(1,NR+1):
    R=L(f'res_{r}.json')['RaceTable']['Races'][0]['Results']; tm={x['Driver']['driverId']:x['Constructor']['name'] for x in R}
    code={x['Driver']['driverId']:x['Driver']['code'] for x in R}
    laps=json.load(open(D+f'lapsall_{r}.json')); N=max(int(k) for k in laps)
    for k,T in laps.items():
        for t in T:
            if t['position']=='1': led[tm[t['driverId']]]+=1; ledd[code[t['driverId']]]+=1
            if t['position']=='1' and tm[t['driverId']]=='Ferrari': ferlead.append(r)
    tot+=N
    for f in FR:
        if f==1.0:
            for x in R:
                if x['positionText'].isdigit() and int(x['position'])<=10: curve[f][tm[x['Driver']['driverId']]]+=PTS[int(x['position'])-1]
            continue
        lap=str(max(1,round(f*N)))
        for t in laps[lap]:
            p=int(t['position'])
            if p<=10: curve[f][tm[t['driverId']]]+=PTS[p-1]
print('laps total',tot); print('laps led',led.most_common()); print('drivers',ledd.most_common(8))
fl=C.Counter(ferlead); print('ferrari led laps per round',sorted(fl.items()))
for f in FR: print(f, curve[f]['Mercedes'],curve[f]['Ferrari'], curve[f]['Mercedes']-curve[f]['Ferrari'])
