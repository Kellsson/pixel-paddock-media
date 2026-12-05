"""Tile world for the top-view engine (GTA-2 idea): the surroundings of a track are built from a fixed 3 m tile grid
plus a short list of curated main objects. Nothing is traced 1:1 from OSM any more.

  tiles   : grass | concrete | car park       (from OSM/NAIP coverage, majority per tile, cleaned)
  car park: fixed module of 6 tiles across the rows  [bays 2 | aisle 2 | bays 2], one bay = one tile (3 m) wide,
            so a half bay cannot exist; run ends are drive tiles; green median between modules
  objects : track + pit lane (topview), stadium, large buildings (rectified), main roads (motorway/trunk/primary/
            secondary/tertiary only, no links/service/residential), bridges as whole chains with full shadows,
            water, pitches, trees
"""
import math
import numpy as np
import scipy.ndimage as ndi

T = 9                                   # tile size in art px (3 m at PPM 3)
MAJOR = ("motorway", "trunk", "primary", "secondary", "tertiary")
GRASS, CONC, PARK = 0, 1, 2
C_GRASS, C_GRASS2 = (96, 158, 74), (101, 164, 78)
C_CONC, C_CONC_J = (192, 188, 178), (178, 174, 164)
C_ASPH, C_LINE, C_MED, C_KERB = (100, 100, 108), (214, 214, 206), (98, 160, 76), (176, 172, 162)
C_ROAD, C_ROAD_EDGE = (78, 78, 86), (210, 210, 204)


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


def rect_building(w, b):
    """rectified building outline: rectangle if it is close to one, else a simplified polygon"""
    import cv2
    art = np.round(w.to_art(np.array(b["poly"], float))).astype(np.float32)
    r = cv2.minAreaRect(art); ra = r[1][0] * r[1][1]; pa = cv2.contourArea(art)
    poly = cv2.boxPoints(r) if ra > 0 and pa / ra > 0.8 else cv2.approxPolyDP(art, 2.5 * 3, True)[:, 0, :]
    m = np.zeros((w.h, w.w), np.uint8); cv2.fillPoly(m, [np.round(poly).astype(np.int32)], 1)
    return m.astype(bool), pa / 9.0


def draw(w, A, xx, yy):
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
    road_m = np.zeros((H, W), bool)
    for p in pieces:
        if not p["bridge"]: road_m |= w.mask_line(p["line"], p["width"] + 3)
    bld = []; bld_m = np.zeros((H, W), bool)
    for b in O["buildings"]:
        m, area = rect_building(w, b)
        if area >= 250: bld.append(m); bld_m |= m
    st_m = w.mask_poly(O["stadium"]["outer"]) if O.get("stadium") else np.zeros((H, W), bool)
    pitch_m = np.zeros((H, W), bool)
    for pt in O["pitches"]: pitch_m |= w.mask_poly(pt["poly"])

    # ---- tile classes ----
    cls = np.full((th, tw), GRASS, np.uint8)
    cls[tiles_of(conc)] = CONC
    cls[tiles_of(park, 0.4)] = PARK
    pit_zone = np.zeros((H, W), bool)
    for pl in O.get("pitlane", []): pit_zone |= w.mask_line(pl["line"], 2 * (w.half + 3.2 + 12 + 14 + 3))
    blocked = tiles_of(road_m | water | (w.D < w.half + 14) | st_m | pitch_m | pit_zone | bld_m, 0.02)
    near_bld = tiles_of(ndi.binary_dilation(bld_m, iterations=T), 0.02)
    cls[near_bld & (cls == PARK)] = CONC                    # sidewalk round buildings
    cls[blocked] = GRASS
    for c_ in (PARK, CONC):                                  # majority clean-up: no single stray tiles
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

    # ---- paint tiles ----
    tyy, txx = yy // T, xx // T
    A[:] = np.where((((tyy // 2 + txx // 2) % 2) == 0)[..., None], C_GRASS, C_GRASS2)
    cm = px_of(cls == CONC); A[cm] = C_CONC
    A[cm & ((xx % T == 0) | (yy % T == 0))] = C_CONC_J
    w.parked, w.palms_at = [], []
    lab, n = ndi.label(cls == PARK)
    carcols = [(196, 40, 40), (232, 232, 228), (232, 232, 228), (40, 44, 52), (40, 44, 52), (150, 154, 162),
               (150, 154, 162), (52, 96, 170), (120, 124, 132), (226, 170, 40)]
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
        m = w.mask_poly(wt["poly"]); A[m] = (52, 120, 196); A[m & ~ndi.binary_erosion(m, iterations=2)] = (176, 172, 160)
    for c in O["canals"]:
        if c["width"] >= 5: A[w.mask_line(c["line"], c["width"])] = (52, 120, 196)
    for pt in O["pitches"]:
        m = w.mask_poly(pt["poly"]); e = m & ~ndi.binary_erosion(m, iterations=2)
        if "tennis" in pt["sport"]: A[m] = (60, 118, 168); A[e] = (236, 236, 230)
        else: A[m] = (70, 160, 66); A[m & (((xx + yy) // 15) % 2 == 0)] = (82, 174, 74); A[e] = (236, 236, 230)
    draw_roads(w, A, pieces)
    w.bld_mask = np.zeros((H, W), bool)
    for m in bld:
        w.bld_mask |= m; o = 9
        sh = np.zeros_like(m); sh[o:, o:] = m[:-o, :-o]; sel = sh & ~m; A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)
        A[m] = (214, 216, 224); A[m & ~ndi.binary_erosion(m, iterations=2)] = (160, 162, 174)
    for b in O["bleachers"]: w.bleacher(A, b)
    if O.get("stadium"): w.stadium(A, O["stadium"], xx, yy, rng)
    w._tile_pieces = pieces
    w.tree_block = px_of(cls == PARK) | road_m


def draw_bridges(w, A):
    draw_roads(w, A, getattr(w, "_tile_pieces", []), bridge=True)
