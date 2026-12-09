import json,collections as C
NR=len(__import__('json').load(open('/home/claude/data/j26/races.json'))['MRData']['RaceTable']['Races'])  # all rounds of the season
D='/home/claude/data/j26/'
def L(n): return json.load(open(D+n))['MRData']
races=L('races.json')['RaceTable']['Races']
for r in range(1,NR+1):
    rr=L(f'res_{r}.json')['RaceTable']['Races']
    if not rr: print(r,'no race');continue
    R=rr[0]; fer=[x for x in R['Results'] if x['Constructor']['constructorId']=='ferrari']
    win=R['Results'][0]
    s=' | '.join(f"{x['Driver']['code']} g{x['grid']}->P{x['positionText']} {x['points']}p {x['status'][:10]}" for x in fer)
    print(r,R['raceName'][:14],'win',win['Driver']['code'],':',s)
