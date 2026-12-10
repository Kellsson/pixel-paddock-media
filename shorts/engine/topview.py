"""Pixel Paddock TOP VIEW world (GTA-2-like, 16:9 long-form).
One art pixel = 1/3 m; frames are cropped from a pre-rendered world map and scaled x2 (6 px per metre at 1920x1080).
The track is the real racing line from OpenF1 position data; the surroundings are drawn procedurally around it
(grass, kerbs, gravel, barriers, trees, water, pit building, grandstands with crowd). Cars come from the car library
(toolkit/cars, view "top_s"), rotated at screen resolution, with drop shadows.
World coordinates: metres, x east, y north (OpenF1 x/y * 0.1). Art y points down."""
import os, sys, math, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "toolkit"))
import replay as RP
from cars import sprite as car_sprite

PPM = 3            # art pixels per metre
UP = 2             # art pixel -> screen pixels
W, H = 1920, 1080
B = RP.BRAND
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

COL = dict(
    grass_a=(70, 150, 56), grass_b=(60, 136, 50), grass_c=(52, 120, 44),
    asphalt=(36, 33, 29), asphalt2=(33, 30, 26), line=(236, 227, 207),
    kerb_r=(232, 35, 63), kerb_w=(236, 227, 207), gravel=(226, 190, 116), gravel2=(212, 176, 104),
    barrier=(34, 34, 38), barrier_r=(220, 40, 40), wall=(186, 186, 190),
    water=(0, 214, 255), water2=(0, 172, 240), water3=(110, 180, 236), sand=(226, 210, 160),
    tree=(36, 104, 46), tree2=(52, 132, 58), tree3=(86, 168, 72), shadow=(24, 52, 24),
    roof=(150, 152, 160), roof2=(120, 122, 130), roof3=(184, 186, 194), pitlane=(70, 70, 78),
    seat=(90, 92, 104), seat2=(70, 72, 84), path=(206, 196, 168),
)


def smooth_closed(P, k=4):
    for _ in range(k): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    return P


def resample_closed(P, step):
    Q = np.vstack([P, P[:1]]); seg = np.hypot(*np.diff(Q, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.arange(0, cum[-1], step)
    return np.stack([np.interp(s, cum, Q[:, 0]), np.interp(s, cum, Q[:, 1])], 1), cum[-1]


def simplify_landcover(cls):
    """generalise a 1 m landcover grid into calm, readable areas (GTA-like): parking medians as straight strips,
    no specks, no shards. 0 asphalt 1 concrete 2 grass 3 trees 4 water 5 roof 6 runoff 7 soil"""
    c = cls.copy(); valid = c != 255
    soil = c == 7
    med = ndi.binary_opening(soil, structure=np.ones((1, 14))) | ndi.binary_opening(soil, structure=np.ones((14, 1)))
    c[soil] = 0; c[med] = 2                                    # dry medians -> grass strips, rest -> asphalt
    best, cnt = c.copy(), np.zeros(c.shape, np.float32)       # majority over 5 m
    for v in range(8):
        m = ndi.uniform_filter((c == v).astype(np.float32), 7)
        sel = m > cnt; best[sel] = v; cnt[sel] = m[sel]
    c = np.where(valid, best, 255).astype(np.uint8)
    hole = np.zeros(c.shape, bool)
    for v, mn in ((1, 150), (2, 120), (3, 60), (4, 400), (5, 350), (6, 80)):
        lab, n = ndi.label(c == v)
        if n == 0: continue
        sz = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
        small = np.isin(lab, 1 + np.nonzero(sz < mn)[0]); hole |= small
        if v == 5:                                             # roofs must be compact buildings, not shards
            objs = ndi.find_objects(lab)
            for k in range(1, n + 1):
                if sz[k - 1] < mn or objs[k - 1] is None: continue
                sl = objs[k - 1]; sub = lab[sl] == k
                ys, xs = np.nonzero(ndi.binary_fill_holes(sub))
                try:
                    from scipy.spatial import ConvexHull
                    hull = ConvexHull(np.stack([xs, ys], 1)).volume
                    if len(ys) / max(hull, 1) < 0.72:
                        hv = hole[sl]; hv[sub] = True
                except Exception: pass
    c[hole] = 255
    fill = (c == 255) & valid
    _, (iy, ix) = ndi.distance_transform_edt(fill | ~valid & False, return_indices=True)
    c[fill] = c[iy[fill], ix[fill]]
    c[~valid] = 255
    return c


class World:
    """centre: (N,2) closed racing line in metres. start_s: arc length of the start line. pit_side: +1 left / -1 right."""
    def __init__(self, centre, start_s, half=6.5, margin=120, seed=1, pit=(-330, 230), pit_side=None, lake=True, pit_path=None, biome="park", landcover=None, objects=None, samples=None, style=None):
        self.style = style or {}
        self.samples = samples              # (N,2) car positions in metres: track width follows where cars really drove
        self.obj = json.load(open(objects)) if objects else None
        self.palms_at, self.parked = [], []
        self.pit_path, self.biome = pit_path, biome
        self.lc = dict(np.load(landcover, allow_pickle=True)) if landcover else None
        if self.lc is not None: self.lc["cls"] = simplify_landcover(self.lc["cls"])
        C, _ = resample_closed(centre, 1.0)
        C = ndi.gaussian_filter1d(C, 7, axis=0, mode="wrap")      # remove GPS jitter, keep corners
        C, self.L = resample_closed(C, 1.0)
        if isinstance(start_s, tuple):                 # (grid point of the pole car, launch direction, metres ahead)
            pt, dr, ahead = start_s
            tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
            dd = np.hypot(*(C - pt).T); dd[(tg @ dr) < 0.8] = 1e9
            start_s = int(np.argmin(dd)) + ahead
        self.C = np.roll(C, -int(start_s), 0)          # s = 0 at the start line
        self.T = np.gradient(self.C, axis=0); self.T /= np.linalg.norm(self.T, axis=1)[:, None]
        self.Nrm = np.stack([-self.T[:, 1], self.T[:, 0]], 1)   # left normal
        ang = np.unwrap(np.arctan2(self.T[:, 1], self.T[:, 0]))
        self.curv = np.gradient(ang) ; self.curv = ndi.uniform_filter1d(self.curv, 25, mode="wrap")
        self.half = half
        lo, hi = self.C.min(0) - margin, self.C.max(0) + margin
        self.x0, self.y1 = lo[0], hi[1]
        self.w, self.h = int((hi[0] - lo[0]) * PPM), int((hi[1] - lo[1]) * PPM)
        self.rng = np.random.default_rng(seed)
        if pit_side is None:                           # pit on the inside of the loop
            area = 0.5 * np.sum(self.C[:, 0] * np.roll(self.C[:, 1], -1) - np.roll(self.C[:, 0], -1) * self.C[:, 1])
            pit_side = 1 if area > 0 else -1           # counter-clockwise loop -> inside is on the left
        self.pit_side, self.pit = pit_side, pit
        self.lake = lake
        self.build()

    # coordinate transforms
    def to_art(self, p):
        p = np.asarray(p, float); return np.stack([(p[..., 0] - self.x0) * PPM, (self.y1 - p[..., 1]) * PPM], -1)

    def build(self):
        h, w, rng = self.h, self.w, self.rng
        A = np.zeros((h, w, 3), np.uint8)
        # distance to centre line + nearest arc length
        mask = np.ones((h, w), bool)
        P = self.to_art(self.C); Pi = np.clip(np.round(P).astype(int), 0, [w - 1, h - 1])
        mask[Pi[:, 1], Pi[:, 0]] = False
        sidx = np.full((h, w), -1, np.int32); sidx[Pi[:, 1], Pi[:, 0]] = np.arange(len(P))
        D, (iy, ix) = ndi.distance_transform_edt(mask, return_indices=True)
        D = (D / PPM).astype(np.float32); S = sidx[iy, ix]
        if self.samples is not None:        # local half-width = widest line any car used here + car half width
            from scipy.spatial import cKDTree as _KD
            dd, jj = _KD(self.C).query(self.samples)
            hp = np.zeros(len(self.C)); np.maximum.at(hp, jj, np.where(dd < 13, dd, 0))
            hp = ndi.maximum_filter1d(hp, 31, mode="wrap"); hp = ndi.gaussian_filter1d(hp, 12, mode="wrap")
            self.hp = np.clip(hp + 1.2, self.half, self.half + 3)
            D = D - (self.hp[S] - self.half).astype(np.float32)     # normalised: |D| <= half means on track
        del iy, ix
        # inside of the loop
        from PIL import ImageDraw
        pm = Image.new("L", (w, h), 0); ImageDraw.Draw(pm).polygon([tuple(q) for q in P], fill=1)
        inside = np.asarray(pm, bool)
        yy, xx = np.mgrid[0:h, 0:w]
        bay = BAYER[yy % 4, xx % 4]
        # grass with mowing stripes and soft noise
        noise = ndi.gaussian_filter(rng.random((h // 8 + 1, w // 8 + 1)), 2)
        noise = np.kron(noise, np.ones((8, 8)))[:h, :w]
        stripe = ((xx + yy) // (12 * PPM)) % 2
        self.lc_runoff = np.zeros((h, w), bool)
        g = np.where(stripe[..., None] == 1, COL["grass_a"], COL["grass_b"])
        dark = (noise - noise.mean()) / (noise.std() + 1e-6)
        A[:] = g; A[(dark > 0.9) & (bay > 0.4)] = COL["grass_c"]
        if self.biome == "parking" and self.lc is None and self.obj is None: self.parking(A, D, xx, yy, bay)
        if self.lc is not None and self.obj is None: self.paint_landcover(A, D, xx, yy, bay)
        if self.obj is not None:
            self.A = A; self.D = D
            if "aisles" in self.obj:
                if self.style.get("tiles"):
                    import tileworld; tileworld.draw(self, A, xx, yy)
                else: self.draw_osm(A, xx, yy, bay)
            else: self.draw_objects(A, xx, yy, bay)
        curv = np.abs(self.curv[S]); side = np.sign(((np.stack([xx, yy], -1) - P[S]) * self.to_art_dir(self.Nrm[S])).sum(-1))
        outer_turn = np.sign(self.curv[S]) * side < 0       # outside of a bend
        # lake: deep inside the loop (Albert Park style parkland water), shoreline sand
        if self.lake and self.lc is None and self.obj is None:
            Lk = inside & (D > 70)
            Lk = ndi.binary_opening(Lk, iterations=6)
            dl = ndi.distance_transform_edt(Lk) / PPM
            A[Lk] = COL["water"]
            A[Lk & (dl > 6) & (bay > 0.75)] = COL["water2"]
            A[Lk & (dl < 1.2)] = COL["sand"]
            self.lake_mask = Lk
        else:
            self.lake_mask = np.zeros((h, w), bool)
        # gravel traps outside fast bends
        grav = outer_turn & (curv > 0.018) & (D > self.half + 2) & (D < self.half + 26) & (self.lc is None) & (self.obj is None)
        grav = ndi.binary_opening(grav, iterations=3)
        A[grav] = np.where((bay[grav] > 0.5)[:, None], COL["gravel"], COL["gravel2"])
        # tyre barrier at the edge of run-off / along the track
        bar = ((D > self.half + 26) & (D < self.half + 27.2) & ndi.binary_dilation(grav, iterations=4)) | \
              ((D > self.half + 9) & (D < self.half + 10.0) & ~ndi.binary_dilation(grav, iterations=10))
        if self.lc is not None or self.obj is not None:   # real venue: walls are drawn with the verge below
            bar = np.zeros_like(D, bool)
        A[bar] = COL["barrier"] if self.lc is None else COL["wall"]
        if self.lc is None and self.obj is None: A[bar & (((xx + yy) // 3) % 4 == 0)] = COL["barrier_r"]
        # asphalt + edge lines + kerbs in bends
        trk = D <= self.half
        A[trk] = np.where((bay[trk] > 0.18)[:, None], COL["asphalt"], COL["asphalt2"])
        edge = (D > self.half - 0.5) & (D <= self.half)
        A[edge] = self.style.get("limit_line", COL["line"])
        if self.obj is not None and self.style.get("layout") == "circuit":
            # permanent circuit (Silverstone style): tarmac shoulder, wide tarmac run-off outside bends, gravel traps from OSM,
            # grass in between, armco/tyre line at the outer edge of all run-off; no walls at the track edge
            sh_ = (D > self.half) & (D <= self.half + 1.5)
            # run-off width follows the curvature smoothly along the lap (crescents, no blocky ends)
            k_ = np.abs(self.curv); wprof = ndi.gaussian_filter1d(np.clip((k_ - 0.004) * 1400, 0, 20), 18, mode="wrap")
            wprof[wprof < 3] = 0
            ro = outer_turn & (D > self.half) & (D <= self.half + wprof[S])
            ro = ndi.binary_opening(ndi.binary_closing(ro, iterations=PPM), iterations=PPM) & (D > self.half)   # clean edges
            # disused old track (obj["old_track"] polylines): one smooth band that peels off the track tangentially (Interlagos, Junção)
            old_ms = []
            for ol in self.obj.get("old_track", []):
                L_ = np.asarray(ol["line"], float); Ct = np.asarray(self.C, float); n_c = len(Ct)
                i_a = int(np.argmin(np.hypot(*(Ct - L_[0]).T))); i_b = int(np.argmin(np.hypot(*(Ct - L_[-1]).T)))
                pre = Ct[[(i_a - k) % n_c for k in range(40, 0, -2)]]; post = Ct[[(i_b + k) % n_c for k in range(2, 42, 2)]]
                L_ = np.vstack([pre, L_, post])
                seg_ = np.hypot(*np.diff(L_, axis=0).T); cs2 = np.concatenate([[0], np.cumsum(seg_)])
                u_ = np.arange(0, cs2[-1], 2.0); L_ = np.stack([np.interp(u_, cs2, L_[:, 0]), np.interp(u_, cs2, L_[:, 1])], 1)
                L_ = np.stack([ndi.gaussian_filter1d(L_[:, 0], 6, mode="nearest"), ndi.gaussian_filter1d(L_[:, 1], 6, mode="nearest")], 1)   # calm curves
                om = self.mask_line(L_, ol.get("width", 11.0)) & (D > self.half + 0.6)
                old_ms.append(om)
            if old_ms:                                                    # old track + the run-off it touches = one calm asphalt area (no slivers)
                om_ = np.any(old_ms, 0); near_ = ndi.binary_dilation(om_, iterations=25 * PPM)
                edt = ndi.distance_transform_edt
                close_ = lambda m, r: edt(edt(~m) <= r) > r                    # round (disc) closing / opening - no 45 deg stairs
                open_ = lambda m, r: edt(~(edt(m) > r)) <= r
                U_ = close_(om_ | (ro & near_) | ((D <= self.half + 1) & near_), 10 * PPM) & (D > self.half)
                U_ = open_(U_, 3 * PPM) | om_
                ro &= ~U_; old_ms = [U_]
            # real run-off from OSM where it matters (render_style.runoff_osm = [[s0, s1, max m], ...]): everything near the track in
            # that stretch that is not mapped grass / wood / car park / building = asphalt (Interlagos: Senna S, old track at Junção)
            osm_ro = np.zeros_like(D, bool)
            if self.style.get("runoff_osm"):
                cs_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.C, axis=0).T))])
                green = np.zeros_like(D, bool)
                for g in self.obj.get("_green", self.obj.get("grass", []) + self.obj.get("woods", [])) + self.obj.get("_parking", self.obj.get("parking", [])):
                    green |= self.mask_poly(g["poly"])
                green |= getattr(self, "bld_mask", np.zeros_like(D, bool))
                self.osm_ro_paint = np.zeros_like(D, bool)
                for e in self.style["runoff_osm"]:
                    e = e if isinstance(e, dict) else dict(s=e[:2], max=e[2])
                    i0, i1 = np.searchsorted(cs_, e["s"][0]), np.searchsorted(cs_, e["s"][1])
                    mx_ = e["max"]
                    if isinstance(mx_, list):                                  # [[s, m], ...]: reach varies along the stretch
                        prof = np.interp(cs_[np.minimum(S, len(cs_) - 1)], [p[0] for p in mx_], [p[1] for p in mx_]); mx_ = prof
                    m_ = (S >= i0) & (S <= i1) & (D > self.half) & (D <= self.half + mx_) & ~green
                    if e.get("side") in ("left", "right"): m_ &= (side > 0) if e["side"] == "left" else (side < 0)
                    sm = int(e.get("smooth", 1.5) * PPM)                     # bigger = calmer outline
                    ed_ = ndi.distance_transform_edt                           # round closing + opening (no 45 deg stairs)
                    m_ = ed_(ed_(~m_) <= sm) > sm; m_ = ed_(~(ed_(m_) > sm)) <= sm
                    m_ &= (D > self.half) & ~green
                    lab_, n_ = ndi.label(m_); keep_ = np.unique(lab_[m_ & (D <= self.half + 2)])
                    m_ = np.isin(lab_, keep_[keep_ > 0]); osm_ro |= m_
                    if e.get("paint") == "all": self.osm_ro_paint |= m_
                ro |= osm_ro
            grav = np.zeros_like(D, bool)
            for g in self.obj.get("gravel", []):
                m_ = self.mask_poly(g["poly"])
                if (m_ & (D < self.half + 40)).any(): grav |= m_
            grav &= (D > self.half + 1.5) & (D <= self.half + 60)
            grav = ndi.binary_opening(grav, iterations=int(1.5 * PPM))
            if self.style.get("gravel_runoff"):                          # OSM gravel that is asphalt today (Barcelona): calm run-off areas
                r_ = int(self.style.get("gravel_runoff_smooth", 6) * PPM); ed_ = ndi.distance_transform_edt
                rb_ = int(self.style.get("gravel_runoff_bridge", 10) * PPM)      # join each area to the track edge (no strip of grass between)
                trk_ = D <= self.half; g_ = np.zeros_like(grav)
                lab_g, n_g = ndi.label(grav)
                for k_, sl_ in enumerate(ndi.find_objects(lab_g), 1):     # per area, so two neighbouring run-offs never merge
                    if sl_ is None: continue
                    m0 = 3 * rb_
                    ys_ = slice(max(0, sl_[0].start - m0), min(grav.shape[0], sl_[0].stop + m0)); xs_ = slice(max(0, sl_[1].start - m0), min(grav.shape[1], sl_[1].stop + m0))
                    cm_ = lab_g[ys_, xs_] == k_; tk_ = trk_[ys_, xs_]
                    gk = (ed_(ed_(~(cm_ | tk_)) <= rb_) > rb_) & ~tk_ & ndi.binary_dilation(cm_, iterations=rb_ + 2)
                    g_[ys_, xs_] |= gk
                g_ = ed_(ed_(~g_) <= r_) > r_; g_ = ed_(~(ed_(g_) > r_)) <= r_
                g_ &= D > self.half
                rc_ = 4 * PPM                                                  # crescent run-off: round edges too (no jagged steps next to the OSM areas)
                ro = ed_(~(ed_(ed_(ed_(~ro) <= rc_) > rc_) > rc_)) <= rc_
                ro &= D > self.half
                osm_ro = osm_ro | g_; ro |= g_; grav = np.zeros_like(grav)
            ro &= ~grav
            # concrete apron between track and gravel where the gap is narrow (as at Silverstone)
            near_g = ndi.binary_dilation(grav, iterations=int(16 * PPM))
            apron = near_g & (D > self.half) & ~grav & ~ro
            apron &= ndi.binary_closing(grav | (D <= self.half), structure=np.ones((int(10 * PPM), int(10 * PPM)), bool))
            apron = ndi.binary_opening(apron, iterations=PPM)
            A[ro | sh_] = np.where((bay[ro | sh_] > 0.25)[:, None], self.style.get("runoff", (72, 72, 80)), self.style.get("runoff2", (78, 78, 86)))
            pb = (ro | osm_ro) & (D <= self.half + self.style.get("runoff_paint_m", 6))
            if not self.style.get("gravel_runoff"): pb &= ndi.binary_dilation(osm_ro, iterations=8 * PPM)   # painted run-off next to the track (teal); Barcelona: all run-off
            pb |= getattr(self, "osm_ro_paint", np.zeros_like(D, bool))
            if self.style.get("runoff_paint") and pb.any():
                A[pb] = np.where((bay[pb] > 0.3)[:, None], self.style["runoff_paint"], tuple(int(v * 0.92) for v in self.style["runoff_paint"]))
            A[apron] = self.style.get("concrete", (188, 184, 176))
            A[apron & (((xx % (4 * PPM)) == 0) | ((yy % (4 * PPM)) == 0))] = self.style.get("concrete_j", (170, 166, 158))
            A[grav] = np.where((bay[grav] > 0.5)[:, None], self.style.get("gravel", (204, 178, 128)), self.style.get("gravel2", (192, 166, 118)))
            A[grav & (((xx * 7 + yy * 13) % 23) == 0)] = self.style.get("gravel_dot", (176, 140, 80))     # pixel pebbles
            zone_extra = apron
            for om in old_ms:
                A[om] = self.style.get("old_track_col", self.style.get("runoff", (72, 72, 80)))
                oe = om & ~ndi.binary_erosion(om, iterations=PPM) & (D > self.half + 2) & ~ndi.binary_dilation(ro, iterations=2)
                A[oe] = self.style.get("old_track_edge", (150, 144, 130))
                self.old_track_mask = om; zone_extra = zone_extra | om
            zone = ndi.binary_closing(ro | grav | sh_ | zone_extra, iterations=2 * PPM)
            dz = ndi.distance_transform_edt(~zone) / PPM
            arm = (dz > 0.8) & (dz <= 1.4) & (D < self.half + 70)
            A[arm] = self.style.get("barrier", (196, 196, 200))
            self.runoff_zone = zone
        elif self.obj is not None:                      # real-object venue: asphalt verge, wall, painted run-off
            verge = (D > self.half) & (D <= self.half + 2.6)
            A[verge] = self.style.get("verge", (176, 176, 172))
            # painted run-off: the real cyan areas from the imagery (now aligned with the track), outside the track only
            ro = np.zeros_like(D, bool)
            for r in self.obj.get("runoff", []): ro |= self.mask_poly(r["poly"])
            if not self.obj.get("runoff"):                                   # rule: run-off on the outside of tight bends
                ro = outer_turn & (curv > 0.02) & (D > self.half) & (D <= self.half + 10)
            ro = ndi.binary_closing(ro, iterations=3) & (D > self.half) & (D <= self.half + 16)
            ro = ndi.binary_opening(ro, iterations=int(1.5 * PPM))            # no slivers
            lab, n = ndi.label(ro)
            if n:
                sz = ndi.sum(ro, lab, range(1, n + 1)) / PPM ** 2
                ro = np.isin(lab, 1 + np.nonzero(sz >= 150)[0])             # only real run-off areas (>= 150 m2)
            A[ro] = np.where((bay[ro] > 0.3)[:, None], (40, 196, 214), (32, 176, 196))
            rb = ro & ~ndi.binary_erosion(ro, iterations=1) & (D > self.half + 0.6)
            A[rb] = (236, 244, 246)                                             # white border line of the painted run-off
            near = ndi.binary_dilation(ro, iterations=int(1 * PPM))
            dro = ndi.distance_transform_edt(~ro) / PPM                         # wall runs along the back of the run-off
            wall_r = near & (dro > 0) & (dro <= 0.9) & (D > self.half + 2)
            wall = ((D > self.half + 2.6) & (D <= self.half + 3.2) & ~near)
            A[wall] = self.style.get("wall", COL["wall"])
            fence = (D > self.half + 3.2) & (D <= self.half + 3.6) & ~near; A[fence] = (58, 58, 64)   # catch fence
            if self.style.get("tecpro"):                                        # red/white TecPro blocks behind the run-off
                blk = ((S // 2) % 2 == 0)
                A[wall_r] = np.where(blk[wall_r][:, None], (214, 50, 44), (236, 236, 232))
            else: A[wall_r] = self.style.get("wall", COL["wall"])
        elif self.lc is not None:                     # own clean corridor: paved run-off, painted run-off outside bends, walls
            CORR = self.half + 11
            cor = D <= CORR
            A[cor] = np.where((bay[cor] > 0.12)[:, None], (88, 88, 96), (82, 82, 90))
            paint = outer_turn & (curv > 0.010) & (D > self.half + 1.5) & (D < self.half + 9)
            paint = ndi.binary_opening(paint, iterations=4)
            A[paint] = np.where((bay[paint] > 0.3)[:, None], (40, 196, 214), (32, 176, 196))
            wall = (D > CORR - 0.9) & (D <= CORR)
            A[wall] = COL["wall"]; A[(D > CORR) & (D <= CORR + 0.5)] = (60, 60, 64)
        kerb = (D > self.half - 0.2) & (D <= self.half + 1.6) & (curv > 0.012) & ~outer_turn     # kerbs on the inside only
        stripe_k = (S // 3) % 2
        A[kerb] = np.where((stripe_k[kerb] == 1)[:, None], self.style.get("kerb_a", COL["kerb_r"]), self.style.get("kerb_b", COL["kerb_w"]))
        self.A, self.D, self.S, self.inside = A, D, S, inside
        self.side_art = side
        if self.obj is not None and "aisles" in self.obj:
            self.osm_after_track()
        elif self.obj is not None:
            self.object_trees()
        elif self.lc is None:
            self.trees(); self.pitlane()
        else:
            self.lc_trees()
        self.startline()

    # --- real surroundings as OBJECTS (track database: tracks/<id>/objects.json)
    def mask_poly(self, poly):
        import cv2
        m = np.zeros((self.h, self.w), np.uint8)
        cv2.fillPoly(m, [np.round(self.to_art(np.array(poly, float))).astype(np.int32)], 1)
        return m.astype(bool)

    def runoff_mask(self, D):
        if not hasattr(self, "_rom"):
            self._rom = np.zeros((self.h, self.w), bool)
            for r in self.obj.get("runoff", []): self._rom |= self.mask_poly(r["poly"])
            self._rom = ndi.binary_dilation(self._rom, iterations=int(2 * PPM))
        return self._rom

    def draw_objects(self, A, xx, yy, bay):
        O = self.obj; rng = np.random.default_rng(5)
        A[:] = np.where((bay > 0.2)[..., None], (112, 164, 84), (100, 150, 76))            # ground: verge grass
        for o in O.get("plazas", []):                                                         # paved plazas / roads
            m = self.mask_poly(o["poly"]); A[m] = (190, 186, 176)
            A[m & ((xx % int(4 * PPM) == 0) | (yy % int(4 * PPM) == 0))] = (176, 172, 162)
        for o in O.get("lawns", []):
            m = self.mask_poly(o["poly"]); st = ((xx + yy) // int(6 * PPM)) % 2 == 0
            A[m] = (84, 160, 70); A[m & st] = (94, 172, 78)
        for o in O.get("lots", []): self.parking_lot(A, o, xx, yy, rng)
        for o in O.get("water", []):
            m = self.mask_poly(o["poly"]); A[m] = COL["water"]
            A[m & (bay > 0.85) & ((yy // 3) % 5 == 0)] = COL["water3"]
            A[m & ~ndi.binary_erosion(m, iterations=2)] = (170, 170, 160)                     # concrete bank
        sm = self.mask_poly(O["stadium"]["outer"]) if O.get("stadium") else np.zeros((self.h, self.w), bool)
        for o in O.get("groves", []):
            m = self.mask_poly(o["poly"]) & ~sm; A[m] = (52, 110, 48)
        for o in O.get("buildings", []): self.building(A, o["poly"], rng)
        if O.get("stadium"): self.stadium(A, O["stadium"], xx, yy, rng)

    # ---------------- OSM world (tracks/<id>/objects_osm.json): every object is drawn as the thing it is
    def mask_line(self, pts, width, closed=False, caps=(True, True)):
        """line mask with round joins; caps=(start, end): round end caps (False = flat end, no half-circles)"""
        import cv2
        m = np.zeros((self.h, self.w), np.uint8)
        Q = self.to_art(np.array(pts, float)); r = max(0.5, width * PPM / 2)
        if closed: Q = np.vstack([Q, Q[:1]])
        for a, b in zip(Q[:-1], Q[1:]):
            d = b - a; L = np.hypot(*d)
            if L < 1e-6: continue
            n = np.array([-d[1], d[0]]) / L * r
            cv2.fillConvexPoly(m, np.round(np.array([a + n, b + n, b - n, a - n])).astype(np.int32), 1)
        rr = int(round(r))
        seg = np.hypot(*np.diff(Q, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); tot = cum[-1]
        for k, q in enumerate(Q):
            end = (k == 0 or k == len(Q) - 1) and not closed
            if end and not caps[0 if k == 0 else 1]: continue
            if not end and not closed:                    # a join near a flat end would round it off: skip it there
                if (not caps[0] and cum[k] < r) or (not caps[1] and tot - cum[k] < r): continue
                d0, d1 = Q[k] - Q[k - 1], Q[k + 1] - Q[k]
                if abs(d0[0] * d1[1] - d0[1] * d1[0]) < 0.03 * (np.hypot(*d0) * np.hypot(*d1) + 1e-9): continue   # straight: no join needed
            cv2.circle(m, (int(round(q[0])), int(round(q[1]))), rr, 1, -1)
        return m.astype(bool)

    def dashes(self, pts, offset, dash=3.0, gap=6.0, col=(236, 236, 230), width=0.35):
        """dashed line parallel to a polyline at a lateral offset (metres)"""
        P = np.array(pts, float); A = self.A
        for a, b in zip(P[:-1], P[1:]):
            d = b - a; L = np.hypot(*d)
            if L < 0.5: continue
            t_ = d / L; n_ = np.array([-t_[1], t_[0]])
            u = 0.0
            while u < L:
                p0 = a + t_ * u + n_ * offset; p1 = a + t_ * min(L, u + dash) + n_ * offset
                q = self.to_art(np.array([p0, p1])).astype(int)
                import cv2; cv2.line(A, tuple(q[0]), tuple(q[1]), col, max(1, int(width * PPM)))
                u += dash + gap

    def draw_osm(self, A, xx, yy, bay):
        import cv2
        O = self.obj; rng = np.random.default_rng(5)
        A[:] = np.where((bay > 0.2)[..., None], (112, 164, 84), (100, 150, 76))                       # Florida verge grass
        for g in O["grass"]:
            m = self.mask_poly(g["poly"])
            if g.get("kind") == "flowerbed":                            # planted beds: dark shrubs
                A[m] = (58, 120, 54); A[m & (bay > 0.7)] = (72, 140, 62); continue
            A[m] = (90, 166, 74); A[m & (((xx + yy) // int(6 * PPM)) % 2 == 0)] = (100, 178, 80)
        for wt in O["water"]:
            m = self.mask_poly(wt["poly"]); A[m] = COL["water"]; A[m & (bay > 0.85) & ((yy // 3) % 5 == 0)] = COL["water3"]
            A[m & ~ndi.binary_erosion(m, iterations=2)] = (176, 172, 160)
        for c in O["canals"]:
            if c["width"] < 5: continue
            m = self.mask_line(c["line"], c["width"]); A[m] = COL["water"]
        # surfaces OSM does not map, measured in NAIP (paved plazas, car parks): real things, drawn underneath the OSM objects
        self.parked, self.palms_at = [], []
        cover = np.zeros((self.h, self.w), bool)                     # everything OSM maps itself wins over NAIP areas
        for key in ("water", "grass", "pitches", "buildings", "bleachers", "parking"):
            for o in O[key]: cover |= self.mask_poly(o["poly"])
        if O.get("stadium"): cover |= self.mask_poly(O["stadium"]["outer"])
        for c in O["canals"]:
            if c["width"] >= 5: cover |= self.mask_line(c["line"], c["width"] + 6)
        self.naip_clip = ~cover & (self.D < 260)
        def crop_of(m):
            sl = ndi.find_objects(m.astype(np.uint8))
            return (sl[0], m[sl[0]].copy()) if sl else None
        lots_m = [crop_of(self.lot_mask(o) & self.naip_clip) for o in O.get("naip_lots", [])]
        paved = np.zeros((self.h, self.w), bool)
        for o in O.get("naip_plazas", []): paved |= self.mask_poly(o["poly"])
        for c_ in lots_m:
            if c_: paved[c_[0]] |= c_[1]
        disk = lambda r: (np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r)
        paved = ndi.binary_closing(paved, structure=disk(int(6 * PPM))) & self.naip_clip      # fill the grass spikes in between
        paved = ndi.binary_opening(paved, structure=disk(int(4 * PPM)))                         # and drop paved spikes
        paved &= self.D > self.half + 3.5
        A[paved] = (190, 186, 176)
        A[paved & ((xx % int(4 * PPM) == 0) | (yy % int(4 * PPM) == 0))] = (176, 172, 162)
        # parking: all lots (OSM + NAIP gap-fill) of one row direction share ONE grid, so rows line up across roads;
        # ground roads and buildings are cut out first, so nothing ever cuts a bay in half
        lots = []
        for o, c_ in zip(O.get("naip_lots", []), lots_m):
            if c_: lots.append(((c_[0], c_[1] & paved[c_[0]]), o.get("row_angle", O.get("row_angle_global", 0.0)), None))
        self.naip_clip = None
        # service roads inside a car park are mostly its driving aisles (OSM often tags them without service=parking_aisle).
        # Per lot: row direction = length-weighted dominant aisle direction; aisles along it set the grid phase and are not
        # drawn as roads; cross aisles stay roads and cut the rows.
        P_all = np.zeros((self.h, self.w), bool)
        for lot in O["parking"]: P_all |= self.mask_poly(lot["poly"])
        cand = []
        for r in O["roads"]:
            r["_in_lot"] = False
            if r["cls"] == "service" and r["layer"] < 1:
                q = np.round(self.to_art(np.array(r["line"], float))).astype(int)
                ok_ = (q[:, 0] >= 0) & (q[:, 0] < self.w) & (q[:, 1] >= 0) & (q[:, 1] < self.h)
                if ok_.sum() and P_all[q[ok_, 1], q[ok_, 0]].mean() > 0.35: cand.append(r); r["_in_lot"] = True   # the grid replaces them
        segs = []                                                   # (mid, angle mod pi, length, road or None)
        for src in [(a, None) for a in O["aisles"]] + [(r, r) for r in cand]:
            L_ = np.array(src[0]["line"], float)
            for i_ in range(len(L_) - 1):
                d = L_[i_ + 1] - L_[i_]; ln = float(np.hypot(*d))
                if ln > 8: segs.append(((L_[i_] + L_[i_ + 1]) / 2, math.atan2(d[1], d[0]) % math.pi, ln, src[1]))
        def adiff(a, b): d = abs(a - b) % math.pi; return min(d, math.pi - d)
        for lot in O["parking"]:
            m = self.lot_mask(lot); inside = []
            for sg_ in segs:
                c_ = self.to_art(sg_[0]).astype(int)
                if 0 <= c_[1] < self.h and 0 <= c_[0] < self.w and m[c_[1], c_[0]]: inside.append(sg_)
            if inside:
                bins = np.zeros(60)
                for _, a_, ln, _ in inside: bins[int(math.degrees(a_) // 3) % 60] += ln
                b_ = np.argmax(np.convolve(np.r_[bins[-1], bins, bins[0]], [1, 1, 1], "valid")); a0 = math.radians(b_ * 3 + 1.5)
                near = [(a_, ln) for _, a_, ln, _ in inside if adiff(a_, a0) < math.radians(8)]
                z = sum(ln * np.exp(2j * a_) for a_, ln in near); ang = (np.angle(z) / 2) % math.pi
                phs = [mid for mid, a_, _, _ in inside if adiff(a_, ang) < math.radians(10)]
                for mid, a_, _, rd in inside:
                    if rd is not None and adiff(a_, ang) < math.radians(20): rd["_in_lot"] = True
            else:
                ang = O.get("row_angle_global", 0.0); phs = []
            c_ = crop_of(m)
            if c_: lots.append((c_, ang, phs))
        roads_m = np.zeros((self.h, self.w), bool)
        for r in O["roads"]:
            if r["layer"] < 1 and not r["_in_lot"]: roads_m |= self.mask_line(r["line"], r["width"] + 1.2)
        for b in O["buildings"]: roads_m |= self.mask_poly(b["poly"])
        def key(a):
            d = math.degrees(a) % 180
            for ax in (0, 90, 180):
                if abs(d - ax) < 8: return ax % 180
            return round(d / 3) * 3 % 180
        groups = {}
        for m, a, phs in lots: groups.setdefault(key(a), []).append((m, a, phs))
        P53 = 53 / PPM
        taken = np.zeros((self.h, self.w), bool)
        for k, items in sorted(groups.items(), key=lambda kv: -sum(c_[1].sum() for c_, _, _ in kv[1])):
            ang = math.radians(k) if k in (0, 90) else float(np.median([a for _, a, _ in items]))
            if getattr(self, "debug_lots", False): print("lot group", k, round(math.degrees(ang), 1), len(items), sum(c_[1].sum() for c_, _, _ in items))
            vals = [(-p[0] * math.sin(ang) + p[1] * math.cos(ang)) for _, _, phs in items if phs for p in phs]
            if vals:                                                # circular mean of the mapped aisle positions -> one phase
                z = np.mean(np.exp(2j * np.pi * np.array(vals) / P53)); ph = (np.angle(z) / (2 * np.pi) * P53) % P53   # aisle centre v
            else: ph = 0.0
            U = np.zeros((self.h, self.w), bool)
            for (sl_, mm_), _, _ in items: U[sl_] |= mm_
            U &= ~roads_m & ~taken; U = ndi.binary_opening(U, structure=np.ones((9, 9), bool)); taken |= U
            lab_, n_ = ndi.label(U)
            for i, sl in enumerate(ndi.find_objects(lab_), 1):
                comp = np.zeros_like(U); comp[sl] = lab_[sl] == i
                if comp.sum() < 1500: continue
                self.parking_lot(A, dict(row_angle=ang, phase=ph), xx, yy, rng, m=comp)
        self.naip_clip = None
        # roads at ground level: one surface, border only where road meets non-road
        self.draw_roads(A, [r for r in O["roads"] if r["layer"] < 1 and not r.get("_in_lot")])
        for f in O["footways"]:
            m = self.mask_line(f["line"], f["width"]); A[m] = (200, 196, 184)
        for hdg in O["hedges"]:
            m = self.mask_line(hdg["line"], 1.6); A[m] = (40, 96, 40)
        for pt in O["pitches"]:
            m = self.mask_poly(pt["poly"]); e = m & ~ndi.binary_erosion(m, iterations=2)
            if "tennis" in pt["sport"]: A[m] = (60, 118, 168); A[e] = (236, 236, 230)
            else:
                A[m] = (70, 160, 66); A[m & (((xx + yy) // int(5 * PPM)) % 2 == 0)] = (82, 174, 74); A[e] = (236, 236, 230)
        self.palm_ok = np.all(A == np.array((98, 160, 76), np.uint8), axis=-1)            # palms only on lot medians
        self.bld_mask = np.zeros((self.h, self.w), bool)
        for b in O["buildings"]: self.osm_building(A, b, rng); self.bld_mask |= self.mask_poly(b["poly"])
        for b in O["bleachers"]: self.bleacher(A, b)
        if O.get("stadium"): self.stadium(A, O["stadium"], xx, yy, rng)

    def pit_lane_top(self, A):
        """pit lane from the OSM 'Pit Lane' way (track to track), drawn after the track so entry and exit open the wall.
        Main part: 12 m (fast lane + working lane with boxes) right behind the track wall, which is the pit wall.
        Entry/exit: one 7 m lane from the track edge, white line on the track side, a wall nose where it leaves the track."""
        self.pit_mask = np.zeros((self.h, self.w), bool)
        want = self.style.get("pitlane")
        lines = [np.array(pl["line"], float) for pl in self.obj.get("pitlane", []) if not want or pl.get("name") in (list(want) if isinstance(want, (list, tuple)) else [want])]
        merged = True                                                       # OSM may split the pit lane into several ways: chain them end to end
        while merged and len(lines) > 1:
            merged = False
            for i in range(len(lines)):
                for k in range(len(lines)):
                    if i == k: continue
                    a_, b_ = lines[i], lines[k]
                    for A_, B_ in ((a_, b_), (a_, b_[::-1]), (a_[::-1], b_), (a_[::-1], b_[::-1])):
                        if np.hypot(*(A_[-1] - B_[0])) < 2.0:
                            lines = [l for m_, l in enumerate(lines) if m_ not in (i, k)] + [np.vstack([A_, B_[1:]])]; merged = True; break
                    if merged: break
                if merged: break
        for line in lines:
            pl = dict(line=line)
            from scipy.spatial import cKDTree
            P = np.array(pl["line"], float); seg = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
            s_ = np.arange(0, cum[-1], 1.0); P = np.stack([np.interp(s_, cum, P[:, k]) for k in (0, 1)], 1)
            d, j = cKDTree(self.C).query(P); u = (P - self.C[j]) / np.maximum(d, 1e-6)[:, None]
            Wd = 12.0; inner = self.half + 3.2; full = inner + Wd / 2            # lane centre offset of the full-width part
            if d.min() > 30: continue                                         # a pit lane of another circuit on site (Interlagos karting)
            n = len(P); ins = np.nonzero(d >= min(full, d.max() - 1.0, 0.85 * np.percentile(d, 70)))[0]          # pit lanes close to the track (Mexico ~15 m) still count
            if len(ins) < 2: continue
            a, b = int(ins[0]), int(ins[-1])
            co = d.copy(); co[a:b + 1] = np.maximum(d[a:b + 1], full)
            Q = self.C[j] + u * co[:, None]
            co = ndi.gaussian_filter1d(co, 10, mode="nearest")                    # offset changes gently: smooth entry / exit, no kinks
            Q = self.C[j] + u * co[:, None]
            Q = np.stack([ndi.gaussian_filter1d(Q[:, k], 8, mode="nearest") for k in (0, 1)], 1)
            T_ = np.gradient(Q, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; N_ = np.stack([-T_[:, 1], T_[:, 0]], 1)
            side = np.sign((N_ * u).sum(1)); side = 1.0 if np.median(side[a:b]) > 0 else -1.0     # +side = away from the track
            def band(o0, o1, i0, i1):
                Q_ = Q[i0:i1]; NN = N_[i0:i1]
                pts = np.vstack([Q_ + NN * o0 * side, (Q_ + NN * o1 * side)[::-1]])
                mm = np.zeros((self.h, self.w), np.uint8)
                import cv2; cv2.fillPoly(mm, [np.round(self.to_art(pts)).astype(np.int32)], 1); return mm.astype(bool)
            out = self.D > self.half + 0.3                                       # never paint over the track or its white line
            q0 = np.round(self.to_art(self.C[len(self.C) // 3])).astype(int); asph = tuple(int(v) for v in A[q0[1], q0[0]])   # same asphalt as the track
            white = (236, 236, 230)
            lane_e = band(-Wd / 2, Wd / 2, 0, a + 1) | band(-Wd / 2, Wd / 2, b, n)   # entry / exit: same width as the pit lane
            main = band(-Wd / 2, Wd / 2, a, b + 1)
            lane = (lane_e | main) & out
            # verge between track and lane where they run apart: keep the track's verge colour, cut wall where the lane is
            A[lane] = asph
            mouth = (lane_e | main) & (self.D > self.half - 0.8) & ~out          # entry/exit open into the track: no white line in between
            A[mouth] = asph
            self.pit_mask |= ndi.binary_dilation(lane, iterations=int(2 * PPM))
            away = self.D > self.half + 3.0                                      # lane lines stop before the track: no stray ticks at the mouth
            for i0, i1 in ((0, a + 1), (b, n)):
                ln2 = band(Wd / 2 - 0.3, Wd / 2, i0, i1) & away; A[ln2] = white
            A[band(-Wd / 2, -Wd / 2 + 0.3, a, b + 1) & out] = white
            A[band(Wd / 2 - 0.3, Wd / 2, a, b + 1) & out] = white
            # wall nose: between lane and track, from where they split until the main part (track wall continues as pit wall)
            gap = np.zeros_like(lane)
            for i0, i1 in ((0, a + 1), (b, n)):
                g_ = band(-Wd / 2 - 1.1, -Wd / 2, i0, i1) & (self.D > self.half + 2.6); gap |= g_
            gap = ndi.binary_opening(gap, iterations=PPM)                        # no slivers / specks of wall
            lg_, ng_ = ndi.label(gap)
            if ng_:
                sz_ = ndi.sum(gap, lg_, range(1, ng_ + 1)); gap = np.isin(lg_, 1 + np.nonzero(sz_ >= 60 * PPM * PPM)[0])
            A[gap] = self.style.get("wall", COL["wall"])
            hd = np.degrees(np.arctan2(*np.diff(P, axis=0)[:, ::-1].T)); ra, rb, i0_ = a, a, a      # garages / boxes only on the longest straight stretch
            for i_ in range(a, b):                                                    # (Interlagos: the long curved pit exit is just a lane)
                if abs((hd[min(i_, len(hd) - 1)] - hd[min(i0_, len(hd) - 1)] + 180) % 360 - 180) > 8: i0_ = i_
                if i_ - i0_ > rb - ra: ra, rb = i0_, i_
            L = rb - ra; ia, ib = ra + int(L * 0.06), rb - int(L * 0.06)
            nb = self.style.get("pit_boxes", 11); Lb = (ib - ia) / nb               # one box per team (11 in 2026), clearly separated
            boxes = [(int(ia + k * Lb + 0.14 * Lb), int(ia + (k + 1) * Lb - 0.14 * Lb)) for k in range(nb)]
            for b0, b1 in boxes:
                A[band(Wd / 2 - 5.2, Wd / 2 - 4.9, b0, b1 + 1) & out] = white          # front line of the box
                for e_ in (b0, b1): A[band(Wd / 2 - 5.2, Wd / 2, e_, e_ + 1) & out] = white   # side lines
            # garages behind the working lane, only where no OSM building is (that building is the pit building)
            gar = band(Wd / 2, Wd / 2 + 14, ia, ib) & out & ~getattr(self, "bld_mask", np.zeros_like(lane))
            o = int(3 * PPM); sh = np.zeros_like(gar); sh[o:, o:] = gar[:-o, :-o]; sel = sh & ~gar & ~lane
            A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)
            A[gar] = (196, 198, 208); self.pit_mask |= ndi.binary_dilation(gar, iterations=int(3 * PPM))
            for k in range(nb + 1):                                                   # garage dividers between the 11 team garages
                e_ = int(ia + k * Lb); A[band(Wd / 2, Wd / 2 + 14, max(e_ - 1, 0), e_ + 1) & gar] = (150, 152, 164)

    def mask_any_lines(self, items, width):
        m = np.zeros((self.h, self.w), bool)
        for it in items: m |= self.mask_line(it["line"], width)
        return m

    def road_ends(self, roads):
        """which way ends join another way (round join) and which are dead ends / map edges (flat)"""
        from collections import Counter
        key = lambda p: (round(p[0] * 2), round(p[1] * 2))
        cnt = Counter(key(p) for r in roads for p in r["line"])
        return [(cnt[key(r["line"][0])] > 1, cnt[key(r["line"][-1])] > 1) for r in roads]

    def draw_roads(self, A, roads, bridge=False):
        roads = sorted(roads, key=lambda r: r["width"])
        ends = self.road_ends(self.obj["roads"] if not bridge else roads)
        if not bridge: ends = self.road_ends(roads)
        major = ("motorway", "motorway_link", "primary", "primary_link", "tertiary", "trunk", "trunk_link", "secondary")
        allm = np.zeros((self.h, self.w), bool); maj = np.zeros_like(allm); masks = []
        for rd, (c0, c1) in zip(roads, ends):
            m = self.mask_line(rd["line"], rd["width"], caps=(c0, c1)); masks.append(m)
            allm |= m
            if rd["cls"] in major: maj |= m
        if bridge:                                   # shadow on the ground, not under the ramp ends (where it meets a ground road)
            self._ground_keys = {(round(p[0] * 2), round(p[1] * 2)) for r in self.obj["roads"] if r["layer"] < 1 for p in (r["line"][0], r["line"][-1])}
            o = int(5 * PPM); body = np.zeros_like(allm)
            for rd, m in zip(roads, masks):
                P = np.array(rd["line"], float); seg = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
                ss = np.arange(0, cum[-1], 1.0)
                Q = np.stack([np.interp(ss, cum, P[:, k]) for k in (0, 1)], 1)
                gk = self._ground_keys
                k0 = (round(P[0][0] * 2), round(P[0][1] * 2)) in gk; k1 = (round(P[-1][0] * 2), round(P[-1][1] * 2)) in gk
                mg = min(12.0, 0.2 * cum[-1]); keep = (ss >= (mg if k0 else 0)) & (ss <= cum[-1] - (mg if k1 else 0))
                if keep.sum() > 2: body |= self.mask_line(Q[keep], rd["width"], caps=(False, False))
            sh = np.zeros_like(body); sh[o:, o:] = body[:-o, :-o]
            sel = sh & ~allm; A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)
        for rd, m in zip(roads, masks):
            A[m] = (78, 78, 86) if rd["cls"] not in ("service",) else (92, 92, 100)
        er = ndi.binary_erosion(allm, iterations=1)
        e = maj & ~er
        if bridge:                                   # no outline across the ramp ends (the road just continues)
            for rd, (c0, c1) in zip(roads, ends):
                for p in (rd["line"][0], rd["line"][-1]):
                    q = self.to_art(np.array(p)); r = int(rd["width"] * PPM * 0.75)
                    y0, x0 = int(q[1]), int(q[0])
                    e[max(0, y0 - r):y0 + r, max(0, x0 - r):x0 + r] = False
        A[e] = (210, 210, 204)
        for rd in roads:
            if rd["cls"] in major:
                if rd["oneway"]:
                    for k in range(1, rd["lanes"]): self.dashes(rd["line"], -rd["width"] / 2 + 0.5 + k * (rd["width"] - 1) / rd["lanes"])
                else:
                    self.dashes(rd["line"], 0.25, dash=1000, gap=0, col=(230, 190, 50)); self.dashes(rd["line"], -0.25, dash=1000, gap=0, col=(230, 190, 50))
            elif rd["cls"] in ("residential", "unclassified") and not rd["oneway"]:
                self.dashes(rd["line"], 0.0, col=(220, 220, 212))
        return allm

    def osm_building(self, A, b, rng):
        m = self.mask_poly(b["poly"])
        if not m.any(): return
        house = b.get("kind") in ("house", "detached", "apartments", "shed", "residential")
        o = int((2 if house else 3) * PPM); sh = np.zeros_like(m); sh[o:, o:] = m[:-o, :-o]
        sel = sh & ~m; A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)
        if house:
            col = [(176, 98, 72), (150, 150, 160), (204, 186, 150), (120, 120, 132)][int(abs(hash(str(b["poly"][0]))) % 4)]
            A[m] = col; ys, xs = np.nonzero(m)
            P = np.array(b["poly"], float); e = np.diff(P, axis=0); k = np.argmax(np.hypot(*e.T)); ang = math.atan2(e[k, 1], e[k, 0])
            c = P.mean(0); ridge = [c - np.array([math.cos(ang), math.sin(ang)]) * 20, c + np.array([math.cos(ang), math.sin(ang)]) * 20]
            r_ = self.mask_line(ridge, 0.5) & m; A[r_] = tuple(max(0, v - 40) for v in col)                     # roof ridge
        else:
            A[m] = (214, 216, 224); A[m & ~ndi.binary_erosion(m, iterations=2)] = (160, 162, 174)
            ys, xs = np.nonzero(ndi.binary_erosion(m, iterations=int(3 * PPM)))
            if len(ys):
                for k in rng.choice(len(ys), size=min(len(ys), max(1, len(ys) // 3000)), replace=False):
                    y, x = ys[k], xs[k]; A[y:y + 6, x:x + 9] = (150, 152, 164); A[y, x:x + 9] = (190, 192, 202)

    def bleacher(self, A, b):
        m = self.mask_poly(b["poly"])
        if not m.any(): return
        o = int(2 * PPM); sh = np.zeros_like(m); sh[o:, o:] = m[:-o, :-o]; sel = sh & ~m
        A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)
        P = np.array(b["poly"], float); e = np.diff(P, axis=0); k = np.argmax(np.hypot(*e.T)); ang = math.atan2(e[k, 1], e[k, 0])
        ys, xs = np.nonzero(m); wx = self.x0 + xs / PPM; wy = self.y1 - ys / PPM
        v = -wx * math.sin(ang) + wy * math.cos(ang)
        A[ys, xs] = np.where(((np.floor(v / 0.9) % 2) == 0)[:, None], (60, 140, 160), (44, 112, 130))       # seat rows
        A[m & ~ndi.binary_erosion(m, iterations=1)] = (150, 152, 160)

    def osm_after_track(self):
        """things above the track level: bridges (layer >= 1) with shadows, then trees, palms, parked cars"""
        A = self.A; O = self.obj
        self.pit_lane_top(A)
        if self.style.get("tiles"):
            import tileworld; tileworld.draw_bridges(self, A)
        else:
            br = [r for r in O["roads"] if r["layer"] >= 1]
            if br: self.draw_roads(A, br, bridge=True)
        rng = np.random.default_rng(9); pts = []
        for t in O["trees"]:
            a = self.to_art(np.array(t["p"])); pts.append((a[0], a[1], rng.uniform(2.6, 3.6) * PPM))
        for tr in O["tree_rows"]:
            P = np.array(tr["line"], float)
            for p0, p1 in zip(P[:-1], P[1:]):
                L = np.hypot(*(p1 - p0))
                for u in np.arange(0, L, 7.0):
                    a = self.to_art(p0 + (p1 - p0) * u / max(L, 1e-6)); pts.append((a[0], a[1], rng.uniform(2.4, 3.2) * PPM))
        block = (self.D < self.half + 4) | self.pit_mask
        if getattr(self, "tree_block", None) is not None: block = block | self.tree_block
        if getattr(self, "old_track_mask", None) is not None: block = block | ndi.binary_dilation(self.old_track_mask, iterations=4 * PPM)
        if getattr(self, "runoff_zone", None) is not None: block = block | self.runoff_zone
        ok = lambda x, y: 0 <= int(y) < self.h and 0 <= int(x) < self.w and not block[int(y), int(x)]
        pts = [p for p in pts if ok(p[0], p[1])]
        if self.style.get("tiles"):                                   # brand kit sprites (tree crown / palm, per venue)
            import tileworld
            spr = self.style.get("tree_sprite", "tree-crown")
            items = [(x, y, spr) for x, y, r in pts]
            items += [(x, y, "tree-crown") for x, y in getattr(self, "forest_trees", []) if ok(x, y)]   # woods = many single crowns
            for x, y, sp in sorted(items, key=lambda p: p[1]): tileworld.stamp(A, sp, x, y)
        else:
            for x, y, r in pts: self.blob(x + r * .5, y + r * .5, r, COL["shadow"])
            for x, y, r in pts: self.blob(x, y, r, COL["tree"], COL["tree2"], COL["tree3"])
        block = (self.D < self.half + 10) | ~getattr(self, "palm_ok", np.ones_like(block))
        self.palms_at = [(x, y) for x, y in self.palms_at if ok(x, y)]
        for x, y in self.palms_at: self.palm(x, y)
        for car in self.parked:                                      # parked cars, nose into the bay
            x_, y_ = int(car[0]), int(car[1])
            if 8 <= y_ < self.h - 8 and 8 <= x_ < self.w - 8 and self.D[y_, x_] > self.half + 8 and not self.pit_mask[y_, x_] \
                    and tuple(self.A[y_, x_]) in ((100, 100, 108), (214, 214, 206), (64, 64, 78), (236, 227, 207), (52, 48, 42)): self.parked_car(*car)
        if self.style.get("brake_boards"):
            import tileworld; tileworld.brake_boards(self, A, self.style["brake_boards"])
        if self.style.get("corner_tags") and self.style.get("corners"):
            import tileworld; tileworld.corner_tags(self, A, self.style["corners"])

    def parked_car(self, x, y, vert, col, flip):
        """2 x 4.7 m car from above, axis-aligned pixel sprite: body, windscreen, roof, rear window, shadow"""
        A = self.A; L = [0] * 2 + [1] * 2 + [2] * 3 + [3] * 3 + [4] * 2 + [0] * 2          # rows along the car (14 px)
        if flip: L = L[::-1]
        dark = tuple(int(v * 0.7) for v in col); roof = tuple(min(255, int(v * 1.12) + 8) for v in col)
        pal = {0: col, 1: (44, 54, 74), 2: roof, 3: roof, 4: (60, 70, 92)}
        for i, k in enumerate(L):
            for j in range(-3, 3):
                c = pal[k] if -2 <= j <= 1 or k == 0 else col
                if j in (-3, 2) and k == 0: c = dark
                px, py = (x + j, y - 7 + i) if vert else (x - 7 + i, y + j)
                px, py = int(px), int(py)
                if 0 <= px < self.w - 1 and 0 <= py < self.h - 1:
                    A[py, px] = c

    def lot_mask(self, o):
        """tidy lot outline: rectangle when the lot is close to one, otherwise a simplified polygon"""
        import cv2
        P = np.array(o["poly"], float); art = np.round(self.to_art(P)).astype(np.float32)
        if len(art) >= 4:
            r = cv2.minAreaRect(art); ra = r[1][0] * r[1][1]; pa = cv2.contourArea(art)
            poly = cv2.boxPoints(r) if ra > 0 and pa / ra > 0.78 else cv2.approxPolyDP(art, 4 * PPM, True)[:, 0, :]
        else: poly = art
        mm = np.zeros((self.h, self.w), np.uint8); cv2.fillPoly(mm, [np.round(poly).astype(np.int32)], 1)
        m = mm.astype(bool) & (self.D > self.half + 3.5)
        return ndi.binary_opening(m, structure=np.ones((7, 7), bool))         # no slivers

    @staticmethod
    def lot_layout(L, vv, cu):
        """layout of one lot in its row frame (rows of L = across the rows, cols = along the rows).
        Grid per 53 px: median 0-5 | bays 5-21 | aisle 21-37 | bays 37-53; bay lines every 8 px.
        Only whole bays, rows of >= 3 bays, a 4 m drive at every row end, medians only between real bay rows.
        Returns label (0 out, 1 asphalt, 2 median, 3 bay line), bay cells [(row, col, side)], palm spots."""
        lab = np.where(L, 1, 0).astype(np.uint8)
        cls = np.select([vv < 5, vv < 21, vv < 37], [0, 1, 2], 3)             # 0 median, 1 bays A, 2 aisle, 3 bays B
        inner = ndi.binary_erosion(L, structure=np.ones((1, 25), bool)) & ndi.binary_erosion(L, structure=np.ones((3, 1), bool))
        runs = []; r = 0
        while r < len(cls):
            e = r
            while e + 1 < len(cls) and cls[e + 1] == cls[r]: e += 1
            runs.append((cls[r], r, e + 1)); r = e + 1
        cover = {}; cells = []; W = L.shape[1]
        lines = np.nonzero(np.mod(np.arange(W) + cu, 8) == 0)[0]
        for k, (c, r0, r1) in enumerate(runs):
            if c not in (1, 3) or r1 - r0 != 16: continue
            ok = inner[r0:r1].all(0); cov = np.zeros(W, bool)
            good = [(a, a + 8) for a in lines if a + 8 < W and ok[a:a + 9].all()]
            run = []
            for g in good + [None]:
                if g is not None and run and g[0] == run[-1][1]: run.append(g); continue
                if len(run) >= 3:
                    for a, b in run:
                        cov[a:b + 1] = True; cells.append(((r0 + r1) / 2, a + 4, c == 3)); lab[r0:r1, a:b + 1] = 4
                    for a, b in run: lab[r0:r1, a] = 3; lab[r0:r1, b] = 3
                run = [g] if g is not None else []
            cover[k] = cov
        palms = []
        for k, (c, r0, r1) in enumerate(runs):
            if c != 0: continue
            cov = cover.get(k - 1, np.zeros(W, bool)) | cover.get(k + 1, np.zeros(W, bool))
            if not cov.any(): continue
            idx = np.nonzero(cov)[0]
            for seg in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
                a, b = seg[0], seg[-1]
                lab[r0:r1, a:b + 1][L[r0:r1, a:b + 1]] = 2
                for cc in range(a + 6, b - 5):
                    if (cc + cu) % 45 == 0: palms.append(((r0 + r1) / 2, cc))
        return lab, cells, palms

    def parking_lot(self, A, o, xx, yy, rng, m=None):
        """a clean parking lot in the lot's row frame (pixel-exact when the rows are within 4 deg of the pixel axes)"""
        import cv2
        if m is None: m = self.lot_mask(o)
        if getattr(self, "naip_clip", None) is not None: m &= self.naip_clip
        if m.sum() < 400: return
        ang = float(o.get("row_angle", 0.0)); deg = math.degrees(ang) % 90; ph = o.get("phase", 0.0)
        snap = min(deg, 90 - deg) < 8                                # near-axis lots are laid on the pixel grid (clean, crisp)
        ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = m[y0:y1, x0:x1]
        COLS = {1: (100, 100, 108), 2: (98, 160, 76), 3: (214, 214, 206), 4: (100, 100, 108)}
        carcols = [(196, 40, 40), (232, 232, 228), (232, 232, 228), (40, 44, 52), (40, 44, 52), (150, 154, 162), (150, 154, 162), (52, 96, 170), (120, 124, 132), (226, 170, 40)]
        if snap:
            vert = round(math.degrees(ang) / 90) % 2 == 1                       # ph = v of an aisle centre (vv 29)
            if vert:
                L = crop.T; vv = np.mod(int(round((-self.x0 - ph) * PPM)) + 29 - np.arange(x0, x1), 53); cu = y0
            else:
                L = crop; vv = np.mod(int(round((self.y1 - ph) * PPM)) + 29 - np.arange(y0, y1), 53); cu = x0
            lab, cells, palms = self.lot_layout(L, vv, cu)
            if vert: lab = lab.T
            toart = (lambda r, c: (x0 + r, y0 + c)) if vert else (lambda r, c: (x0 + c, y0 + r))
            for r, c, side in cells:
                if rng.random() < 0.22:
                    x_, y_ = toart(r, c); self.parked.append((float(x_), float(y_), not vert, carcols[rng.integers(len(carcols))], bool(side)))
        else:                                                      # rotate into the row frame, lay out, rotate back
            th = -ang                                              # image-space angle of the row direction (y down)
            cx, cy = (x1 - x0) / 2, (y1 - y0) / 2; D_ = int(np.hypot(x1 - x0, y1 - y0)) + 4
            M = cv2.getRotationMatrix2D((cx, cy), math.degrees(ang), 1.0)
            M[:, 2] += (D_ / 2 - cx, D_ / 2 - cy)
            dv = M[:, :2] @ np.array([math.cos(ang), -math.sin(ang)])
            if abs(dv[0]) < 0.99:                                   # wrong sense: rotate the other way
                M = cv2.getRotationMatrix2D((cx, cy), -math.degrees(ang), 1.0); M[:, 2] += (D_ / 2 - cx, D_ / 2 - cy)
            L = cv2.warpAffine(crop.astype(np.uint8), M, (D_, D_), flags=cv2.INTER_NEAREST).astype(bool)
            Mi = cv2.invertAffineTransform(M)
            def world_v(r, c):
                X, Y = Mi[:, :2] @ np.array([c, r]) + Mi[:, 2]; wx = self.x0 + (x0 + X) / PPM; wy = self.y1 - (y0 + Y) / PPM
                return -wx * math.sin(ang) + wy * math.cos(ang)
            sg = 1 if world_v(1, 0) > world_v(0, 0) else -1
            vv = np.mod(np.round((world_v(0, 0) - ph) * PPM) + 29 + sg * np.arange(D_), 53).astype(int)
            lab, cells, palms = self.lot_layout(L, vv, 0)
            lab = cv2.warpAffine(lab, Mi, (x1 - x0, y1 - y0), flags=cv2.INTER_NEAREST)
            lab[~crop & (lab > 0)] = 0; lab[crop & (lab == 0)] = 1
            toart = lambda r, c: tuple(Mi[:, :2] @ np.array([c, r]) + Mi[:, 2] + (x0, y0))
        # the lot is only the asphalt around real bay rows: a 4 m drive around them, nothing left over as a ragged patch
        used = (lab >= 2) & crop
        if not used.any(): return
        keep = ndi.binary_dilation(used, structure=np.ones((25, 25), bool)) & crop
        keep = ndi.binary_closing(keep, structure=np.ones((15, 15), bool)) & crop
        keep = ndi.binary_opening(keep, structure=np.ones((9, 9), bool))
        sub = A[y0:y1, x0:x1]
        sub[keep] = COLS[1]
        for k, c_ in COLS.items():
            if k > 1: sub[(lab == k) & keep] = c_
        sub[(lab == 4) & keep] = COLS[1]
        mk = np.zeros_like(m); mk[y0:y1, x0:x1] = keep
        edge = mk & ~ndi.binary_erosion(mk, iterations=1); A[edge] = (176, 172, 162)          # kerb around the lot
        for r, c in palms: self.palms_at.append(tuple(float(v) for v in toart(r, c)))

    def building(self, A, poly, rng):
        m = self.mask_poly(poly); o = int(3 * PPM)
        sh = np.zeros_like(m); sh[o:, o:] = m[:-o, :-o]
        sel = sh & ~m; A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)          # drop shadow (sun from NW)
        A[m] = (214, 216, 224)
        A[m & ~ndi.binary_erosion(m, iterations=2)] = (160, 162, 174)                         # parapet
        ys, xs = np.nonzero(ndi.binary_erosion(m, iterations=int(3 * PPM)))
        for k in rng.choice(len(ys), size=min(len(ys), max(1, len(ys) // 4000)), replace=False) if len(ys) else []:
            y, x = ys[k], xs[k]; A[y:y + 6, x:x + 9] = (150, 152, 164); A[y, x:x + 9] = (190, 192, 202)   # AC units

    def stadium(self, A, st, xx, yy, rng):
        outer = self.mask_poly(st["outer"]) & (self.D > self.half + 6); bowl = self.mask_poly(st["bowl"])
        o = int(5 * PPM); sh = np.zeros_like(outer); sh[o:, o:] = outer[:-o, :-o]
        sel = sh & ~outer; A[sel] = (np.asarray(A[sel], float) * 0.5).astype(np.uint8)
        d_out = ndi.distance_transform_edt(outer) / PPM
        roof = outer & ~bowl
        A[roof] = (234, 234, 240)
        A[roof & ((d_out // 6) % 2 == 1)] = (222, 224, 232)                                    # roof panels
        A[outer & ~ndi.binary_erosion(outer, iterations=2)] = (150, 152, 164)
        d_in = ndi.distance_transform_edt(bowl) / PPM
        seats = bowl & (d_in < 16)
        A[seats] = np.where((((d_in[seats] // 1.5) % 2) == 0)[:, None], (40, 150, 160), (30, 122, 134))
        ys, xs = np.nonzero(seats); pick = rng.random(len(ys)) < 0.10; A[ys[pick], xs[pick]] = (232, 120, 40)
        pitch = bowl & (d_in >= 16)
        A[pitch] = (60, 150, 60); A[pitch & (((xx + yy) // int(5 * PPM)) % 2 == 0)] = (72, 168, 70)
        ring = ndi.binary_erosion(pitch, iterations=int(3 * PPM)) & ~ndi.binary_erosion(pitch, iterations=int(3 * PPM) + 2)
        A[ring] = (236, 236, 230)
        A[(d_in >= 15) & (d_in < 16) & bowl] = (24, 40, 44)
        # four masts carrying the canopy: on the roof, midway along each bowl side
        B4 = np.array(st["bowl"], float); O4 = np.array(st["outer"], float)
        for k in range(4):
            mid = (B4[k] + B4[(k + 1) % 4]) / 2; c = O4.mean(0); p = mid + (mid - c) / np.linalg.norm(mid - c) * 14
            a = self.to_art(p).astype(int)
            for r, col in ((7, (120, 124, 136)), (4, (90, 94, 106))):
                yy0, xx0 = np.ogrid[-r:r + 1, -r:r + 1]; disk = xx0 ** 2 + yy0 ** 2 <= r * r
                y0, x0 = a[1] - r, a[0] - r
                if 0 <= y0 and y0 + 2 * r + 1 < self.h and 0 <= x0 and x0 + 2 * r + 1 < self.w:
                    sub = A[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1]; sub[disk] = col

    def palm(self, x, y, r=9):
        """small palm from above: shadow, star crown, trunk dot"""
        for k in range(6):
            a = k / 6 * 2 * math.pi + 0.3
            for j in range(1, r):
                for dx, dy, col in ((5, 5, (60, 70, 56)), (0, 0, (52, 150, 64) if j < r * .7 else (96, 186, 80))):
                    px, py = int(x + dx + math.cos(a) * j), int(y + dy + math.sin(a) * j)
                    if 0 <= px < self.w and 0 <= py < self.h: self.A[py, px] = col
        if 1 <= int(y) < self.h - 1 and 1 <= int(x) < self.w - 1: self.A[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = (110, 84, 48)

    def object_trees(self):
        rng = np.random.default_rng(9); O = self.obj
        pts = []
        for g in O.get("groves", []):                                         # groves: trees on a jittered grid
            m = self.mask_poly(g["poly"]) & (self.D > self.half + 6)
            ys, xs = np.nonzero(m[::int(4.5 * PPM), ::int(4.5 * PPM)])
            for y, x in zip(ys * int(4.5 * PPM), xs * int(4.5 * PPM)):
                pts.append((x + rng.integers(-3, 4), y + rng.integers(-3, 4), rng.uniform(2.6, 3.4) * PPM))
        for t in O.get("trees", []):
            a = self.to_art(np.array(t["p"]))
            if self.D[int(min(max(a[1], 0), self.h - 1)), int(min(max(a[0], 0), self.w - 1))] > self.half + 6:
                pts.append((a[0], a[1], t["r"] * PPM * 0.9))
        if O.get("stadium"):
            sm = self.mask_poly(O["stadium"]["outer"]); pts = [p for p in pts if not sm[int(min(max(p[1], 0), self.h - 1)), int(min(max(p[0], 0), self.w - 1))]]
        if self.style.get("tiles"):                                   # brand kit sprites (tree crown / palm, per venue)
            import tileworld
            spr = self.style.get("tree_sprite", "tree-crown")
            for x, y, r in sorted(pts, key=lambda p: p[1]): tileworld.stamp(A, spr, x, y)
        else:
            for x, y, r in pts: self.blob(x + r * .5, y + r * .5, r, COL["shadow"])
            for x, y, r in pts: self.blob(x, y, r, COL["tree"], COL["tree2"], COL["tree3"])
        block = (self.D < self.half + 12)
        if O.get("stadium"): block = block | self.mask_poly(O["stadium"]["outer"])
        for b in O.get("buildings", []): block = block | self.mask_poly(b["poly"])
        ok = lambda x, y: 0 <= int(y) < self.h and 0 <= int(x) < self.w and not block[int(y), int(x)]
        self.palms_at = [(x, y) for x, y in self.palms_at if ok(x, y)]
        self.parked = [p for p in self.parked if ok(p[0], p[1])]
        for x, y in self.palms_at: self.palm(x, y)
        for x, y, ang, col in self.parked:                                    # parked cars (2 x 4.6 m), nose into the bay
            c, s_ = math.cos(ang + math.pi / 2), -math.sin(ang + math.pi / 2)
            for i in np.arange(-2.3, 2.3, 1 / PPM):
                for j in np.arange(-0.95, 0.95, 1 / PPM):
                    px = int(x + (c * i - s_ * j) * PPM); py = int(y + (s_ * i + c * j) * PPM)
                    if 0 <= px < self.w and 0 <= py < self.h:
                        self.A[py, px] = (60, 70, 90) if -0.9 < i < 0.3 else col

    # --- real surroundings from a landcover map (track database: tracks/<id>/landcover.npz)
    def paint_landcover(self, A, D, xx, yy, bay):
        lc = self.lc; cls = lc["cls"]; res = float(lc["res"])
        wx = self.x0 + xx / PPM; wy = self.y1 - yy / PPM
        ci = ((float(lc["y1"]) - wy) / res).astype(int); cj = ((wx - float(lc["x0"])) / res).astype(int)
        ok = (ci >= 0) & (ci < cls.shape[0]) & (cj >= 0) & (cj < cls.shape[1])
        K = np.full(xx.shape, 255, np.uint8); K[ok] = cls[ci[ok], cj[ok]]
        # smooth class borders at art resolution (majority over ~3 m) so areas read as clean pixel-art shapes
        best, cnt = K.copy(), np.zeros(K.shape, np.float32)
        for v in range(8):
            m = ndi.uniform_filter((K == v).astype(np.float32), int(3 * PPM))
            sel = m > cnt; best[sel] = v; cnt[sel] = m[sel]
        K = np.where(K == 255, 255, best).astype(np.uint8)
        self.K = K
        asph = K == 0
        A[asph] = np.where((bay[asph] > 0.22)[:, None], (100, 100, 108), (92, 92, 100))
        A[asph & (xx % int(2.7 * PPM) == 0) & ((yy // int(5.4 * PPM)) % 3 != 2)] = (122, 122, 130)   # faint bay lines
        con = K == 1
        A[con] = (184, 180, 170); A[con & ((xx % 12 == 0) | (yy % 12 == 0))] = (166, 162, 152)
        soil = K == 7
        A[soil] = np.where((bay[soil] > 0.5)[:, None], (170, 152, 96), (154, 136, 84))
        wat = K == 4
        A[wat] = np.where((bay[wat] > 0.8)[:, None], COL["water2"], COL["water"])
        run = K == 6
        run = ndi.binary_closing(run, iterations=2) & (D > self.half - 0.1)
        A[run] = np.where((bay[run] > 0.3)[:, None], (40, 196, 214), (32, 176, 196))
        self.lc_runoff = ndi.binary_dilation(run, iterations=int(3 * PPM))
        import cv2
        rm = ndi.binary_opening(K == 5, iterations=3).astype(np.uint8)
        rm = ndi.binary_closing(rm, iterations=4).astype(np.uint8)
        cnts, hier = cv2.findContours(rm, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        roof = np.zeros(rm.shape, np.uint8); holes = []
        for k, c in enumerate(cnts):
            if hier[0][k][3] != -1: continue                          # outer contours only here
            if cv2.contourArea(c) < (6 * PPM) ** 2: continue
            tol = 5 if cv2.contourArea(c) > (120 * PPM) ** 2 else 2.5            # big stadium shells: calmer outline
            cv2.fillPoly(roof, [cv2.approxPolyDP(c, tol * PPM, True)], 1)     # straight walls, crisp corners
        for k, c in enumerate(cnts):                                    # big openings in a roof = stadium bowl
            if hier[0][k][3] != -1 and cv2.contourArea(c) > (55 * PPM) ** 2:
                holes.append(cv2.approxPolyDP(c, 2 * PPM, True))
        self.bowls = holes
        roof = roof.astype(bool) & (D > self.half + 12)           # never over the track corridor
        sh = np.zeros_like(roof); o = int(4 * PPM); sh[o:, o:] = roof[:-o, :-o]
        sel = sh & ~roof; A[sel] = (np.asarray(A[sel], float) * 0.55).astype(np.uint8)     # GTA-style drop shadow
        A[roof] = np.where((bay[roof] > 0.1)[:, None], (232, 232, 238), (220, 222, 230))
        edge = roof & ~ndi.binary_erosion(roof, iterations=2); A[edge] = (170, 172, 184)
        for hole in self.bowls: self.stadium_bowl(A, hole)
        self.lc_treemask = (K == 3) | (K == 2) & False

    def stadium_bowl(self, A, hole):
        """open stadium bowl: seat rings stepping down to a striped pitch with white lines"""
        import cv2
        m = np.zeros(A.shape[:2], np.uint8); cv2.fillPoly(m, [hole], 1); m = m.astype(bool)
        d = ndi.distance_transform_edt(m) / PPM
        seats = m & (d < 14)
        ring = (d // 1.4).astype(int)
        A[seats] = np.where(((ring[seats] % 2) == 0)[:, None], (40, 150, 160), (30, 120, 132))   # aqua seat rows
        rng = self.rng; ys, xs = np.nonzero(seats); pick = rng.random(len(ys)) < 0.12
        A[ys[pick], xs[pick]] = (232, 120, 40)                                                     # orange seats
        pitch = m & (d >= 14)
        yy, xx = np.nonzero(pitch)
        A[pitch] = (60, 150, 60)
        A[yy[((xx + yy) // 18) % 2 == 0], xx[((xx + yy) // 18) % 2 == 0]] = (72, 168, 70)
        inner = pitch & ~ndi.binary_erosion(pitch, iterations=2); A[ndi.binary_erosion(pitch, iterations=8) & ~ndi.binary_erosion(pitch, iterations=10)] = (236, 236, 230)
        A[(d >= 13) & (d < 14) & m] = (20, 40, 44)
        self.treeblock = getattr(self, "treeblock", np.zeros(A.shape[:2], bool)) | m

    def lc_trees(self):
        """canopies on the tree class: sparse centres, shadows first"""
        T = self.lc_treemask & (self.D > self.half + 14) & ~getattr(self, "treeblock", np.zeros_like(self.lc_treemask))
        ys, xs = np.nonzero(T[::9, ::9]); ys, xs = ys * 9, xs * 9
        keep = self.rng.random(len(ys)) < 0.55
        pts = [(x + self.rng.integers(-3, 4), y + self.rng.integers(-3, 4), self.rng.uniform(1.8, 3.2) * PPM) for x, y in zip(xs[keep], ys[keep])]
        if self.style.get("tiles"):                                   # brand kit sprites (tree crown / palm, per venue)
            import tileworld
            spr = self.style.get("tree_sprite", "tree-crown")
            for x, y, r in sorted(pts, key=lambda p: p[1]): tileworld.stamp(A, spr, x, y)
        else:
            for x, y, r in pts: self.blob(x + r * .5, y + r * .5, r, COL["shadow"])
            for x, y, r in pts: self.blob(x, y, r, COL["tree"], COL["tree2"], COL["tree3"])

    def to_art_dir(self, v):                          # world direction -> art direction
        return np.stack([v[..., 0], -v[..., 1]], -1)

    # --- decorations
    def blob(self, cx, cy, r, col, col2=None, hl=None):
        A = self.A; h, w = A.shape[:2]
        x0, x1, y0, y1 = int(cx - r - 1), int(cx + r + 2), int(cy - r - 1), int(cy + r + 2)
        if x1 < 0 or y1 < 0 or x0 >= w or y0 >= h: return
        yy, xx = np.mgrid[max(0, y0):min(h, y1), max(0, x0):min(w, x1)]
        d = np.hypot(xx - cx, yy - cy) / r
        m = d <= 1
        sub = A[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1]
        sub[m] = col
        if col2 is not None: sub[m & (d > 0.7) & (((xx + yy) % 2) == 0)] = col2
        if hl is not None:
            mh = (np.hypot(xx - (cx - r * .35), yy - (cy - r * .35)) / r < .35) & m
            sub[mh] = hl

    def parking(self, A, D, xx, yy, bay):
        """stadium car parks (Miami): asphalt lots with painted bays, aisles, parked cars; grass verge by the track"""
        lot = D > self.half + 16
        A[lot] = np.where((bay[lot] > 0.2)[:, None], (104, 104, 112), (96, 96, 104))
        bx, by = xx % int(3 * PPM), yy % int(16 * PPM)
        lines = lot & (bx == 0) & ((by < 5.5 * PPM) | (by > 10.5 * PPM)) & (by % int(16 * PPM) != 0)
        A[lines] = (226, 226, 220)
        self.lot = lot
        # parked cars: random colours in bays, ~45 % occupied
        cols = [(220, 40, 40), (240, 240, 240), (30, 30, 34), (60, 110, 210), (230, 190, 40), (150, 150, 160), (40, 140, 90)]
        rng = self.rng
        for y in range(0, self.h - 20, int(16 * PPM)):
            for half_row in (0, 1):
                yb = y + (1 if half_row == 0 else int(10.5 * PPM) + 1)
                for x in range(0, self.w - 10, int(3 * PPM)):
                    if yb + 16 >= self.h or x + 10 >= self.w: continue
                    if rng.random() > 0.45 or not lot[yb + 6, x + 4]: continue
                    if D[min(yb + 8, self.h - 1), min(x + 4, self.w - 1)] < self.half + 20: continue
                    c = cols[rng.integers(len(cols))]
                    A[yb + 2:yb + 15, x + 3:x + 9] = (70, 70, 76)                     # shadow
                    A[yb + 1:yb + 14, x + 2:x + 8] = c
                    A[yb + 4:yb + 7, x + 3:x + 7] = (40, 50, 70)                      # windscreen
                    A[yb + 1, x + 2:x + 8] = tuple(min(255, v + 30) for v in c)

    def palms(self, n=None):
        rng = self.rng; n = n or int(self.w * self.h / 4000)
        for _ in range(n):
            x, y = rng.random() * self.w, rng.random() * self.h
            xi, yi = int(x), int(y)
            if self.D[yi, xi] < self.half + 12 or self.lake_mask[yi, xi]: continue
            r = rng.uniform(2.5, 4) * PPM
            for k in range(7):                                                        # shadow then fronds
                a = k / 7 * 2 * math.pi + rng.random() * .3
                for j in range(int(r)):
                    for dx, dy, col in ((r * .5, r * .5, (60, 66, 60)), (0, 0, (40, 150, 60) if j < r * .6 else (90, 190, 80))):
                        px, py = int(x + dx + math.cos(a) * j), int(y + dy + math.sin(a) * j)
                        if 0 <= px < self.w and 0 <= py < self.h: self.A[py, px] = col
            self.A[yi - 1:yi + 2, xi - 1:xi + 2] = (120, 90, 50)

    def trees(self, n=None):
        if self.biome == "parking": return self.palms()
        rng, h, w = self.rng, self.h, self.w
        n = n or int(w * h / 900)
        pts = rng.random((n, 2)) * [w, h]
        dens = ndi.gaussian_filter(rng.random((h // 40 + 1, w // 40 + 1)), 1.5)
        keep = []
        for x, y in pts:
            xi, yi = int(x), int(y)
            d = self.D[yi, xi]
            if d < self.half + 22 or self.lake_mask[yi, xi]: continue
            if dens[yi // 40, xi // 40] < np.quantile(dens, 0.45): continue
            keep.append((x, y, rng.uniform(2.5, 5.0) * PPM))
        for x, y, r in keep: self.blob(x + r * .45, y + r * .45, r, COL["shadow"])          # shadows first
        for x, y, r in keep: self.blob(x, y, r, COL["tree"], COL["tree2"], COL["tree3"])

    def rect_world(self, s0, s1, off0, off1):
        """polygon between arc lengths s0..s1 at lateral offsets off0..off1 (pit side), art coords"""
        ss = np.arange(int(s0), int(s1)) % len(self.C)
        a = self.C[ss] + self.Nrm[ss] * off0 * self.pit_side
        b = self.C[ss] + self.Nrm[ss] * off1 * self.pit_side
        return [tuple(q) for q in self.to_art(np.vstack([a, b[::-1]]))]

    def poly(self, pts, col, shadow=None):
        from PIL import ImageDraw
        m = Image.new("L", (self.w, self.h), 0); ImageDraw.Draw(m).polygon(pts, fill=1); m = np.asarray(m, bool)
        if shadow:
            sm = np.zeros_like(m); sm[shadow:, shadow:] = m[:-shadow, :-shadow]
            self.A[sm & ~m] = (np.asarray(self.A[sm & ~m], float) * 0.55).astype(np.uint8)
        self.A[m] = col
        return m

    def pitlane(self):
        if self.pit_path is not None and len(self.pit_path) > 10: return self.pitlane_real()
        s0, s1 = self.pit
        hf = self.half
        self.poly(self.rect_world(s0 - 60, s1 + 60, hf + 1.5, hf + 3), COL["wall"])            # pit wall
        self.poly(self.rect_world(s0 - 40, s1 + 40, hf + 3, hf + 16), COL["pitlane"])
        # pit lane markings
        for s in range(int(s0), int(s1), 6):
            self.poly(self.rect_world(s, s + 3, hf + 9.3, hf + 9.7), COL["line"])
        # garages + pit building roof with rooftop details and a strong GTA-like shadow
        m = self.poly(self.rect_world(s0, s1, hf + 16, hf + 34), COL["roof"], shadow=10)
        for s in range(int(s0), int(s1), 12):
            self.poly(self.rect_world(s + 1, s + 11, hf + 16, hf + 18), COL["roof2"])
            if self.rng.random() < .5: self.poly(self.rect_world(s + 3, s + 6, hf + 24, hf + 27), COL["roof3"], shadow=3)
        self.poly(self.rect_world(s0, s1, hf + 33, hf + 34), COL["roof2"])
        # grandstands on the other side of the straight, with crowd seen from above
        so = -self.pit_side
        gs = []
        for a, b in ((s0 + 20, s0 + 170), (s0 + 200, s1 - 10)):
            ss = np.arange(int(a), int(b)) % len(self.C)
            for row in range(9):
                off = hf + 12 + row * 2.2
                pts = np.vstack([self.C[ss] + self.Nrm[ss] * off * so, (self.C[ss] + self.Nrm[ss] * (off + 2.2) * so)[::-1]])
                mm = self.poly([tuple(q) for q in self.to_art(pts)], COL["seat"] if row % 2 else COL["seat2"])
                ys, xs = np.nonzero(mm)
                pick = (self.rng.random(len(ys)) < 0.5) & ((xs + ys) % 2 == 0)
                crowd = np.array([B["red"], (200, 30, 30), B["yellow"], (240, 240, 240), (60, 120, 220), (230, 120, 40), (40, 40, 40)])
                self.A[ys[pick], xs[pick]] = crowd[self.rng.integers(0, len(crowd), pick.sum())]
            # roof edge shadow strip
            pts = np.vstack([self.C[ss] + self.Nrm[ss] * (hf + 32) * so, (self.C[ss] + self.Nrm[ss] * (hf + 35) * so)[::-1]])
            self.poly([tuple(q) for q in self.to_art(pts)], COL["roof2"], shadow=8)

    def pitlane_real(self):
        """pit lane drawn along a real pit-lane trace (e.g. a pit-lane starter), garages on its far side"""
        from PIL import ImageDraw
        P = self.pit_path
        P, _ = resample_closed(P, 1.0) if False else (P, 0)
        seg = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
        P = np.stack([np.interp(np.arange(0, cum[-1], 1.0), cum, P[:, k]) for k in (0, 1)], 1)
        for _ in range(8): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
        # which side faces away from the track
        mid = len(P) // 2; a = self.to_art(P[mid] + N[mid] * 20).astype(int)
        away = 1 if self.D[min(max(a[1], 0), self.h - 1), min(max(a[0], 0), self.w - 1)] > self.D[int(self.to_art(P[mid])[1]), int(self.to_art(P[mid])[0])] else -1
        def band(o0, o1, col, shadow=None, a=0, b=None):
            Q = P[a:b]; NN = N[a:b]
            pts = np.vstack([Q + NN * o0 * away, (Q + NN * o1 * away)[::-1]])
            return self.poly([tuple(q) for q in self.to_art(pts)], col, shadow)
        band(-6, -4.5, COL["wall"]); band(-4.5, 6, COL["pitlane"])
        n = len(P); a, b = int(n * 0.2), int(n * 0.8)
        for k in range(a, b, 6): band(1.3, 1.7, COL["line"], a=k, b=k + 3)
        band(6, 24, COL["roof"], shadow=10, a=a, b=b)
        for k in range(a, b, 12):
            band(6, 8, COL["roof2"], a=k + 1, b=k + 11)
            if self.rng.random() < .5: band(13, 16, COL["roof3"], shadow=3, a=k + 3, b=k + 6)

    def startline(self):
        hf = self.half
        for i in range(-int(hf * PPM), int(hf * PPM)):
            for j in range(3):
                p = self.C[0] + self.Nrm[0] * i / PPM + self.T[0] * (j / PPM)
                a = self.to_art(p).astype(int)
                if 0 <= a[1] < self.h and 0 <= a[0] < self.w:
                    self.A[a[1], a[0]] = COL["line"] if ((i // 2 + j) % 2) else (20, 20, 20)
        # grid boxes (22 slots, 8 m apart, staggered)
        for k in range(22):
            s = -8 - 8 * k; side = 1 if k % 2 == 0 else -1
            ss = int(s) % len(self.C)
            for t in np.arange(0, 2.2, 1 / PPM):
                for o in np.arange(0.5, 4.5, 1 / PPM):
                    pass
            base = self.C[ss] + self.Nrm[ss] * side * 2.6
            for o in np.arange(-1.6, 1.6, 1 / PPM):
                a = self.to_art(base + self.Nrm[ss] * o).astype(int); self.A[a[1], a[0]] = COL["line"]

    # --- frame rendering
    def frame(self, cx, cy, zoom=1.0):
        """crop around world point (cx, cy); zoom 1 = 6 px/m. Returns PIL image W x H and the art origin"""
        aw, ah = int(W / UP / zoom), int(H / UP / zoom)
        c = self.to_art(np.array([cx, cy]))
        x0, y0 = int(c[0] - aw / 2), int(c[1] - ah / 2)
        x0 = min(max(0, x0), self.w - aw); y0 = min(max(0, y0), self.h - ah)
        crop = Image.fromarray(self.A[y0:y0 + ah, x0:x0 + aw])
        return crop.resize((W, H), Image.NEAREST), (x0, y0, UP * zoom)

    def screen(self, p, org):
        x0, y0, k = org; a = self.to_art(np.asarray(p, float)); return (a[..., 0] - x0) * k, (a[..., 1] - y0) * k


_SPR = {}
def car_image(team, k):
    key = (team, k)
    if key not in _SPR:
        _SPR[key] = car_sprite(team, 2026, view="top_s", scale=k)
    return _SPR[key]


def draw_car(im, team, x, y, heading_deg, k=2, ghost=False):
    """heading in world degrees (0 = east, counter-clockwise). Sprite nose points up (= north)."""
    spr = car_image(team, k).rotate(heading_deg - 90, resample=Image.NEAREST, expand=True)
    sh = Image.new("RGBA", spr.size, (0, 0, 0, 0)); a = spr.split()[3].point(lambda v: 90 if v else 0)
    sh.putalpha(a)
    off = int(4 * k / 2)
    im.paste(sh, (int(x - spr.width / 2 + off), int(y - spr.height / 2 + off)), sh)
    if ghost:
        al = spr.split()[3].point(lambda v: 120 if v else 0); spr.putalpha(al)
    im.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)


def text(im, x, y, t, p=4, col=None, font="ps2p", anchor="l", shadow=(10, 9, 8)):
    col = col or B["ink"]; m = RP.text_mask(t, font, p)
    xx = x - (m.size[0] if anchor == "r" else m.size[0] // 2 if anchor == "c" else 0)
    if shadow: im.paste(Image.new("RGB", m.size, shadow), (int(xx + p), int(y + p)), m)
    im.paste(Image.new("RGB", m.size, col), (int(xx), int(y)), m)
    return m.size[0]


def text_w(t, p=4, font="ps2p"): return RP.text_mask(t, font, p).size[0]


def panel(im, x, y, w, h, edge=None, fill=None, alpha=235):
    fill = fill or B["box"]; edge = edge or B["rule"]
    ov = Image.new("RGBA", (w, h), fill + (alpha,)); im.paste(ov, (x, y), ov)
    from PIL import ImageDraw
    ImageDraw.Draw(im).rectangle([x, y, x + w - 1, y + h - 1], outline=edge, width=4)
