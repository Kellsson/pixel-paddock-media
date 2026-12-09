import json,collections as C,statistics as S
NR=len(__import__('json').load(open('/home/claude/data/j26/races.json'))['MRData']['RaceTable']['Races'])  # all rounds of the season
D='/home/claude/data/j26/'
def L(n): return json.load(open(D+n))['MRData']
team=C.defaultdict(int); drv=C.defaultdict(list); tcnt=C.Counter()
fer_l1=[]
for r in range(1,NR+1):
    R=L(f'res_{r}.json')['RaceTable']['Races'][0]['Results']
    grid={x['Driver']['driverId']:int(x['grid']) for x in R}
    tm={x['Driver']['driverId']:x['Constructor']['name'] for x in R}
    code={x['Driver']['driverId']:x['Driver']['code'] for x in R}
    nstart=len(R)
    lap=L(f'laps_{r}.json')['RaceTable']['Races'][0]['Laps'][0]
    for t in lap['Timings']:
        d=t['driverId']; g=grid[d] or nstart  # pit lane -> back
        gain=g-int(t['position'])
        team[tm[d]]+=gain; drv[code[d]].append(gain); tcnt[tm[d]]+=1
        if tm[d]=='Ferrari': fer_l1.append((r,code[d],g,int(t['position'])))
print('LAP1 net gain per team (all rounds)')
for k,v in sorted(team.items(),key=lambda x:-x[1]): print(f'  {k:14} {v:+d}  ({tcnt[k]} starts)')
print('drivers top:')
for k,v in sorted(drv.items(),key=lambda x:-sum(x[1]))[:8]: print(' ',k,sum(v),len(v), 'gained in',sum(1 for g in v if g>0),'lost in',sum(1 for g in v if g<0))
print([x for x in fer_l1])
# quali H2H
qh=C.Counter(); qd=[]
for r in range(1,NR+1):
    q=L(f'q_{r}.json')['RaceTable']['Races']
    if not q: continue
    Q=q[0]['QualifyingResults']; f={x['Driver']['code']:x for x in Q if x['Constructor']['constructorId']=='ferrari'}
    p={k:int(v['position']) for k,v in f.items()}
    w=min(p,key=p.get); qh[w]+=1
    def best(x):
        for k in ('Q3','Q2','Q1'):
            if x.get(k): m,s=x[k].split(':') if ':' in x[k] else ('0',x[k]); return int(m)*60+float(s)
    # same session compare
    for k in ('Q3','Q2','Q1'):
        if f['LEC'].get(k) and f['HAM'].get(k):
            a,b=[ (lambda s:int(s.split(':')[0])*60+float(s.split(':')[1]))(f[c][k]) for c in ('LEC','HAM')]; qd.append((r,k,round(b-a,3)));break
    # pole?
print('QUALI H2H',qh); print('HAM-LEC gap same session',qd); print('median',S.median([x[2] for x in qd]))
