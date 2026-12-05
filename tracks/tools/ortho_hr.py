"""0.5 m ortho mosaic in the world frame from all registered images (sharpest first)"""
import numpy as np, json
from PIL import Image
from scipy import ndimage as ndi
C = np.load('/home/claude/data/mia26/centre_m.npy'); R = 0.5
q = json.load(open('mia_img1.json')); s_, th, tx, ty = q['scale_px_per_m'], q['rot'], q['tx'], q['ty']
lo, hi = C.min(0) - 60, C.max(0) + 60
X, Y = np.meshgrid(np.arange(lo[0], hi[0], R), np.arange(hi[1], lo[1], -R))
c, si = np.cos(th), np.sin(th); u = s_ * (c * X - si * Y) + tx; v = -s_ * (si * X + c * Y) + ty
srcs = []
for f in ('f60054dc', '3dbc5325', 'b30c5543', 'f1c02f4c', 'd5af7022', '9524d69c'):
    M = np.array(json.load(open(f'reg_{f}.json'))['detail_to_overview']); srcs.append((f, M, np.hypot(M[0, 0], M[0, 1])))
srcs.sort(key=lambda x: x[2])                              # smallest scale = sharpest
out = np.zeros(X.shape + (3,), np.uint8); have = np.zeros(X.shape, bool)
for f, M, sc in srcs:
    img = np.asarray(Image.open(f'/mnt/user-data/uploads/{f}-image.png').convert('RGB')).copy()
    if f == 'd5af7022': img[300:385, 430:660] = 0
    A = np.vstack([M, [0, 0, 1]]); Ai = np.linalg.inv(A)
    du = Ai[0, 0] * u + Ai[0, 1] * v + Ai[0, 2]; dv = Ai[1, 0] * u + Ai[1, 1] * v + Ai[1, 2]
    ok = (du >= 1) & (du < img.shape[1] - 2) & (dv >= 1) & (dv < img.shape[0] - 2) & ~have
    tmp = np.zeros(ok.sum(), bool)
    vals = np.stack([ndi.map_coordinates(img[..., k], [dv[ok], du[ok]], order=1) for k in range(3)], 1)
    good = vals.sum(1) > 0
    idx = np.nonzero(ok); sel = (idx[0][good], idx[1][good])
    out[sel] = vals[good]; have[sel] = True
    print(f, round(sc, 3), ok.sum())
ov = np.asarray(Image.open('/mnt/user-data/uploads/3c8b309d-image.png').convert('RGB'))
ok = (u >= 0) & (u < ov.shape[1] - 1) & (v >= 0) & (v < ov.shape[0] - 1) & ~have
for k in range(3): out[..., k][ok] = ndi.map_coordinates(ov[..., k], [v[ok], u[ok]], order=1)
np.savez_compressed('ortho_hr.npz', img=out, x0=lo[0], y1=hi[1], res=R)
Image.fromarray(out).resize((out.shape[1] // 4, out.shape[0] // 4)).save('ortho_hr_small.png'); print(out.shape)
