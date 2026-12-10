"""OSM raceway ways -> master centre line in the OpenF1 world frame.
1) project lat/lon to local metres, 2) rigid ICP (rotation+translation, optional scale) onto the image-snapped centre line,
3) keep only ways that follow the circuit (pit lane / alternative layouts dropped), chain into one loop, start at s=0.
Usage: osm_master.py <file.osm> <snapped_centreline.csv> <out_master.csv> <out_transform.json> ["Name A,Name B" = ways used for the fit] ["+id,-id" = force-keep / drop ways]
The optional name list helps where the OSM has many other raceways (Silverstone: National/Stowe circuits, karting)."""
import xml.etree.ElementTree as ET, numpy as np, math, json, sys
from scipy.spatial import cKDTree
r = ET.parse(sys.argv[1]).getroot()
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in r.iter('node')}
rw = []
for w in r.iter('way'):
    t = {x.get('k'): x.get('v') for x in w.iter('tag')}
    if t.get('highway') == 'raceway' and not ('pit' in t.get('name', '').lower() and 'straight' not in t.get('name', '').lower()) and t.get('service') != 'pit_lane' and t.get('raceway') != 'pit_lane':
        rw.append((w.get('id'), [x.get('ref') for x in w.iter('nd')], t.get('name', '')))
allll = np.array([nodes[n] for _, nd, _ in rw for n in nd]); lat0, lon0 = allll.mean(0); R = 6371008.8
def P(ll): ll = np.asarray(ll); return np.stack([np.radians(ll[:, 1] - lon0) * R * math.cos(math.radians(lat0)), np.radians(ll[:, 0] - lat0) * R], 1)
T = np.loadtxt(sys.argv[2], delimiter=',', skiprows=1)[:, 1:3]; tree = cKDTree(T)
def dens(seq, step=2.0):
    out = []
    for a, b in zip(seq[:-1], seq[1:]):
        n = max(1, int(np.hypot(*(b - a)) / step)); out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out + [seq[-1]])
FIT = set(sys.argv[5].split(',')) if len(sys.argv) > 5 else None
src = np.vstack([dens(P([nodes[n] for n in nd])) for wid_, nd, nm in rw if FIT is None or nm in FIT or wid_ in FIT])
def icp(q0, iters=60, scale=False):
    q = q0.copy(); M = np.eye(3)
    for it in range(iters):
        d, j = tree.query(q); w = d < max(3.0, np.percentile(d, 70))
        A, B = q[w], T[j[w]]; ma, mb = A.mean(0), B.mean(0)
        U, S, Vt = np.linalg.svd((A - ma).T @ (B - mb)); D = np.eye(2); D[1, 1] = np.sign(np.linalg.det(Vt.T @ U.T))
        Rr = Vt.T @ D @ U.T; sc = (S * np.diag(D)).sum() / ((A - ma) ** 2).sum() if scale else 1.0
        step = np.eye(3); step[:2, :2] = sc * Rr; step[:2, 2] = mb - sc * Rr @ ma
        q = (q @ (sc * Rr).T) + step[:2, 2]; M = step @ M
    return q, M
best = None
for th in np.radians(np.arange(0, 360, 6)):
    c, s = math.cos(th), math.sin(th); M0 = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    q0 = src @ M0[:2, :2].T; off = T.mean(0) - q0.mean(0); M0[:2, 2] = off; q0 = q0 + off
    q, M = icp(q0, 30)
    sc = np.median(tree.query(q)[0])
    if best is None or sc < best[0]: best = (sc, M @ M0)
q, M2 = icp(src @ best[1][:2, :2].T + best[1][:2, 2], 80, scale=True); M = M2 @ best[1]
print('ICP median distance m', round(float(np.median(tree.query(q)[0])), 2), 'scale', round(float(np.sqrt(abs(np.linalg.det(M[:2, :2])))), 4),
      'rotation deg', round(math.degrees(math.atan2(M[1, 0], M[0, 0])), 2))
tf = lambda xy: xy @ M[:2, :2].T + M[:2, 2]
# keep ways that follow the circuit
OV = sys.argv[6].split(',') if len(sys.argv) > 6 else []; FORCE = {o[1:] for o in OV if o[0] == '+'}; DROP = {o[1:] for o in OV if o[0] == '-'}
keep = []
for wid, nd, _ in rw:
    xy = tf(P([nodes[n] for n in nd])); d = tree.query(dens(xy))[0]
    print(wid, len(nd), 'median', round(float(np.median(d)), 1), 'max', round(float(d.max()), 1))
    if wid in FORCE or (wid not in DROP and np.median(d) < 8 and np.percentile(d, 90) < 15): keep.append(nd)
# order the kept ways along the data line (robust where ways meet mid-way or a tiny piece is missing)
sT = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(T, axis=0).T))]); LT = sT[-1] + np.hypot(*(T[0] - T[-1]))
parts = []
for nd in keep:
    xy = tf(P([nodes[n] for n in nd])); sj = sT[tree.query(xy)[1]]
    ds = np.diff(np.unwrap(sj / LT * 2 * np.pi)).sum() / (2 * np.pi) * LT
    if ds < 0: nd = nd[::-1]; sj = sj[::-1]
    parts.append((sj[0], nd))
parts.sort(key=lambda x: x[0]); chain = []
for s0, nd in parts:
    if chain and nd[0] == chain[-1]: chain += nd[1:]
    else:
        if chain:
            g = np.hypot(*(tf(P([nodes[chain[-1]]])) - tf(P([nodes[nd[0]]])))[0])
            if g > 3: print('gap of', round(float(g), 1), 'm before way starting at s', round(float(s0)))
        chain += nd
closed = True
V = tf(P([nodes[n] for n in chain]))                         # polygon vertices (straights stay straight)
# direction: same as T; start: vertex sequence rotated so s=0 sits at T[0]
dT = tree.query(V)[1]
if np.median(np.diff(dT)) < 0: V = V[::-1]
L = np.hypot(*np.diff(np.vstack([V, V[:1]]), axis=0).T).sum()
np.savetxt(sys.argv[3], V, delimiter=',', header='x_m,y_m (OSM vertices, OpenF1 frame)', comments='', fmt='%.2f')
json.dump(dict(lat0=lat0, lon0=lon0, matrix=M.tolist(), closed=bool(closed), length_m=round(float(L), 1), ways=len(keep)), open(sys.argv[4], 'w'), indent=1)
print('master: vertices', len(V), 'closed', closed, 'length', round(L))
