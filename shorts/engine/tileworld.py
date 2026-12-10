"""Tile world for the top-view engine (GTA-2 idea): the surroundings of a track are built from a fixed 3 m tile grid
plus a short list of curated main objects. Nothing is traced 1:1 from OSM any more.

  tiles   : grass | concrete | car park       (from OSM/NAIP coverage, majority per tile, cleaned)
  car park: fixed module of 6 tiles across the rows  [bays 2 | aisle 2 | bays 2], one bay = one tile (3 m) wide,
            so a half bay cannot exist; run ends are drive tiles; green median between modules
  objects : track + pit lane (topview), stadium, large buildings (rectified), main roads (motorway/trunk/primary/
            secondary/tertiary only, no links/service/residential), bridges as whole chains with full shadows,
            water, pitches, trees
"""
import math, os
import numpy as np
import scipy.ndimage as ndi

T = 9                                   # tile size in art px (3 m at PPM 3)
MAJOR = ("motorway", "trunk", "primary", "secondary", "tertiary")
GRASS, CONC, PARK, FOREST, FIELD, CITY = 0, 1, 2, 3, 4, 5
# Pixel Paddock brand palette (brand/README): crisp, saturated, ink instead of pure white, paper-dark outlines
PAPER, INK, NEON = (20, 18, 15), (236, 227, 207), (57, 255, 20)
SECTOR = dict(purple=(168, 85, 247), green=(57, 255, 20), yellow=(250, 204, 21), blue=(56, 189, 248), pink=(244, 63, 94))
C_GRASS, C_GRASS2 = (40, 176, 28), (47, 191, 33)          # neon-green variants of #39ff14
C_CONC, C_CONC_J = (214, 206, 186), (194, 186, 166)
C_ASPH, C_LINE, C_MED, C_KERB = (52, 48, 42), INK, NEON, (190, 182, 160)
C_ROAD, C_ROAD_EDGE = (44, 40, 35), INK
C_WATER, C_WATER2 = (0, 214, 255), (0, 172, 240)            # neon blue
C_ROOF, C_ROOF_EDGE, C_ROOF_AC = (222, 214, 196), (168, 160, 142), (128, 122, 108)
C_CITY_GND, C_CITY_KERB = (88, 80, 68), (128, 120, 104)                 # city: pavement / alleys between houses
ROOF_COLS = {"chocolate": (150, 84, 52), "indianred": (180, 86, 66), "red": (196, 62, 58), "white": (236, 227, 207), "blue": (56, 120, 200),
             "grey": (150, 146, 136), "gray": (150, 146, 136)}
C_DOME = (52, 178, 160)                                         # oxidised copper / teal domes
def roof_colour(b):
    if b.get("roof_shape") == "dome": return C_DOME
    c = (b.get("roof_colour") or "").lower()
    if c.startswith("#") and len(c) == 7: return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))
    return ROOF_COLS.get(c)
CITY_ROOFS = [(186, 92, 70), (164, 78, 60), (214, 206, 186), (196, 186, 164), (150, 142, 124), (122, 114, 100)]
GLYPH = {"T": ["111", "010", "010", "010", "010"], "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
         "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"], "4": ["101", "101", "111", "001", "001"],
         "5": ["111", "100", "111", "001", "111"], "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
         "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"]}


KIT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "brand", "pixel-assets", "png")
_KIT = {}
def kit(name):
    """brand pixel asset kit (brand/pixel-assets): RGBA array of png/<name>.png, 1 asset pixel = 1 art pixel"""
    if name not in _KIT:
        from PIL import Image
        _KIT[name] = np.array(Image.open(os.path.join(KIT_DIR, name + ".png")).convert("RGBA"))
    return _KIT[name]

def texture(A, m, name, xx, yy):
    """fill mask m with a repeating kit terrain texture (repeat xy), anchored to the world grid"""
    t = kit(name); h, w_ = t.shape[:2]
    A[m] = t[yy[m] % h, xx[m] % w_, :3]

def stamp(A, name, x, y, ok=None):
    """paste a kit object sprite (anchor = centre) at art pixel (x, y), alpha-keyed, clipped to the image"""
    t = kit(name); h, w_ = t.shape[:2]; x0, y0 = int(round(x)) - w_ // 2, int(round(y)) - h // 2
    ys, xs = max(0, -y0), max(0, -x0); ye, xe = min(h, A.shape[0] - y0), min(w_, A.shape[1] - x0)
    if ye <= ys or xe <= xs: return
    sub = t[ys:ye, xs:xe]; a = sub[..., 3] > 0
    A[y0 + ys:y0 + ye, x0 + xs:x0 + xe][a] = sub[..., :3][a]


def outline(A, m, col=PAPER):
    """1-px pixel-art outline round a mask (only where nothing else claims the pixel)"""
    A[ndi.binary_dilation(m) & ~m] = col


def brake_boards(w, A, zones):
    """300 / 200 / 100 m boards before heavy-braking corners (track.json -> brake_boards), outside of the bend:
    ink board, paper digits in the 3x5 pixel font, paper outline, small drop shadow"""
    Tn = np.gradient(w.C, axis=0); Tn /= np.linalg.norm(Tn, axis=1)[:, None]; Nn = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    for z in zones:
        for dist_, s_ in z["boards"]:
            i = int(s_) % len(w.C); p = w.C[i] + Nn[i] * z["side"] * (w.half + 4.5)
            q = np.round(w.to_art(p)).astype(int); txt = str(dist_)
            bw, bh = len(txt) * 4 + 3, 9; x0, y0 = q[0] - bw // 2, q[1] - bh // 2
            if x0 < 1 or y0 < 1 or x0 + bw + 3 >= w.w or y0 + bh + 3 >= w.h: continue
            A[y0 + 2:y0 + bh + 2, x0 + 2:x0 + bw + 2] = (np.asarray(A[y0 + 2:y0 + bh + 2, x0 + 2:x0 + bw + 2], float) * 0.55).astype(np.uint8)
            A[y0 - 1:y0 + bh + 1, x0 - 1:x0 + bw + 1] = PAPER; A[y0:y0 + bh, x0:x0 + bw] = INK
            cx = x0 + 2
            for ch in txt:
                for r_, row in enumerate(GLYPH[ch]):
                    for c_, b in enumerate(row):
                        if b == "1": A[y0 + 2 + r_, cx + c_] = PAPER
                cx += 4


def corner_tags(w, A, corners):
    """nerdy corner-number signs (official numbering, MultiViewer): paper box, neon border, neon 'T9' in a 3x5 pixel font,
    on the inside of the bend"""
    Tn = np.gradient(w.C, axis=0); Tn /= np.linalg.norm(Tn, axis=1)[:, None]; Nn = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    for n, s_ in corners:
        i = int(s_) % len(w.C)
        k = float(np.sum(w.curv[max(0, i - 15):i + 15])) if hasattr(w, "curv") else 1.0
        side = 1.0 if k > 0 else -1.0                              # positive curvature = left bend: inside is +normal
        p = w.C[i] + Nn[i] * side * (w.half + 10)
        q = np.round(w.to_art(p)).astype(int)
        txt = "T" + str(n); sc = 2
        tw_ = len(txt) * 4 * sc - sc; th_ = 5 * sc
        bw, bh = tw_ + 8, th_ + 8; x0, y0 = q[0] - bw // 2, q[1] - bh // 2
        if x0 < 1 or y0 < 1 or x0 + bw >= w.w - 1 or y0 + bh >= w.h - 1: continue
        A[y0 + 2:y0 + bh + 2, x0 + 2:x0 + bw + 2] = (np.asarray(A[y0 + 2:y0 + bh + 2, x0 + 2:x0 + bw + 2], float) * 0.55).astype(np.uint8)
        A[y0:y0 + bh, x0:x0 + bw] = PAPER
        A[y0, x0:x0 + bw] = NEON; A[y0 + bh - 1, x0:x0 + bw] = NEON; A[y0:y0 + bh, x0] = NEON; A[y0:y0 + bh, x0 + bw - 1] = NEON
        cx = x0 + 4
        for ch in txt:
            g = GLYPH[ch]
            for r_, row in enumerate(g):
                for c_, b in enumerate(row):
                    if b == "1": A[y0 + 4 + r_ * sc:y0 + 4 + (r_ + 1) * sc, cx + c_ * sc:cx + (c_ + 1) * sc] = NEON
            cx += 4 * sc


def chains(roads):
    """merge ways that share end points (same layer group) into continuous polylines"""
    key = lambda p: (round(p[0] * 2), round(p[1] * 2))
    ways = [list(map(tuple, r["line"])) for r in roads]
    used = [False] * len(ways); out = []
    ends = {}
    for i, w in enumerate(ways):
        ends.setdefault(key(w[0]), []).append(i); ends.setdefault(key(w[-1]), []).append(i)
    for i in range(len(ways)):
        if used[i]: continue
        used[i] = True; line = list(ways[i]); meta = [roads[i]]
        for side in (1, 0):                                  # grow at the end, then at the start
            while True:
                k = key(line[-1] if side else line[0]); nxt = None
                cand = [j for j in ends.get(k, []) if not used[j]]
                if len(ends.get(k, [])) != 2 or not cand: break  # stop at junctions (3+ ways) and dead ends
                j = cand[0]; w = ways[j]
                if key(w[0]) != k: w = w[::-1]
                used[j] = True; meta.append(roads[j])
                if side: line += w[1:]
                else: line = w[::-1][:-1] + line
        out.append((np.array(line, float), meta))
    return out


def smooth(P, eps=1.5, it=3):
    """Douglas-Peucker (straight stays straight) + Chaikin (bends round)"""
    import cv2
    if len(P) < 3: return P
    closed = np.hypot(*(P[0] - P[-1])) < 0.5
    Q = cv2.approxPolyDP(P.astype(np.float32).reshape(-1, 1, 2), eps, closed)[:, 0, :].astype(float)
    if not closed: Q[0], Q[-1] = P[0], P[-1]
    for _ in range(it):
        if len(Q) < 3: break
        R = [Q[0]]
        for a, b in zip(Q[:-1], Q[1:]): R += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        R.append(Q[-1]); Q = np.array(R)
    return Q


def curated_roads(w):
    """main roads only; links are kept only where they belong to a bridge chain crossing the track"""
    from scipy.spatial import cKDTree
    O = w.obj; tr = cKDTree(w.C)
    keep = [r for r in O["roads"] if r["cls"] in MAJOR]
    links = [r for r in O["roads"] if r["cls"].endswith("_link")]
    key = lambda p: (round(p[0] * 2), round(p[1] * 2))
    seed = [r for r in links if r["layer"] >= 1 and tr.query(np.array(r["line"]))[0].min() < 25]
    got = set(map(id, seed)); front = list(seed)
    mkeys = {key(p) for r in keep for p in (r["line"][0], r["line"][-1])}
    while front:                                             # follow the link chain down to a main road
        r = front.pop(); ek = {key(r["line"][0]), key(r["line"][-1])}
        for s in links:
            if id(s) in got: continue
            if ek & {key(s["line"][0]), key(s["line"][-1])}:
                got.add(id(s)); front.append(s)
    out = keep[:]
    if w.style.get("minor_roads"):                          # venue roads (service/unclassified): only long, continuous ones
        minor = [r for r in O["roads"] if r["cls"] in ("unclassified", "residential", "service") and r["layer"] < 1]
        for line, meta in chains(minor):
            if np.hypot(*np.diff(line, axis=0).T).sum() >= w.style.get("minor_min_len", 200):
                for m in meta: out.append(dict(m, width=min(m["width"], 6.0), cls="minor", oneway=True, lanes=1))
    for r in links:                                          # link roads at most 4 lanes (toll plazas would be 30 m wide)
        if id(r) not in got: continue
        if r["width"] > 15: r = dict(r, width=15.0, lanes=min(r["lanes"], 4))
        out.append(r)
    return out


def road_pieces(w):
    """main roads as continuous smoothed chains, then split into ground and bridge pieces on the SAME geometry:
    bridge = OSM bridge (layer >= 1) or the part (+-25 m) where the road really crosses the track
    (enters on one side, leaves on the other). Roads that only run alongside the track stay ground."""
    from scipy.spatial import cKDTree
    roads = curated_roads(w)
    if not roads: return []
    op, ol = [], []
    for r in roads:
        P = np.array(r["line"], float); seg = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
        ss = np.arange(0, cum[-1] + 1e-6, 2.0)
        op.append(np.stack([np.interp(ss, cum, P[:, k]) for k in (0, 1)], 1)); ol.append(np.full(len(ss), r["layer"]))
    okd = cKDTree(np.vstack(op)); olay = np.concatenate(ol)
    tkd = cKDTree(w.C); Tt = np.gradient(w.C, axis=0); Tt /= np.linalg.norm(Tt, axis=1)[:, None]
    pieces = []
    CH = chains(roads)
    from collections import Counter
    kk = lambda p: (round(p[0] * 2), round(p[1] * 2))
    deg = Counter(kk(p) for line, _ in CH for p in (line[0], line[-1]))
    allv = cKDTree(np.vstack([line for line, _ in CH])); vid = np.concatenate([np.full(len(l_), i) for i, (l_, _) in enumerate(CH)])
    def dead(p, ci):                                         # an end that joins nothing (no other road within 4 m)
        return deg[kk(p)] == 1 and not any(vid[j] != ci for j in allv.query_ball_point(p, 4.0))
    for ci, (line, meta) in enumerate(CH):
        dead0, dead1 = dead(line[0], ci), dead(line[-1], ci)
        clen = float(np.hypot(*np.diff(line, axis=0).T).sum())
        dtr = tkd.query(np.array([line[0], line[-1]]))[0]
        if ((dead0 and dtr[0] < w.half + 40) or (dead1 and dtr[1] < w.half + 40)) and clen < 800:
            continue                                         # stub that just runs up to the track and stops: leave it out
        wd = max(m["width"] for m in meta); L = smooth(line)
        seg = np.hypot(*np.diff(L, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
        if cum[-1] < 2: continue
        ss = np.arange(0, cum[-1], 1.0); ss = np.append(ss, cum[-1])
        Q = np.stack([np.interp(ss, cum, L[:, k]) for k in (0, 1)], 1)
        br = olay[okd.query(Q)[1]] >= 1
        d, j = tkd.query(Q); v = Q - w.C[j]
        side = np.sign(Tt[j, 0] * v[:, 1] - Tt[j, 1] * v[:, 0])
        near = d < w.half + 4
        lab, n = ndi.label(near)
        for i in range(1, n + 1):
            idx = np.nonzero(lab == i)[0]; a, b = idx[0] - 1, idx[-1] + 1
            if a >= 0 and b < len(Q) and side[a] != side[b]:
                br[max(0, a - 25):min(len(Q), b + 26)] = True
        cuts = np.nonzero(np.diff(br.astype(int)))[0] + 1
        parts = np.split(np.arange(len(Q)), cuts)
        # a ground stretch that mostly runs inside the green ring round the track is not drawn (it would be cut away);
        # a bridge leading onto such a stretch, or ending in nothing, would hang in mid-air -> dropped as well
        gone = [(not br[pt[0]]) and (d[pt] < w.half + 14).mean() > 0.5 for pt in parts]
        for k, part in enumerate(parts):
            i0_, i1_ = part[0], min(part[-1] + 1, len(Q) - 1)
            if i1_ - i0_ < 1 or gone[k]: continue
            isb = bool(br[part[0]])
            end0 = (k == 0 and dead0) or (k > 0 and gone[k - 1])
            end1 = (k == len(parts) - 1 and dead1) or (k < len(parts) - 1 and gone[k + 1])
            if isb and (end0 or end1): continue                                  # no bridge that ends in mid-air
            pieces.append(dict(line=Q[i0_:i1_ + 1], width=wd, meta=meta[0], bridge=isb,
                               caps=(k == 0, k == len(parts) - 1)))
    # loose ends: a ground piece whose end near the track connects to nothing that is drawn goes as well (repeat until stable)
    while True:
        pts = [(i, q) for i, p in enumerate(pieces) for q in p["line"][::2]]
        kd = cKDTree(np.array([q for _, q in pts])); owner = np.array([i for i, _ in pts])
        drop = set()
        for i, p in enumerate(pieces):
            if p["bridge"]: continue
            L = p["line"]; ln = float(np.hypot(*np.diff(L, axis=0).T).sum())
            for e in (L[0], L[-1]):
                if tkd.query(e)[0] < w.half + 40 and ln < 800 and not any(owner[j] != i for j in kd.query_ball_point(e, 4.0)):
                    drop.add(i)
        if not drop: break
        pieces = [p for i, p in enumerate(pieces) if i not in drop]
    return pieces


def draw_roads(w, A, pieces, bridge=False):
    """one outline per layer; bridges with full drop shadow and open ends; ground roads stop at the green ring round the track"""
    pieces = [p for p in pieces if p["bridge"] == bridge]
    allm = np.zeros((w.h, w.w), bool)
    if not pieces: return allm
    masks = []
    for p in pieces:
        m = w.mask_line(p["line"], p["width"], caps=(False, False))      # flat ends everywhere: no blobs at merges
        masks.append(m); allm |= m
    if bridge:                                               # shadow only where the deck is high: not on the last 12 m to each ramp
        body = np.zeros_like(allm)
        for p in pieces:
            L = p["line"]; seg = np.hypot(*np.diff(L, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
            mg = min(12.0, 0.25 * cum[-1]); sel_ = (cum >= mg) & (cum <= cum[-1] - mg)
            if sel_.sum() >= 2: body |= w.mask_line(L[sel_], p["width"], caps=(False, False))
        o = int(5 * 3); sh = np.zeros_like(allm); sh[o:, o:] = body[:-o, :-o]
        sel = sh & ~allm; A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)
    else:
        allm &= w.D > w.half + 14
    A[allm] = C_ROAD
    e = allm & ~ndi.binary_erosion(allm, iterations=1)
    if bridge:                                               # no line across the open ends (the road continues there)
        for p in pieces:
            for q_, c_ in ((p["line"][0], p["caps"][0]), (p["line"][-1], p["caps"][1])):
                q = w.to_art(q_); r_ = int(p["width"] * 3 * 0.6)
                e[max(0, int(q[1]) - r_):int(q[1]) + r_, max(0, int(q[0]) - r_):int(q[0]) + r_] = False
    A[e] = C_ROAD_EDGE
    keep_px = None if bridge else (w.D <= w.half + 14)
    saved = A[keep_px].copy() if keep_px is not None else None
    for p in pieces:
        L, wd, r0 = p["line"], p["width"], p["meta"]
        if r0["oneway"]:
            for k in range(1, r0["lanes"]): w.dashes(L, -wd / 2 + 0.5 + k * (wd - 1) / r0["lanes"])
        else:
            w.dashes(L, 0.25, dash=1000, gap=0, col=(230, 190, 50)); w.dashes(L, -0.25, dash=1000, gap=0, col=(230, 190, 50))
    if keep_px is not None: A[keep_px] = saved
    return allm


def crop(m, pad=14):
    """keep only the bounding box (+pad) of a full-size mask: (slice, sub-mask)"""
    ys, xs = np.nonzero(m)
    if not len(ys): return None
    sl = (slice(max(0, ys.min() - pad), min(m.shape[0], ys.max() + pad + 1)), slice(max(0, xs.min() - pad), min(m.shape[1], xs.max() + pad + 1)))
    return sl, m[sl].copy()


def rect_building(w, b):
    """rectified building outline: rectangle if it is close to one, else a simplified polygon"""
    import cv2
    art = np.round(w.to_art(np.array(b["poly"], float))).astype(np.float32)
    r = cv2.minAreaRect(art); ra = r[1][0] * r[1][1]; pa = cv2.contourArea(art)
    poly = cv2.boxPoints(r) if ra > 0 and pa / ra > 0.8 else cv2.approxPolyDP(art, 2.5 * 3, True)[:, 0, :]
    m = np.zeros((w.h, w.w), np.uint8); cv2.fillPoly(m, [np.round(poly).astype(np.int32)], 1)
    return m.astype(bool), pa / 9.0


FLAG_CELL = 36                                                   # 12 m flag pixels


def minimal_objects(O, C=None, near=0, far=0):
    """bg_minimal: keep only what tells the story - track, pit lane, stands and big buildings (stadiums, paddock), water"""
    def area(p):
        P = np.array(p, float); return 0.5 * abs(np.dot(P[:, 0], np.roll(P[:, 1], 1)) - np.dot(P[:, 1], np.roll(P[:, 0], 1)))
    K = dict(O)
    bb = [p for p in O["pitches"] if "baseball" in p.get("sport", "")]
    K["pitches"] = sorted(bb, key=lambda p: -area(p["poly"]))[:1]                    # the field inside the stadium
    K["_green"] = list(O.get("grass", [])) + list(O.get("woods", [])); K["_parking"] = list(O.get("parking", []))   # for the OSM run-off (topview)
    keep_near = []
    if C is not None and near > 0:                                     # trees close to the track stay (Marius 9 Dec)
        from scipy.spatial import cKDTree
        kd = cKDTree(C)
        K["trees"] = [t for t in O["trees"] if kd.query(t["p"])[0] < near]
        Tg = np.gradient(np.asarray(C, float), axis=0); Tg /= np.linalg.norm(Tg, axis=1)[:, None] + 1e-9
        rows = []
        for r in O["tree_rows"]:                                       # keep only stretches close to AND running along the track (no rows pointing away from it)
            L = np.asarray(r["line"], float); pts = []
            for a, b in zip(L[:-1], L[1:]):
                n = max(1, int(np.hypot(*(b - a)) / 3)); d = (b - a) / (np.hypot(*(b - a)) + 1e-9)
                for k in range(n): pts.append((a + (b - a) * k / n, d))
            run = []
            for p, d in pts + [(None, None)]:
                ok = False
                if p is not None:
                    dist, j = kd.query(p); ok = dist < near and abs(float(d @ Tg[j])) > 0.87       # within ~30 deg of the track direction
                if ok: run.append(p.tolist())
                else:
                    if len(run) >= 3: rows.append(dict(line=run))
                    run = []
        K["tree_rows"] = rows
        keep_near = ["trees", "tree_rows", "woods"]
    for k in ("parking", "naip_lots", "naip_plazas", "woods", "fields", "footways", "aisles", "trees", "tree_rows", "hedges", "roads", "grass", "raceways", "venues"):
        if k not in keep_near: K[k] = []
    K["buildings"] = [b for b in O["buildings"] if area(b["poly"]) > 2500 and not (b.get("kind") == "stadium_small" and area(b["poly"]) > 15000)]
    if C is not None and far > 0:                                      # nothing far from the track (Marius 10 Dec)
        from scipy.spatial import cKDTree
        from matplotlib.path import Path as MPath
        stad = [MPath(np.asarray(v["poly"], float)) for v in O.get("venues", []) if v.get("kind") == "stadium"]
        stad = [m for m in stad if any(m.contains_point(np.asarray(p["poly"], float).mean(0)) for p in K["pitches"])]   # only the stadium whose field we keep
        kd2 = cKDTree(C)
        close = lambda p: kd2.query(np.asarray(p, float))[0].min() < far or any(m.contains_point(np.asarray(p, float).mean(0)) for m in stad)   # stands inside a stadium stay
        for k in ("buildings", "grandstands", "bleachers", "water"):
            K[k] = [o for o in K.get(k, []) if close(o["poly"])]
    return K


def draw(w, A, xx, yy):
    if w.style.get("bg_minimal"): w.obj = minimal_objects(w.obj, w.C, w.half + w.style.get("bg_keep_trees_m", 0), w.style.get("bg_keep_objects_m", 0))
    O = w.obj; rng = np.random.default_rng(5)
    H, W = w.h, w.w; th, tw = H // T + 1, W // T + 1
    def tiles_of(m, thr=0.5):
        pad = np.zeros((th * T, tw * T), np.float32); pad[:H, :W] = m
        return pad.reshape(th, T, tw, T).mean((1, 3)) > thr
    def px_of(t):
        return np.repeat(np.repeat(t, T, 0), T, 1)[:H, :W]

    # ---- coverage from the data (only used to decide the tile class) ----
    park = np.zeros((H, W), bool); conc = np.zeros((H, W), bool); water = np.zeros((H, W), bool)
    for lot in O["parking"]: park |= w.mask_poly(lot["poly"])
    for o in O.get("naip_lots", []): park |= w.mask_poly(o["poly"])
    for o in O.get("naip_plazas", []): conc |= w.mask_poly(o["poly"])
    for o in O["water"]: water |= w.mask_poly(o["poly"])
    for c in O["canals"]:
        if c["width"] >= 5: water |= w.mask_line(c["line"], c["width"])
    pieces = road_pieces(w)
    wood = np.zeros((H, W), bool); field = np.zeros((H, W), bool); meadow = np.zeros((H, W), bool)
    for o in O.get("woods", []): wood |= w.mask_poly(o["poly"])
    for o in O.get("fields", []):
        if o.get("kind") == "meadow": meadow |= w.mask_poly(o["poly"])
        else: field |= w.mask_poly(o["poly"])
    from scipy.spatial import cKDTree
    tkd_ = cKDTree(w.C); race_m = np.zeros((H, W), bool); races = []
    for rw in O.get("raceways", []):                         # other circuits on site (karting, club circuits): own asphalt
        L_ = np.array(rw["line"], float)
        if len(L_) < 2: continue
        d_ = tkd_.query(L_)[0]
        if np.median(d_) < w.half + 6: continue                # shares the GP track
        ln_ = float(np.hypot(*np.diff(L_, axis=0).T).sum())
        if not rw.get("closed") and (ln_ < 300 or np.median(d_) < 40): continue   # short link pieces / alternative layouts hugging the GP track
        wd_ = 6.0 if "kart" in rw.get("sport", "") else 9.0
        races.append((L_, wd_)); race_m |= w.mask_line(L_, wd_)
    gst = []; gst_m = np.zeros((H, W), bool)
    for g in O.get("grandstands", []):
        m, _a = rect_building(w, g); gst_m |= m; c_ = crop(m)
        if c_: gst.append(c_ + (roof_colour(g),))
    road_m = np.zeros((H, W), bool)
    for p in pieces:
        if not p["bridge"]: road_m |= w.mask_line(p["line"], p["width"] + 3)
    bld = []; bld_m = np.zeros((H, W), bool)
    for b in O["buildings"]:
        m, area = rect_building(w, b)
        if b.get("kind") == "stadium_small" and area > 15000: continue      # stadium site outline (stands + pitch mapped separately)
        if area >= 250:
            bld_m |= m; c_ = crop(m)
            if c_: bld.append(c_ + (roof_colour(b),))
    st_m = w.mask_poly(O["stadium"]["outer"]) if O.get("stadium") else np.zeros((H, W), bool)
    pitch_m = np.zeros((H, W), bool)
    for pt in O["pitches"]: pitch_m |= w.mask_poly(pt["poly"])

    # ---- tile classes ----
    cls = np.full((th, tw), GRASS, np.uint8)
    cls[tiles_of(field | meadow)] = FIELD
    cls[tiles_of(wood)] = FOREST
    cls[tiles_of(conc)] = CONC
    cls[tiles_of(park, 0.4)] = PARK
    pit_zone = np.zeros((H, W), bool)
    for pl in O.get("pitlane", []):
        if w.style.get("pitlane") and pl.get("name") != w.style["pitlane"]: continue
        pit_zone |= w.mask_line(pl["line"], 2 * (w.half + 3.2 + 12 + 14 + 3))
    blocked = tiles_of(road_m | water | (w.D < w.half + 14) | st_m | pitch_m | pit_zone | bld_m | race_m | gst_m, 0.02)
    near_bld = tiles_of(ndi.binary_dilation(bld_m, iterations=T), 0.02)
    cls[near_bld & (cls == PARK)] = CONC                    # sidewalk round buildings
    cls[blocked & (cls != FOREST) & (cls != FIELD)] = GRASS
    cls[blocked & (cls == FOREST) & tiles_of(road_m | race_m | (w.D < w.half + 14) | bld_m | gst_m, 0.02)] = GRASS
    for c_ in (PARK, CONC, FOREST, FIELD):                                  # majority clean-up: no single stray tiles
        m = cls == c_
        m = ndi.binary_opening(m, structure=np.ones((2, 2), bool)); m = ndi.binary_closing(m, structure=np.ones((3, 3), bool)) & ~blocked
        cls[(cls == c_) & ~m] = GRASS; cls[m] = c_
    # concrete only as a purposeful plaza: next to a building / the stadium, at least 30 tiles, squared off when nearly a block
    bnear = tiles_of(ndi.binary_dilation(bld_m | st_m, iterations=10 * T), 0.02)
    lab, n = ndi.label(cls == CONC)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        reg = lab[sl] == i
        if reg.sum() < 30 or not (bnear[sl] & reg).any(): cls[sl][reg] = GRASS; continue
        if reg.mean() > 0.7: cls[sl][~blocked[sl] & (cls[sl] == GRASS)] = CONC
    lab, n = ndi.label(cls == PARK)                           # tiny car parks -> concrete
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    for i, s_ in enumerate(sizes, 1):
        if s_ < 24: cls[lab == i] = GRASS
    # ---- city (render_style.city): unmapped land outside every venue / campus / park = dense houses on a street grid ----
    city_streets = []
    if w.style.get("city") and not w.style.get("bg_minimal"):
        ven = np.zeros((H, W), bool)
        for v in O.get("venues", []): ven |= w.mask_poly(v["poly"])
        from scipy.spatial import ConvexHull
        hc = np.asarray(w.C, float); ven |= w.mask_poly(hc[ConvexHull(hc).vertices].tolist())     # never city inside the circuit (Interlagos infield)
        free = ~tiles_of(ven, 0.2) & ~tiles_of(water | st_m | pitch_m | pit_zone | race_m | gst_m | (w.D < w.half + 40) | wood | field | meadow | park, 0.02)
        free = ndi.binary_opening(free, structure=np.ones((4, 4), bool))
        cls[free] = CITY
        cm_ = px_of(cls == CITY)
        for r_ in O["roads"]:
            if r_["cls"] in ("residential", "unclassified", "living_street", "tertiary", "service") and r_["layer"] < 1:
                L_ = np.array(r_["line"], float); q = w.to_art(L_).astype(int)
                ins = [(0 <= x < W and 0 <= y < H and cm_[y, x]) for x, y in q]
                if np.mean(ins) > 0.5: city_streets.append(L_)

    # ---- paint tiles ----
    tyy, txx = yy // T, xx // T
    if w.style.get("bg_flag"):                                          # experiment (Marius 9 Dec): muted pixel flag of the race country instead of grass
        import flags as FLG
        nx_, ny_ = W // FLAG_CELL + 1, H // FLAG_CELL + 1; sc_ = w.style.get("bg_flag_emblem_scale", 1)
        ctr = None
        if w.style.get("bg_flag_emblem", True) and FLG.EMBLEM.get(w.style["bg_flag"]):                          # emblem where it is clearest of the track, inside the middle third
            em = FLG.EMBLEM[w.style["bg_flag"]]; eh, ew = len(em) * sc_, len(em[0]) * sc_
            Dc = w.D[::FLAG_CELL, ::FLAG_CELL]; best = -1e9
            for cy in range(eh // 2, ny_ - eh // 2):
                for cx in range(nx_ // 3 + ew // 2, 2 * nx_ // 3 - ew // 2 + 1):
                    v = Dc[max(0, cy - eh // 2):cy + eh // 2, max(0, cx - ew // 2):cx + ew // 2].min()
                    sc = (1000 if v > w.half + 12 else v) - np.hypot(cy - ny_ / 2, cx - nx_ / 2)      # clear of the track, then as central as possible
                    if sc > best: best, ctr = sc, (cy, cx)
        up = lambda F_: np.repeat(np.repeat(F_, FLAG_CELL, 0), FLAG_CELL, 1)[:H, :W]
        fade = w.style.get("bg_flag_fade")                              # [near m, range m]: greyer close to the track (Marius 9 Dec)
        rings = w.style.get("bg_flag_rings")                            # [halo m, ring m, n]: light halo round the track, then stepped pixel rings into the flag
        emb = w.style.get("bg_flag_emblem", True)
        if rings:
            halo, ring, n = rings
            Ff = up(FLG.world_flag(w.style["bg_flag"], nx_, ny_, 0.35, 0.84, ctr if emb else (-999, -999), sc_)).astype(float)
            hc = np.array(w.style.get("bg_flag_halo", (196, 190, 176)), float)
            Db = w.D[T // 2::T, T // 2::T]                                # distance per 3 m block -> blocky ring edges
            lev = np.clip(np.ceil((Db - (w.half + halo)) / ring), 0, n) / n
            q = np.repeat(np.repeat(lev, T, 0), T, 1); q = np.pad(q, ((0, max(0, H - q.shape[0])), (0, max(0, W - q.shape[1]))), mode="edge")[:H, :W]
            A[:] = (hc + (Ff - hc) * q[..., None]).astype(np.uint8)
        elif fade:
            Ff = up(FLG.world_flag(w.style["bg_flag"], nx_, ny_, 0.3, 0.84, ctr, sc_))       # far: some colour
            Fn = up(FLG.world_flag(w.style["bg_flag"], nx_, ny_, 0.95, 0.70, ctr, sc_))      # next to the track: almost grey
            t = np.clip((w.D - (w.half + fade[0])) / fade[1], 0, 1); t = t * t * (3 - 2 * t)
            bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16 - 0.5   # ordered pixel dither, 3 px blocks
            B_ = np.tile(np.repeat(np.repeat(bay, 3, 0), 3, 1), (H // 12 + 1, W // 12 + 1))[:H, :W]
            L = 4; q = np.clip(np.floor(t * L + 0.5 + B_), 0, L) / L
            A[:] = (Fn + (Ff - Fn) * q[..., None]).astype(np.uint8)
        else:
            A[:] = up(FLG.world_flag(w.style["bg_flag"], nx_, ny_, w.style.get("bg_flag_mute", 0.5), w.style.get("bg_flag_dark", 0.78), ctr, sc_)).astype(np.uint8)
        sp = np.random.default_rng(4).random((H // 3 + 1, W // 3 + 1)) < 0.07          # fine speckle like the brand paper (a checker would read as a 'transparent' PNG grid)
        sp = np.repeat(np.repeat(sp, 3, 0), 3, 1)[:H, :W]; A[sp] = (A[sp] * 0.92).astype(np.uint8)
    else: texture(A, np.ones((H, W), bool), "grass-textured", xx, yy)         # brand kit rev 3: textured neon grass
    fm = px_of(cls == FIELD)
    mead = px_of(cls == FIELD) & np.repeat(np.repeat(tiles_of(meadow), T, 0), T, 1)[:H, :W]
    texture(A, fm, "meadow", xx, yy)          # kit field-furrows is near-black (reads as asphalt) -> fields use the meadow texture
    wm = px_of(cls == FOREST)
    # woods: no canopy texture, only single kit tree crowns, dense and overlapping (Marius 9 Dec); grass underneath
    w.forest_trees = []
    rng_f = np.random.default_rng(17)
    for gy in range(0, H, 26):
        for gx in range(0, W, 26):
            x_, y_ = gx + int(rng_f.integers(-9, 10)) + (13 if (gy // 26) % 2 else 0), gy + int(rng_f.integers(-9, 10))
            if 0 <= x_ < W and 0 <= y_ < H and wm[y_, x_] and (not w.style.get("bg_minimal") or w.D[y_, x_] < w.half + w.style.get("bg_keep_trees_m", 0)):
                w.forest_trees.append((x_, y_))
    # a few grass tufts (brand kit) scattered on open grass, deterministic
    gt = cls == GRASS; rng_t = np.random.default_rng(21)
    for gy in range(24, H - 24, 44):
        for gx in range(24, W - 24, 44):
            x_, y_ = gx + int(rng_t.integers(-14, 15)), gy + int(rng_t.integers(-14, 15))
            if not w.style.get("bg_flag") and rng_t.random() < 0.35 and gt[y_ // T, x_ // T] and w.D[y_, x_] > w.half + 16: stamp(A, "grass-tuft", x_, y_)
    if (cls == CITY).any():                                    # houses: 3 x 3 tile cells, one house per cell (2-3 tiles), pavement between
        ct = px_of(cls == CITY); A[ct] = C_CITY_GND
        street_m = np.zeros((H, W), bool)
        for L_ in city_streets: street_m |= w.mask_line(L_, 7.0)
        rng_c = np.random.default_rng(33); CT = cls == CITY
        for ty in range(0, th - 2, 3):
            for tx in range(0, tw - 2, 3):
                if not CT[ty:ty + 3, tx:tx + 3].all() or rng_c.random() < 0.12: continue
                hh, ww_ = int(rng_c.integers(2, 4)), int(rng_c.integers(2, 4))
                oy, ox = int(rng_c.integers(0, 4 - hh)), int(rng_c.integers(0, 4 - ww_))
                y0, x0 = (ty + oy) * T + 1, (tx + ox) * T + 1; y1, x1 = y0 + hh * T - 2, x0 + ww_ * T - 2
                if y1 >= H or x1 >= W or street_m[y0:y1, x0:x1].any(): continue
                A[y0 + 3:y1 + 3, x0 + 3:x1 + 3] = (np.asarray(A[y0 + 3:y1 + 3, x0 + 3:x1 + 3], float) * 0.6).astype(np.uint8)   # shadow
                col = CITY_ROOFS[int(rng_c.integers(len(CITY_ROOFS)))]
                A[y0:y1, x0:x1] = col; A[y0:y1, x0] = PAPER; A[y0:y1, x1 - 1] = PAPER; A[y0, x0:x1] = PAPER; A[y1 - 1, x0:x1] = PAPER
                if hh * ww_ >= 6 and rng_c.random() < 0.5: A[y0 + 3:y0 + 6, x0 + 3:x0 + 7] = C_ROOF_AC                    # water tank / roof unit
        sm = street_m & ct; A[sm] = C_ROAD; A[sm & ~ndi.binary_erosion(sm, iterations=1)] = C_CITY_KERB
    cm = px_of(cls == CONC); A[cm] = C_CONC
    A[cm & ((xx % T == 0) | (yy % T == 0))] = C_CONC_J
    w.parked, w.palms_at = [], []
    lab, n = ndi.label(cls == PARK)
    carcols = [SECTOR["pink"], SECTOR["yellow"], SECTOR["blue"], SECTOR["purple"], INK, INK, (40, 40, 52), (40, 40, 52),
               (150, 150, 162), (150, 150, 162)]
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        reg = lab[sl] == i
        # row direction of this car park: the mapped aisles inside it, else E-W
        vert = False; votes = [0.0, 0.0]
        for a in O["aisles"] + [r for r in O["roads"] if r["cls"] == "service"]:
            L_ = np.array(a["line"], float)
            for p0, p1 in zip(L_[:-1], L_[1:]):
                q = w.to_art((p0 + p1) / 2).astype(int); ty_, tx_ = q[1] // T - sl[0].start, q[0] // T - sl[1].start
                if 0 <= ty_ < reg.shape[0] and 0 <= tx_ < reg.shape[1] and reg[ty_, tx_]:
                    d = p1 - p0; votes[int(abs(d[0]) < abs(d[1]))] += float(np.hypot(*d))
        vert = votes[1] > votes[0]
        R = reg.T if vert else reg
        r0 = (sl[1].start if vert else sl[0].start)          # global tile index across the rows
        kind = np.zeros(R.shape, np.uint8)                   # 0 drive, 1 bay (row A), 2 bay (row B), 3 aisle
        for b0 in range(-((r0) % 6), R.shape[0], 6):         # module bands on the global grid
            rows = range(b0, b0 + 6)
            if b0 < 0 or b0 + 6 > R.shape[0]: continue
            full = R[b0:b0 + 6].all(0)
            idx = np.nonzero(full)[0]
            for seg in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1) if len(idx) else []:
                if len(seg) < 5: continue
                a, b = seg[0] + 1, seg[-1]                     # first and last column stay drive
                kind[b0:b0 + 2, a:b] = 1; kind[b0 + 4:b0 + 6, a:b] = 2; kind[b0 + 2:b0 + 4, a:b] = 3
        # only modules + one drive tile around them stay car park; leftovers become grass
        K = kind.T if vert else kind
        dist = ndi.distance_transform_cdt(K == 0, metric="chessboard")
        keepT = reg & (dist >= 0) & (dist <= 1) if (K > 0).any() else np.zeros_like(reg)
        sub = cls[sl]; sub[reg & ~keepT] = GRASS; reg = keepT
        # paint this car park
        ty0, tx0 = sl[0].start, sl[1].start
        for (ty, tx) in zip(*np.nonzero(reg)):
            y0, x0 = (ty0 + ty) * T, (tx0 + tx) * T
            if y0 >= H or x0 >= W: continue
            A[y0:y0 + T, x0:x0 + T] = C_ASPH
        # bay lines at every bay start + closing line at the run end; medians on the outer side of each module
        rk = kind
        for r in range(rk.shape[0]):
            for c in range(rk.shape[1]):
                k = rk[r, c]
                if k not in (1, 2): continue
                gy, gx = (c, r) if vert else (r, c)
                y0, x0 = (ty0 + gy) * T, (tx0 + gx) * T
                # bay line along the across-direction at the tile's start (and end of run)
                if vert:
                    A[y0, x0:x0 + T] = C_LINE
                    if c + 1 < rk.shape[1] and rk[r, c + 1] != k: A[y0 + T - 1, x0:x0 + T] = C_LINE
                else:
                    A[y0:y0 + T, x0] = C_LINE
                    if c + 1 < rk.shape[1] and rk[r, c + 1] != k: A[y0:y0 + T, x0 + T - 1] = C_LINE
        # medians and cars, row by row
        for r in range(0, rk.shape[0]):
            ra = rk[r]
            if not (ra == 1).any() and not (ra == 2).any(): continue
            first = (r == 0 or rk[r - 1].max() == 0 or (rk[r - 1] == 2).any()) and (ra == 1).any()
            last = (r + 1 == rk.shape[0] or (rk[r + 1] == 1).any() or rk[r + 1].max() == 0) and (ra == 2).any()
            for c in np.nonzero((ra == 1) | (ra == 2))[0]:
                gy, gx = (c, r) if vert else (r, c)
                y0, x0 = (ty0 + gy) * T, (tx0 + gx) * T
                if first and ra[c] == 1:                     # median on the outer side of row A
                    if vert: A[y0:y0 + T, x0:x0 + 3] = C_MED
                    else: A[y0:y0 + 3, x0:x0 + T] = C_MED
                    if (tx0 + gx + ty0 + gy) % 5 == 0: w.palms_at.append((x0 + (1 if vert else 4), y0 + (4 if vert else 1)))
                if last and ra[c] == 2:
                    if vert: A[y0:y0 + T, x0 + T - 3:x0 + T] = C_MED
                    else: A[y0 + T - 3:y0 + T, x0:x0 + T] = C_MED
        # cars: one per bay (2 tiles deep), 25 % occupied
        for r in range(rk.shape[0] - 1):
            for c in range(rk.shape[1]):
                k = rk[r, c]
                if k in (1, 2) and rk[r + 1, c] == k and (r == 0 or rk[r - 1, c] != k) and rng.random() < 0.25:
                    gy, gx = (c, r) if vert else (r, c)
                    y0, x0 = (ty0 + gy) * T, (tx0 + gx) * T
                    cx_, cy_ = (x0 + T, y0 + 5) if vert else (x0 + 5, y0 + T)
                    w.parked.append((float(cx_), float(cy_), not vert, carcols[rng.integers(len(carcols))], k == 2))
    pk = px_of(cls == PARK); A[pk & ~ndi.binary_erosion(pk, iterations=1)] = C_KERB
    w.parked = [c for c in w.parked if pk[min(H - 1, int(c[1])), min(W - 1, int(c[0]))]]
    w.palm_ok = np.ones((H, W), bool)

    # ---- curated objects ----
    for wt in O["water"]:
        m = w.mask_poly(wt["poly"]); A[m] = C_WATER; deep = ndi.binary_erosion(m, iterations=9); A[deep] = C_WATER2
        A[deep & ((yy % 12) == 0) & (((xx + (yy // 12) * 5) % 16) < 5)] = (140, 236, 255)    # little pixel waves
        A[m & ~ndi.binary_erosion(m, iterations=2)] = INK
    for c in O["canals"]:
        if c["width"] >= 5: A[w.mask_line(c["line"], c["width"])] = C_WATER
    for pt in O["pitches"]:
        m = w.mask_poly(pt["poly"]); e = m & ~ndi.binary_erosion(m, iterations=2)
        if "tennis" in pt["sport"]: A[m] = (60, 118, 168); A[e] = (236, 236, 230)
        else: A[m] = (70, 160, 66); A[m & (((xx + yy) // 15) % 2 == 0)] = (82, 174, 74); A[e] = (236, 236, 230)
    for L_, wd_ in races:                                     # other circuits: plain asphalt with white edges, no markings
        m_ = w.mask_line(L_, wd_) & (w.D > w.half + 2)
        A[m_] = (84, 84, 92); A[m_ & ~ndi.binary_erosion(m_, iterations=1)] = (226, 226, 220)
    draw_roads(w, A, pieces)
    w.bld_mask = np.zeros((H, W), bool)
    for sl, m, rc in bld:
        w.bld_mask[sl] |= m; o = 9; Ar = A[sl]
        sh = np.zeros_like(m); sh[o:, o:] = m[:-o, :-o]; sel = sh & ~m; Ar[sel] = (np.asarray(Ar[sel], float) * 0.55).astype(np.uint8)
        Ar[m] = rc or C_ROOF; Ar[m & ~ndi.binary_erosion(m, iterations=2)] = tuple(int(v * 0.8) for v in rc) if rc else C_ROOF_EDGE
        inner = ndi.binary_erosion(m, iterations=6); yy_l, xx_l = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        Ar[inner & ((yy_l % 24) < 3) & ((xx_l % 30) < 4)] = C_ROOF_AC                 # roof units
        outline(Ar, m)
    for sl, m, rc in gst:                                     # grandstands: white roof with seat-row stripes along the stand (or the mapped roof colour)
        o = 12; Ar = A[sl]; sh = np.zeros_like(m); sh[o:, o:] = m[:-o, :-o]; sel = sh & ~m
        Ar[sel] = (np.asarray(Ar[sel], float) * 0.55).astype(np.uint8)
        ys_, xs_ = np.nonzero(m)
        if len(ys_) < 4: continue
        cov = np.cov(np.stack([xs_, ys_]).astype(float)); ev, evec = np.linalg.eigh(cov); u = evec[:, 1]
        across = np.round(xs_ * -u[1] + ys_ * u[0]).astype(int)
        ca, cb = (rc, tuple(int(v * 0.85) for v in rc)) if rc else (INK, (206, 198, 180))
        Ar[ys_, xs_] = np.where(((across // 2) % 2 == 0)[:, None], ca, cb)
        Dl = w.D[sl]; dm = Dl[m].min()
        Ar[m & (Dl < dm + 2.5)] = SECTOR["purple"]                                  # seat rows facing the track
        Ar[m & ~ndi.binary_erosion(m, iterations=1)] = C_ROOF_EDGE
        outline(Ar, m)
        w.bld_mask[sl] |= m
    for b in O["bleachers"]: w.bleacher(A, b)
    if O.get("stadium"): w.stadium(A, O["stadium"], xx, yy, rng)
    w._tile_pieces = pieces
    w.tree_block = px_of(cls == PARK) | road_m


def draw_bridges(w, A):
    draw_roads(w, A, getattr(w, "_tile_pieces", []), bridge=True)
