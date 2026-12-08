"""Pixel Paddock F1 QUALI GAPS ON TRACK: the Q3 top 10 placed on the real track behind the pole-sitter.
Each car sits where the pole-sitter was <gap> seconds before he crossed the line (pole lap position data,
OpenF1), i.e. how far back each car would be if all ten laps had started together. Real sizes: car 5.6 m, track 16 m.
Camera starts tight on the line and zooms out car by car."""
import os, sys, math, json, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duel as DU
from duel import *
import map_recap as M, music
from PIL import Image, ImageDraw
from replay import RTrack


def rot_about(P, c, a):
    ca, sa = math.cos(a), math.sin(a); Q = np.asarray(P, float) - c
    return np.stack([Q[..., 0] * ca - Q[..., 1] * sa, Q[..., 0] * sa + Q[..., 1] * ca], -1) + c


class Gaps:
    def __init__(self, raw, pole, second, rows):
        """rows = [(pos, code, gap_s, team_colour_hex)] incl. the pole-sitter with gap 0"""
        self.du = Duel(raw, pole, second); A = self.du.cars[0]; du = self.du
        E = du.dist(A, A["lap"]); x, y, h = du.at(E)
        self.a = -math.pi / 2 - h; self.c0 = np.array([x, y])          # rotate so the cars drive up the screen
        C = rot_about(du.C, self.c0, self.a); self.tr = RTrack(C, du.length)
        self.cars = []; used = []
        for pos, code, g, hexcol in rows:
            d = du.dist(A, A["lap"] - g); px_, py_, hh = du.at(d)
            p = rot_about(np.array([px_, py_]), self.c0, self.a); hh += self.a
            lat = 0.0                                                      # near-identical gaps: side by side
            for q in used:
                if abs(q[0] - d) < 6.5 and abs(q[1] - lat) < 3: lat = -3.6 if q[1] >= 0 else 3.6
            used.append((d, lat))
            p = p + lat * np.array([-math.sin(hh), math.cos(hh)])
            key = f"QG_{hexcol}"; TEAMS.setdefault(key, livery(hexcol))
            self.cars.append(dict(pos=pos, code=code, gap=g, m=E - d, p=p, h=hh, team=key,
                                  col=tuple(int(hexcol[i:i + 2], 16) for i in (0, 2, 4))))
        self.line = self.c0; self.line_h = -math.pi / 2


def render(G, name, title, outro, notes_end, step=2.5, tail=4.0):
    import replay as RP
    apply_brand(); M.HIRES = []
    globals().update({k: getattr(M, k) for k in ('INK', 'MUT', 'YEL', 'GRN', 'RED', 'EDGE', 'PANEL', 'BG')})
    tr = G.tr; SIZE.update(track_m=G.track_draw, car_m=5.6, fit=tr.fit)
    N = len(G.cars); F_main = int((N * step + tail) * FPS)
    segs = [dict(frames=110, brand=title, kind="title"), dict(frames=F_main, kind="main"),
            dict(frames=130, brand=outro, kind="outro", follow=True)]
    total = sum(s["frames"] for s in segs)
    reveal = [int((.4 + i * step) * FPS) for i in range(N)]
    aud = [dict(frames=110, note=[1, 1, 1]), dict(frames=F_main, call=[(r,) for r in reveal]), dict(frames=130)]
    wav = M.make_audio(name, motif=False)(aud, total)
    song = music.song(total / FPS + 1, [(0, "title"), (110 / FPS, "tension"), ((110 + F_main - tail * FPS) / FPS, "podium"), ((110 + F_main) / FPS, "outro")])
    with wave.open(wav) as w: fx = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32767
    n = min(len(fx), len(song)); mixd = np.tanh(fx[:n] * .9 + song[:n] * .55)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((mixd * 32767 * .9).astype(np.int16).tobytes())
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{NW*SC}x{NH*SC}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-af", "volume=7dB,alimiter=limit=0.95",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", f"{OUT}/{name}.mp4"], stdin=subprocess.PIPE)
    VX0, VX1, VY0, VY1 = 8, 116, 52, 146
    VXF = 60                                                  # final view: track on the left, ladder on the right                     # map viewport (logical px) inside the safe zone
    def cam_for(k):
        pts = [G.line + np.array([0, -6])] + [c["p"] for c in G.cars[:k + 1]]
        xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
        w_m = max(30, max(xs) - min(xs) + 22); h_m = max(26, max(ys) - min(ys) + 16)
        z = min((VX1 - VX0) / (w_m * tr.fit), (VY1 - VY0) / (h_m * tr.fit))
        return np.array([(max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2]), z
    cams = [cam_for(k) for k in range(N)]
    snaps = []
    for s in segs:
        for fr in range(s["frames"]):
            if s["kind"] != "main":
                big = brand_card(fr, None, s["brand"], None, False, s.get("follow", False), False)
                M.HIRES = []; p.stdin.write(big.tobytes())
                if fr == s["frames"] - 4: snaps.append(big.resize((NW, NH), Image.NEAREST))
                continue
            im = Image.new("RGB", (NW, NH), BG)
            k = max([i for i in range(N) if fr >= reveal[i]] or [0])
            u = ease(min(1, (fr - reveal[k]) / (.9 * FPS))) if k > 0 else 1
            c0, z0 = cams[max(0, k - 1)]; c1, z1 = cams[k]
            cx, cy = c0 + (c1 - c0) * u; z = z0 * (z1 / z0) ** u
            tf_ = fr - reveal[-1] - int(1.2 * FPS)
            if tf_ > 0: cx = cx + ((VX0 + VX1) / 2 - (VX0 + VXF) / 2) / (tr.fit * z) * ease(tf_ / 20)
            cam = (cx, cy - (VY0 + VY1 - NH) / 2 / (tr.fit * z), z)  # centre on the viewport, not the screen
            d = draw_map(im, tr, cam)
            fx_, fy_ = project(tr, cam, G.line); hw = track_w(z) / 2       # chequered line
            for q in range(-int(hw), int(hw) + 1):
                for r_ in (0, 1): d.point((fx_ + q, fy_ - r_), fill=INK if (q + r_) % 2 else BG)
            px = max(4, car_px(z))
            shown = [c for i, c in enumerate(G.cars) if fr >= reveal[i]]
            for c in shown:
                sx, sy = project(tr, cam, c["p"]); draw_car(d, sx, sy, c["h"], c["team"], px)
            tend = fr - reveal[-1] - int(1.2 * FPS)
            for c in (shown if tend <= 0 else []):                             # code labels beside the cars
                sx, sy = project(tr, cam, c["p"]); right = c["p"][0] >= G.line[0] - .5
                lx = int(sx + px * .35 + 3) if right else int(sx - px * .35 - 3 - tw(c["code"]))
                ly = int(sy - 2); d.rectangle([lx - 1, ly - 1, lx + tw(c["code"]), ly + 5], fill=BG); tx(d, lx, ly, c["code"], c["col"])
            # header
            im = shade(im, (SAFE_X0, 30, SAFE_X1 - 10, 46), .15); d = ImageDraw.Draw(im)
            tx(d, SAFE_X0 + 3, 33, "Q3 GAP ON TRACK", INK); tx(d, SAFE_X0 + 3, 40, G.sub, MUT)
            pk = f"P{G.cars[k]['pos']}/{N}"; tx(d, SAFE_X1 - 13 - tw(pk, 2), 35, pk, GRN, 2)
            if tend > 0:                                                       # final ladder, right of the track
                lx0 = 66; ly0 = 55
                im = shade(im, (lx0 - 3, ly0 - 4, SAFE_X1 - 10, ly0 + 9 * N), .25); d = ImageDraw.Draw(im)
                for i, c in enumerate(G.cars):
                    if tend < i * 3: break
                    yy = ly0 + i * 9; tx(d, lx0, yy, f"P{c['pos']}", MUT); tx(d, lx0 + 16, yy, c["code"], c["col"])
                    mt = "POLE" if c["gap"] == 0 else f"{c['m']:.0f} M"; tx(d, SAFE_X1 - 13 - tw(mt), yy, mt, INK)
            # info box for the newest car
            c = G.cars[k]; y0 = 150
            im = shade(im, (SAFE_X0, y0, SAFE_X1 - 10, y0 + 24), .1); d = ImageDraw.Draw(im)
            d.rectangle([SAFE_X0, y0, SAFE_X1 - 11, y0 + 23], outline=c["col"] if tend <= 0 else GRN)
            if tend <= 0:
                tx(d, SAFE_X0 + 4, y0 + 4, f"P{c['pos']} {c['code']}", c["col"], 2)
                line2 = f"POLE {G.pole_time}" if c["gap"] == 0 else f"+{c['gap']:.3f} S = {c['m']:.0f} M BACK"
                tx(d, SAFE_X0 + 4, y0 + 15, line2, INK)
            else:
                for i, (t_, col) in enumerate(notes_end):
                    if tend > 20 + i * 20: tx(d, SAFE_X0 + 4, y0 + 5 + i * 9, t_, col)
            if fr in (reveal[0] + 20, reveal[3] + 40, reveal[-1] + 40, s["frames"] - 4): snaps.append(im)
            p.stdin.write(finish_frame(im).tobytes())
    p.stdin.close(); p.wait()
    sh = Image.new("RGB", (180 * len(snaps), 320))
    for i, s_ in enumerate(snaps): sh.paste(s_.resize((180, 320), Image.NEAREST), (i * 180, 0))
    sh.save(f"{OUT}/{name}_sheet.png"); print(name, "sec", round(total / FPS, 1))
