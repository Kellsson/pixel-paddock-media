"""Storyboard v3 data (full 2026 season, all Grands Prix, Jolpica) -> analysis/data_v3.json

1. lap-1 net places per team (grid vs position after lap 1; pit-lane start = last on the grid)
2. Ferrari lap-1 gain per race (both cars)
3. 'if every race ended after lap N': team points for N = 1..25 (top-10 25-18-15-12-10-8-6-4-2-1, no sprints)
   plus the real Grand Prix points (same scale, from the classification)
4. laps led per team; Ferrari laps led in races it did not win
5. quali head-to-head Leclerc vs Hamilton and the gap in the deepest shared session
6. constructors' standings (official, incl. sprints)
"""
import json, collections as C, statistics as st
D = '/home/claude/data/j26/'
L = lambda n: json.load(open(D + n))['MRData']
races = L('races.json')['RaceTable']['Races']; NR = len(races)
PTS = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]
out = dict(rounds=[dict(r=int(x['round']), name=x['raceName'].replace(' Grand Prix', ''), date=x['date']) for x in races])
lap1 = C.Counter(); ferr_l1 = []; ifN = {N: C.Counter() for N in range(1, 26)}; real = C.Counter()
led = C.Counter(); fer_led = C.Counter(); winners = {}
for r in range(1, NR + 1):
    R = L(f'res_{r}.json')['RaceTable']['Races'][0]['Results']
    tm = {x['Driver']['driverId']: x['Constructor']['name'] for x in R}; code = {x['Driver']['driverId']: x['Driver']['code'] for x in R}
    n = len(R); grid = {x['Driver']['driverId']: (int(x['grid']) if x['grid'] != '0' else n) for x in R}
    laps = json.load(open(D + f'lapsall_{r}.json')); last = max(int(k) for k in laps)
    p1 = {t['driverId']: int(t['position']) for t in laps['1']}
    g = 0
    for d, gp in grid.items():
        if d in p1:
            lap1[tm[d]] += gp - p1[d]
            if tm[d] == 'Ferrari': g += gp - p1[d]
    ferr_l1.append(dict(r=r, gain=g, cars=[(code[d], grid[d], p1.get(d)) for d in grid if tm[d] == 'Ferrari']))
    for N in ifN:
        for t in laps[str(min(N, last))]:
            p = int(t['position'])
            if p <= 10: ifN[N][tm[t['driverId']]] += PTS[p - 1]
    for x in R:
        if x['positionText'].isdigit() and int(x['position']) <= 10: real[tm[x['Driver']['driverId']]] += PTS[int(x['position']) - 1]
    winners[r] = tm[R[0]['Driver']['driverId']]
    for k, T in laps.items():
        for t in T:
            if t['position'] == '1':
                led[tm[t['driverId']]] += 1
                if tm[t['driverId']] == 'Ferrari': fer_led[r] += 1
out['lap1_team'] = lap1.most_common()
out['ferrari_lap1'] = ferr_l1
out['if_lap_N'] = {N: dict(ifN[N]) for N in ifN}
out['real_gp_points'] = dict(real)
out['laps_led'] = led.most_common()
out['ferrari_led_by_round'] = dict(fer_led)
out['ferrari_led_no_win'] = sum(v for r, v in fer_led.items() if winners[r] != 'Ferrari')
out['ferrari_wins'] = [r for r in winners if winners[r] == 'Ferrari']
# quali
h2h = C.Counter(); gaps = []
for r in range(1, NR + 1):
    Q = {x['Driver']['code']: x for x in L(f'q_{r}.json')['RaceTable']['Races'][0]['QualifyingResults'] if x['Constructor']['constructorId'] == 'ferrari'}
    if not {'LEC', 'HAM'} <= set(Q): continue
    h2h['LEC' if int(Q['LEC']['position']) < int(Q['HAM']['position']) else 'HAM'] += 1
    def sec(s):
        if not s: return None
        m, x = s.split(':'); return int(m) * 60 + float(x)
    for ses in ('Q3', 'Q2', 'Q1'):
        a, b = sec(Q['HAM'].get(ses)), sec(Q['LEC'].get(ses))
        if a and b: gaps.append(dict(r=r, session=ses, ham_minus_lec=round(a - b, 3))); break
out['quali_h2h'] = dict(h2h); out['quali_gaps'] = gaps
out['quali_median_gap'] = round(st.median(g['ham_minus_lec'] for g in gaps), 4)
cs = json.load(open(D + 'cs.json'))['MRData']['StandingsTable']['StandingsLists'][0]
out['constructors'] = [(x['Constructor']['name'], int(float(x['points'])), int(x['wins'])) for x in cs['ConstructorStandings']]
out['constructors_round'] = int(cs['round'])
json.dump(out, open(__file__.replace('an5.py', 'data_v3.json'), 'w'), indent=1)
print('rounds', NR, '| lap-1 team', out['lap1_team'][:4], '... Mercedes', dict(lap1)['Mercedes'])
for N in (1, 2, 3, 4, 5, 10, 15, 25): print(f'if after lap {N}: MER {ifN[N]["Mercedes"]} FER {ifN[N]["Ferrari"]} gap {ifN[N]["Mercedes"] - ifN[N]["Ferrari"]}')
print('real GP points MER', real['Mercedes'], 'FER', real['Ferrari'])
print('laps led', out['laps_led'][:5], '| Ferrari led without winning:', out['ferrari_led_no_win'], 'wins', out['ferrari_wins'])
print('quali', out['quali_h2h'], 'median HAM-LEC', out['quali_median_gap'], 'n', len(gaps)); print('constructors', out['constructors'][:4])
