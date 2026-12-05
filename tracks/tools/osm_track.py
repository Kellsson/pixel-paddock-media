"""circuit centre line from an OSM export: relation type=circuit (or all highway=raceway ways minus pit lane), chained into one loop,
projected to local metres (equirectangular). Usage: osm_track.py <file.osm> <out.npy>"""
import xml.etree.ElementTree as ET, numpy as np, sys, math
r = ET.parse(sys.argv[1]).getroot()
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in r.iter('node')}
ways = {w.get('id'): ([x.get('ref') for x in w.iter('nd')], {x.get('k'): x.get('v') for x in w.iter('tag')}) for w in r.iter('way')}
segs = []
for rel in r.iter('relation'):
    t = {x.get('k'): x.get('v') for x in rel.iter('tag')}
    if t.get('type') == 'circuit':
        segs = [ways[m.get('ref')][0] for m in rel.iter('member') if m.get('type') == 'way' and m.get('ref') in ways]
        print('circuit relation', t.get('name'), len(segs), 'ways')
if not segs:
    segs = [nd for nd, t in ways.values() if t.get('highway') == 'raceway' and 'Pit' not in t.get('name', '')]
# chain by shared end nodes
chain = list(segs[0]); rest = [list(s) for s in segs[1:]]
while rest:
    for i, s in enumerate(rest):
        if s[0] == chain[-1]: chain += s[1:]; break
        if s[-1] == chain[-1]: chain += s[::-1][1:]; break
        if s[-1] == chain[0]: chain = s[:-1] + chain; break
        if s[0] == chain[0]: chain = s[::-1][:-1] + chain; break
    else:
        print('unchained', len(rest)); break
    rest.pop(i)
closed = chain[0] == chain[-1]
ll = np.array([nodes[n] for n in chain]); lat0, lon0 = ll[:, 0].mean(), ll[:, 1].mean()
R = 6371008.8
xy = np.stack([np.radians(ll[:, 1] - lon0) * R * math.cos(math.radians(lat0)), np.radians(ll[:, 0] - lat0) * R], 1)
if closed: xy = xy[:-1]
L = np.hypot(*np.diff(np.vstack([xy, xy[:1]]), axis=0).T).sum()
np.savez(sys.argv[2], xy=xy, lat0=lat0, lon0=lon0)
print('nodes', len(xy), 'closed', closed, 'length m', round(L))
