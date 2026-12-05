"""landcover map in the OpenF1 world frame (1 m grid) from georeferenced reference images.
classes: 0 asphalt (parking/roads) 1 concrete/light paving 2 grass 3 trees 4 water 5 roof (buildings) 6 run-off paint (cyan) 7 dry grass/soil"""
import numpy as np, json, sys, cv2
from PIL import Image
from scipy import ndimage as ndi
NAMES = ["asphalt", "concrete", "grass", "trees", "water", "roof", "runoff", "soil"]
def classify(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(float); h, s, v = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2]
    r, g, b = [img[..., k].astype(float) for k in range(3)]
    cls = np.zeros(img.shape[:2], np.uint8)
    cls[(v >= 150) & (s < .18)] = 1
    cls[(v >= 205) & (s < .12)] = 5
    veg = (g > r + 6) & (g > b + 10) & (s > .15)
    cls[veg] = 2
    cls[veg & (v < 95)] = 3
    cls[(h > 30) & (h < 70) & (s > .18) & (v > 90) & ~veg] = 7
    dark = v < 60
    wat = ndi.binary_closing(v < 48, iterations=2)
    lab, n = ndi.label(wat); sz = ndi.sum(wat, lab, range(1, n + 1))
    big = np.isin(lab, 1 + np.nonzero(sz > 15000)[0])               # canal / lakes: very large near-black areas
    cls[dark & ~big & (g > r)] = 3                                  # dark vegetation (tree canopy / shade)
    cls[big] = 4
    cls[(h > 170) & (h < 205) & (s > .35) & (v > 120)] = 6
    return cls
def mode_filter(c, k=3):
    best = None; cnt = None
    for v in range(len(NAMES)):
        m = ndi.uniform_filter((c == v).astype(float), k)
        if best is None: best, cnt = np.zeros_like(c), m
        else: sel = m > cnt; best[sel] = v; cnt[sel] = m[sel]
    return best
if __name__ == "__main__":
    fit = json.load(open("mia_img1.json")); q = [fit[k] for k in ("scale_px_per_m", "rot", "tx", "ty")]
    C = np.load('/home/claude/data/mia26/centre_m.npy')
    ov = np.asarray(Image.open('/mnt/user-data/uploads/3c8b309d-image.png').convert('RGB'))
    det = [(np.asarray(Image.open(f'/mnt/user-data/uploads/{f}-image.png').convert('RGB')), np.array(json.load(open(f'reg_{f}.json'))['detail_to_overview'])) for f in ('d5af7022', '9524d69c')]
    lo, hi = C.min(0) - 160, C.max(0) + 160
    X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(hi[1], lo[1], -1))      # 1 m grid, row 0 = north
    s, th, tx, ty = q; c_, si = np.cos(th), np.sin(th)
    u = s * (c_ * X - si * Y) + tx; v = -s * (si * X + c_ * Y) + ty                # overview px
    rgb = np.zeros(X.shape + (3,), np.uint8); have = np.zeros(X.shape, bool)
    det[0][0].setflags(write=1) if False else None
    det = [(img.copy(), M) for img, M in det]
    det[0][0][300:385, 430:660] = 0                                                 # viewer UI box ("What's here?") in detail 1
    for img, M in det:                                                              # detail first (2x sharper)
        A = np.vstack([M, [0, 0, 1]]); Ai = np.linalg.inv(A)
        du = Ai[0, 0] * u + Ai[0, 1] * v + Ai[0, 2]; dv = Ai[1, 0] * u + Ai[1, 1] * v + Ai[1, 2]
        ok = (du >= 0) & (du < img.shape[1] - 1) & (dv >= 0) & (dv < img.shape[0] - 1) & ~have
        ok &= img.sum(-1)[np.clip(dv.astype(int), 0, img.shape[0] - 1), np.clip(du.astype(int), 0, img.shape[1] - 1)] > 0
        for k in range(3): rgb[..., k][ok] = ndi.map_coordinates(img[..., k], [dv[ok], du[ok]], order=1)
        have |= ok
    ok = (u >= 0) & (u < ov.shape[1] - 1) & (v >= 0) & (v < ov.shape[0] - 1) & ~have
    for k in range(3): rgb[..., k][ok] = ndi.map_coordinates(ov[..., k], [v[ok], u[ok]], order=1)
    have |= ok
    cls = mode_filter(classify(rgb), 3); cls[~have] = 255
    np.savez_compressed('mia_landcover.npz', cls=cls, x0=lo[0], y1=hi[1], res=1.0, names=NAMES)
    Image.fromarray(rgb).save('mia_ortho_world.png')
    pal = np.array([(90, 90, 98), (190, 186, 176), (90, 170, 70), (30, 100, 40), (50, 110, 200), (240, 240, 245), (40, 220, 230), (170, 150, 90)] + [(0, 0, 0)] * 248, np.uint8)
    Image.fromarray(pal[cls]).save('mia_landcover.png'); print(cls.shape, np.bincount(cls.ravel())[:8], have.mean())
