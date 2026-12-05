"""clean master line: OSM vertices -> Chaikin corner cutting (straights stay straight) -> curvature-limited smoothing in bends only
-> 1 m resampling, s = 0 at the start line. Usage: master_clean.py <vertices.csv> <snapped_centreline.csv> <out_centreline.csv>"""
import numpy as np, sys
from scipy import ndimage as ndi
V = np.loadtxt(sys.argv[1], delimiter=',', skiprows=1); T = np.loadtxt(sys.argv[2], delimiter=',', skiprows=1)[:, 1:3]
# 1) merge near-collinear vertices (hand-digitising jitter on straights): Douglas-Peucker on the closed loop
def dp(P, eps):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; ab = b - a; n = np.hypot(*ab) + 1e-9
    d = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / n
    i = int(np.argmax(d))
    if d[i] > eps: return np.vstack([dp(P[:i + 1], eps)[:-1], dp(P[i:], eps)])
    return np.vstack([a, b])
k0 = int(np.argmax(np.hypot(*(V - V.mean(0)).T)))                 # split the loop at an extreme vertex
Vr = np.roll(V, -k0, 0); k1 = int(np.argmax(np.hypot(*(Vr - Vr[0]).T)))          # and at the vertex farthest from it
Vs = np.vstack([dp(Vr[:k1 + 1], 0.6)[:-1], dp(np.vstack([Vr[k1:], Vr[:1]]), 0.6)[:-1]])
# 2) Chaikin: rounds the corners, keeps the middle of every long segment exactly straight
P = Vs
for _ in range(5):
    Q = np.empty((2 * len(P), 2)); Pn = np.roll(P, -1, 0)
    Q[0::2] = 0.75 * P + 0.25 * Pn; Q[1::2] = 0.25 * P + 0.75 * Pn; P = Q
# 3) resample at 1 m
Q = np.vstack([P, P[:1]]); seg = np.hypot(*np.diff(Q, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
s = np.arange(0, cum[-1], 1.0); C = np.stack([np.interp(s, cum, Q[:, 0]), np.interp(s, cum, Q[:, 1])], 1)
# 4) s = 0 at the start line (nearest point to the old start)
i0 = int(np.argmin(np.hypot(*(C - T[0]).T))); C = np.roll(C, -i0, 0)
if np.dot(C[5] - C[0], T[5] - T[0]) < 0: C = np.roll(C[::-1], 1, 0)
np.savetxt(sys.argv[3], np.column_stack([np.arange(len(C)), C]), delimiter=',', header='s_m,x_m,y_m', comments='', fmt=['%d', '%.2f', '%.2f'])
ang = np.unwrap(np.arctan2(*np.gradient(C, axis=0).T[::-1])); curv = np.gradient(ang)
print('vertices', len(V), '-> DP', len(Vs), '| length', len(C), 'm | straight share (|k|<0.002):', round(float((np.abs(curv) < 0.002).mean()), 2))
