"""snap the OpenF1 centre line onto the real track: two parallel edges (track limits) in the 0.5 m ortho, Viterbi-smoothed"""
import numpy as np
from scipy import ndimage as ndi
C = np.load('/home/claude/data/mia26/centre_m.npy'); O = np.load('ortho_hr.npz')
img = O['img'].astype(float); x0, y1, R = float(O['x0']), float(O['y1']), float(O['res'])
G = ndi.gaussian_filter(img.mean(-1), 1.0)
T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
step = 2; idx = np.arange(0, len(C), step)
prof = np.arange(-40, 40.01, 0.5)
offs = np.arange(-22, 22.01, 0.5)
Ws = (12.0, 14.0, 16.0)
score = np.zeros((len(idx), len(offs)))
for k, i in enumerate(idx):
    P = C[i] + prof[:, None] * N[i]
    v = ndi.map_coordinates(G, [(y1 - P[:, 1]) / R, (P[:, 0] - x0) / R], order=1, cval=np.nan)
    if np.isnan(v).any(): continue
    # average a few profiles along the track to suppress parking-bay lines
    for dt in (-3, 3):
        P2 = P + T[i] * dt
        v = v + ndi.map_coordinates(G, [(y1 - P2[:, 1]) / R, (P2[:, 0] - x0) / R], order=1, mode='nearest')
    v /= 3
    g = np.abs(np.gradient(ndi.gaussian_filter1d(v, 1.0)))
    gm = ndi.maximum_filter1d(g, 3)
    for j, o in enumerate(offs):
        best = -1e9
        for W in Ws:
            a = np.searchsorted(prof, o - W / 2); b = np.searchsorted(prof, o + W / 2)
            if a < 2 or b > len(prof) - 3: continue
            inner = v[a + 3:b - 2]
            sc = gm[a] + gm[b] - 0.6 * inner.std() - 1.0 * abs(o)
            best = max(best, sc)
        score[k, j] = best
pen = 8.0
dp = score[0].copy(); bp = np.zeros(score.shape, int); J = np.abs(offs[:, None] - offs[None, :])
for k in range(1, len(idx)):
    tot = dp[None, :] - pen * J; bp[k] = np.argmax(tot, 1); dp = score[k] + tot[np.arange(len(offs)), bp[k]]
path = np.zeros(len(idx), int); path[-1] = int(np.argmax(dp))
for k in range(len(idx) - 1, 0, -1): path[k - 1] = bp[k][path[k]]
raw = offs[path]
off = ndi.gaussian_filter1d(ndi.median_filter(raw, 9, mode='wrap'), 5, mode='wrap')
off_full = np.interp(np.arange(len(C)), idx, off, period=len(C))
np.save('mia_offset2.npy', off_full); np.save('mia_centre_snapped2.npy', C + off_full[:, None] * N)
print('offset stats', np.percentile(off_full, [0, 10, 50, 90, 100]).round(1))
