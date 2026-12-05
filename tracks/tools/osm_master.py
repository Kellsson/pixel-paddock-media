"""OSM raceway ways -> master centre line in the OpenF1 world frame.
1) project lat/lon to local metres, 2) rigid ICP (rotation+translation, optional scale) onto the image-snapped centre line,
3) keep only ways that follow the circuit (pit lane / alternative layouts dropped), chain into one loop, start at s=0.
Usage: osm_master.py <file.osm> <snapped_centreline.csv> <out_master.csv> <out_transform.json>"""
import xml.etree.ElementTree as ET, numpy as np, math, json, sys
from scipy.spatial import cKDTree
r = ET.parse(sys.argv[1]).getroot()
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in r.iter('node')}
rw = []
for w in r.iter('way'):
    t = {x.get('k'): x.get('v') for x in w.iter('tag')}
    if t.get('highway') == 'raceway' and 'pit' not in t.get('name', '').lower() and t.get('service') != 'pit_lane':
        rw.append((w.get('id'), [x.get('ref') for x in w.iter('nd')]))
allll = np.array([nodes[n] for _, nd in rw for n in nd]); lat0, lon0 = allll.mean(0); R = 6371008.8
def P(ll): ll = np.asarray(ll); return np.stack([np.radians(ll[:, 1] - lon0) * R * math.cos(math.radians(lat0)), np.radians(ll[:, 0] - lat0) * R], 1)
T = np.loadtxt(sys.argv[2], delimiter=',', skiprows=1)[:, 1:3]; tree = cKDTree(T)
def dens(seq, step=2.0):
    out = []
    for a, b in zip(seq[:-1], seq[1:]):
        n = max(1, int(np.hypot(*(b - a)) / step)); out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out + [seq[-1]])
src = np.vstack([dens(P([nodes[n] for n in nd])) for _, nd in rw])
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
keep = []
for wid, nd in rw:
    xy = tf(P([nodes[n] for n in nd])); d = tree.query(dens(xy))[0]
    print(wid, len(nd), 'median', round(float(np.median(d)), 1), 'max', round(float(d.max()), 1))
    if np.median(d) < 8 and np.percentile(d, 90) < 15: keep.append(nd)
chain = list(keep[0]); rest = [list(s) for s in keep[1:]]
while rest:
    for i, s in enumerate(rest):
        if s[0] == chain[-1]: chain += s[1:]; break
        if s[-1] == chain[-1]: chain += s[::-1][1:]; break
        if s[-1] == chain[0]: chain = s[:-1] + chain; break
        if s[0] == chain[0]: chain = s[::-1][:-1] + chain; break
    else: print('could not chain', len(rest), 'ways'); break
    rest.pop(i)
closed = chain[0] == chain[-1]
if closed: chain = chain[:-1]
V = tf(P([nodes[n] for n in chain]))                         # polygon vertices (straights stay straight)
# direction: same as T; start: vertex sequence rotated so s=0 sits at T[0]
dT = tree.query(V)[1]
if np.median(np.diff(dT)) < 0: V = V[::-1]
L = np.hypot(*np.diff(np.vstack([V, V[:1]]), axis=0).T).sum()
np.savetxt(sys.argv[3], V, delimiter=',', header='x_m,y_m (OSM vertices, OpenF1 frame)', comments='', fmt='%.2f')
json.dump(dict(lat0=lat0, lon0=lon0, matrix=M.tolist(), closed=bool(closed), length_m=round(float(L), 1), ways=len(keep)), open(sys.argv[4], 'w'), indent=1)
print('master: vertices', len(V), 'closed', closed, 'length', round(L))
