"""fit a similarity transform world(m) -> image(px) by chamfer matching the centre line to dark-asphalt pixels"""
import numpy as np, sys, json
from PIL import Image
from scipy import ndimage as ndi, optimize
C = np.load('/home/claude/data/mia26/centre_m.npy')
img = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(float)
r, g, b = img[..., 0], img[..., 1], img[..., 2]
mx, mn = img.max(-1), img.min(-1)
asph = (mx < 125) & (mx - mn < 22) & (mx > 45)                 # dark, unsaturated
cyan = (b > 150) & (g > 140) & (r < 140)
mask = ndi.binary_opening(asph | cyan, iterations=1)
D = ndi.distance_transform_edt(~mask)
def tf(p, q):
    s, th, tx, ty = q; c, si = np.cos(th), np.sin(th)
    x = s * (c * p[:, 0] - si * p[:, 1]) + tx; y = -s * (si * p[:, 0] + c * p[:, 1]) + ty
    return x, y
def cost(q):
    x, y = tf(C[::3], q); h, w = D.shape
    ok = (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1)
    d = np.full(len(x), 40.0); d[ok] = ndi.map_coordinates(D, [y[ok], x[ok]], order=1)
    d = np.minimum(d, 40); return np.mean(np.sort(d)[: int(len(d) * .9)])
# init from control points: world pts <-> image pts
W = np.array(json.loads(sys.argv[2])); I = np.array(json.loads(sys.argv[3]))
# least-squares similarity with y flip
A = []; bb = []
for (X, Y), (u, v) in zip(W, I):
    A.append([X, -Y, 1, 0]); bb.append(u); A.append([-Y, -X, 0, 1]); bb.append(v)
a, b2, tx, ty = np.linalg.lstsq(np.array(A, float), np.array(bb, float), rcond=None)[0]
s0 = np.hypot(a, b2); th0 = np.arctan2(b2, a)
q0 = np.array([s0, th0, tx, ty]); print('init', q0, cost(q0))
best = (cost(q0), q0)
for ds in np.linspace(-.06, .06, 7):
    for dth in np.linspace(-.05, .05, 7):
        for dx in range(-24, 25, 8):
            for dy in range(-24, 25, 8):
                q = q0 + [q0[0] * ds, dth, dx, dy]; cc = cost(q)
                if cc < best[0]: best = (cc, q)
res = optimize.minimize(cost, best[1], method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-3, maxiter=4000))
q = res.x; print('fit', q.tolist(), res.fun, 'm/px', 1 / q[0])
json.dump(dict(scale_px_per_m=q[0], rot=q[1], tx=q[2], ty=q[3], cost=res.fun), open(sys.argv[4], 'w'))
# overlay check
x, y = tf(C, q); ov = Image.fromarray(img.astype(np.uint8)); from PIL import ImageDraw
d = ImageDraw.Draw(ov); d.line(list(zip(x, y)), fill=(255, 0, 255), width=2); ov.save(sys.argv[4].replace('.json', '_overlay.png'))
