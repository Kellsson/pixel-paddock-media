import json, glob, datetime as dt, collections
SES = {}; best = []       # validated records
def ts(s): return dt.datetime.fromisoformat(s).timestamp()
for f in glob.glob('s1*.json'):
    S = json.load(open(f)); s = S['session']
    if not S['laps'] and not S['cd']: continue
    D = {d['n']: d for d in S['drivers']}
    by = collections.defaultdict(list)
    for x in S['cd']: by[x['n']].append((ts(x['d']), x['v'], x))
    for n, arr in by.items():
        arr.sort()
        # run length of identical consecutive values (frozen data shows up as long plateaus)
        rl = [1] * len(arr)
        i = 0
        while i < len(arr):
            j = i
            while j + 1 < len(arr) and arr[j + 1][1] == arr[i][1] and arr[j + 1][0] - arr[j][0] < .7: j += 1
            for q in range(i, j + 1): rl[q] = j - i + 1
            i = j + 1
        for i, (t, v, x) in enumerate(arr):
            nb = [abs(v - arr[j][1]) for j in (i - 1, i + 1) if 0 <= j < len(arr) and abs(arr[j][0] - t) < .7]
            win = [arr[j][1] for j in range(max(0, i - 8), min(len(arr), i + 9)) if abs(arr[j][0] - t) < 1.6]
            plateau = max(rl[max(0, i - 8):i + 9]) >= 4                      # frozen stretch nearby -> unreliable
            if nb and min(nb) <= 4 and not plateau and len(win) >= 6:                                   # confirmed by a neighbouring sample
                best.append(dict(v=v, src='car', n=n, code=D.get(n, {}).get('code', str(n)), team=D.get(n, {}).get('team', '?'), col=D.get(n, {}).get('col'),
                                 sess=s['session_name'], loc=s['location'], cty=s['country_name'], key=s['session_key'], t=x['d']))
    for l in S['laps']:
        for k in ('st', 'i1', 'i2'):
            if l[k]: best.append(dict(v=l[k], src=k, n=l['n'], code=D.get(l['n'], {}).get('code', str(l['n'])), team=D.get(l['n'], {}).get('team', '?'), col=D.get(l['n'], {}).get('col'),
                                      sess=s['session_name'], loc=s['location'], cty=s['country_name'], key=s['session_key'], lap=l['lap']))
json.dump(best, open('validated.json', 'w'))
best.sort(key=lambda r: -r['v'])
print('--- raw top 12'); [print(r['v'], r['src'], r['code'], r['team'], r['loc'], r['sess'], r.get('t', r.get('lap'))) for r in best[:12]]
seen = set(); top = []
for r in best:
    if r['code'] in seen: continue
    seen.add(r['code']); top.append(r)
print('--- best per driver'); [print(i + 1, r['v'], r['src'], r['code'], r['team'], r['loc'], r['sess'], r.get('t', r.get('lap'))) for i, r in enumerate(top[:22])]
trk = {}
for r in best:
    if r['loc'] not in trk: trk[r['loc']] = r
print('--- per track'); [print(r['v'], r['loc'], r['code'], r['sess'], r['src']) for r in sorted(trk.values(), key=lambda r: -r['v'])]
tm = {}
for r in best:
    if r['team'] not in tm: tm[r['team']] = r
print('--- per team max'); [print(r['v'], r['team'], r['code'], r['loc'], r['sess']) for r in sorted(tm.values(), key=lambda r: -r['v'])]
