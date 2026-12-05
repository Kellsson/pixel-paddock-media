"""Turn a landcover grid (tools/landcover.py) into REAL OBJECTS in the OpenF1 world frame (metres):
parking lots, plazas, lawns, tree groups / single trees, water, buildings, a stadium, painted run-off.
Each object is a clean polygon (or point) with a type and gets drawn as that thing by topview.py.
Usage: python3 objects.py <landcover.npz> <centreline.csv> <objects.json>"""
import sys, json, math
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

lc = np.load(sys.argv[1]); cls = lc["cls"].copy(); x0, y1 = float(lc["x0"]), float(lc["y1"])
C = np.loadtxt(sys.argv[2], delimiter=",", skiprows=1)[:, 1:3]
H, W = cls.shape
ii, jj = np.mgrid[0:H, 0:W]
d_track, _ = cKDTree(C).query(np.stack([x0 + jj.ravel(), y1 - ii.ravel()], 1)); d_track = d_track.reshape(H, W)
KEEP_OUT = 10.0                                    # metres from the racing line: track, kerbs, walls only

def world(pts): return [[round(x0 + float(p[0]), 1), round(y1 - float(p[1]), 1)] for p in pts]

def polys(mask, min_area, tol, rect_if=None):
    out = []
    m = (mask & (d_track > KEEP_OUT)).astype(np.uint8)
    cnts, hier = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in cnts:
        a = cv2.contourArea(c)
        if a < min_area: continue
        if rect_if is not None:
            r = cv2.minAreaRect(c); ra = r[1][0] * r[1][1]
            if ra > 0 and a / ra > rect_if:
                out.append(dict(poly=world(cv2.boxPoints(r)), angle=r[2], area=round(a))); continue
        ap = cv2.approxPolyDP(c, tol, True)[:, 0, :]
        r = cv2.minAreaRect(c)
        out.append(dict(poly=world(ap), angle=r[2], area=round(a)))
    return out

valid = cls != 255
soil = cls == 7
asph = (cls == 0) | soil                                     # dry medians belong to the lots
asph = ndi.binary_closing(asph, iterations=3); asph = ndi.binary_opening(asph, iterations=3)
roof = ndi.binary_opening(cls == 5, iterations=2)
water = ndi.binary_opening(cls == 4, iterations=3)
plaza = ndi.binary_opening(cls == 1, iterations=3) & ~asph
grass = ndi.binary_opening(cls == 2, iterations=2) & ~asph
trees = ndi.binary_opening(cls == 3, iterations=1)
runoff = ndi.binary_closing(cls == 6, iterations=2)

def row_angle(mask):
    """dominant direction of the parking medians (structure tensor of the soil/median mask), radians, world frame"""
    f = ndi.gaussian_filter(mask.astype(float), 2); gy, gx = np.gradient(f)
    jxx, jyy, jxy = (gx * gx).sum(), (gy * gy).sum(), (gx * gy).sum()
    th = 0.5 * math.atan2(2 * jxy, jxx - jyy)            # gradient direction (across the rows), image axes
    return -(th + math.pi / 2)                             # row direction, world axes (y up)
lots = polys(asph, 1500, 4, rect_if=0.85)
glob = row_angle(soil)
for L in lots:
    P = np.array([[p[0] - x0, y1 - p[1]] for p in L["poly"]], np.int32)
    mm = np.zeros((H, W), np.uint8); cv2.fillPoly(mm, [P], 1)
    sm = soil & mm.astype(bool)
    a = row_angle(sm) if sm.sum() > 400 else glob
    rel = (math.degrees(a - glob) + 90) % 180 - 90                     # lots follow the site grid: same rows or 90 deg
    L["row_angle"] = round(glob, 3)                                     # Miami: whole site on one grid
obj = dict(frame="OpenF1 metres", lots=lots, plazas=polys(plaza, 600, 4, rect_if=0.85),
           lawns=polys(grass, 500, 3, rect_if=0.8), water=polys(water, 3000, 4),
           buildings=[], stadium=None, trees=[], runoff=[])
# buildings / stadium (the largest roof with a big opening)
m = roof.astype(np.uint8)
cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
best = None
for k, c in enumerate(cnts):
    if hier[0][k][3] != -1: continue
    a = cv2.contourArea(c)
    if a < 350: continue
    child = hier[0][k][2]; hole = None
    while child != -1:
        if cv2.contourArea(cnts[child]) > 3000: hole = cnts[child]
        child = hier[0][child][0]
    r = cv2.minAreaRect(c)
    if hole is not None and (best is None or a > best[0]):
        best = (a, r, cv2.minAreaRect(hole))
        continue
    ra = r[1][0] * r[1][1]
    # compact buildings become rectangles; L-shapes keep a simple outline
    poly = cv2.boxPoints(r) if a / max(ra, 1) > 0.75 else cv2.approxPolyDP(c, 3, True)[:, 0, :]
    if np.min(d_track.ravel()[np.ravel_multi_index((np.clip(c[:, 0, 1], 0, H - 1), np.clip(c[:, 0, 0], 0, W - 1)), (H, W))]) > KEEP_OUT:
        obj["buildings"].append(dict(poly=world(poly), area=round(a)))
if best:
    a, r, rh = best
    obj["stadium"] = dict(outer=world(cv2.boxPoints(r)), bowl=world(cv2.boxPoints(rh)), angle=r[2])
# trees: small clusters -> single trees, larger ones -> groves (polygon, filled with trees when drawn)
lab, n = ndi.label(trees & (d_track > KEEP_OUT))
for k, sl in enumerate(ndi.find_objects(lab)):
    if sl is None: continue
    sub = lab[sl] == k + 1; a = sub.sum()
    if a < 6: continue
    cy, cx = ndi.center_of_mass(sub)
    if a < 120:
        obj["trees"].append(dict(p=world([[sl[1].start + cx, sl[0].start + cy]])[0], r=round(min(6, max(2.5, math.sqrt(a / math.pi))), 1)))
    else:
        mm = np.zeros((H, W), np.uint8); mm[sl][sub] = 1
        cs, _ = cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        c = max(cs, key=cv2.contourArea)
        obj.setdefault("groves", []).append(dict(poly=world(cv2.approxPolyDP(c, 3, True)[:, 0, :]), area=int(a)))
obj["row_angle_global"] = round(glob, 3)
# painted run-off: only right next to the track
ro = runoff & (d_track < 22) & (d_track > 6)
lab, n = ndi.label(ro)
for k, sl in enumerate(ndi.find_objects(lab)):
    sub = lab[sl] == k + 1
    if sub.sum() < 40: continue
    mm = np.zeros((H, W), np.uint8); mm[sl][sub] = 1
    cs, _ = cv2.findContours(mm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = max(cs, key=cv2.contourArea)
    obj["runoff"].append(dict(poly=world(cv2.approxPolyDP(c, 1.5, True)[:, 0, :])))
json.dump(obj, open(sys.argv[3], "w"))
print({k: (len(v) if isinstance(v, list) else (1 if v else 0)) for k, v in obj.items() if k != "frame"})
