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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "toolkit"))
from cars import sprite as car_sprite
LIB = {"Red Bull Racing": "Red Bull", "Haas F1 Team": "Haas", "Kick Sauber": "Audi"}
CAR_L, LANES, CLEAR = 5.6, (-1.8, 1.8, -5.4, 5.4), 5.8                 # m; lanes across a 15 m track


def rot_about(P, c, a):
    ca, sa = math.cos(a), math.sin(a); Q = np.asarray(P, float) - c
    return np.stack([Q[..., 0] * ca - Q[..., 1] * sa, Q[..., 0] * sa + Q[..., 1] * ca], -1) + c


class Gaps:
    def __init__(self, raw, pole, second, rows, teams):
        """rows = [(pos, code, gap_s, team_colour_hex)] incl. the pole-sitter with gap 0"""
        self.du = Duel(raw, pole, second); A = self.du.cars[0]; du = self.du
        E = du.dist(A, A["lap"]); x, y, h = du.at(E)
        self.a = -math.pi / 2 - h; self.c0 = np.array([x, y])          # rotate so the cars drive up the screen
        C = rot_about(du.C, self.c0, self.a); self.tr = RTrack(C, du.length)
        self.cars = []; used = []
        for pos, code, g, hexcol in rows:
            d = du.dist(A, A["lap"] - g); px_, py_, hh = du.at(d)
            p = rot_about(np.array([px_, py_]), self.c0, self.a); hh += self.a
            lat = None                                                     # close gaps: next free lane, like a grid
            for ln in LANES:
                if all(abs(q[0] - d) >= CLEAR for q in used if q[1] == ln): lat = ln; break
            if lat is None:
                lat = max(LANES, key=lambda ln: min([abs(q[0] - d) for q in used if q[1] == ln] or [99]))
            used.append((d, lat))
            p = p + lat * np.array([-math.sin(hh), math.cos(hh)])
            key = f"QG_{hexcol}"; TEAMS.setdefault(key, livery(hexcol))
            self.cars.append(dict(pos=pos, code=code, gap=g, m=E - d, p=p, h=hh, team=key, lat=lat, lib=LIB.get(teams[code], teams[code]),
                                  col=tuple(int(hexcol[i:i + 2], 16) for i in (0, 2, 4))))
        self.line = self.c0; self.line_h = -math.pi / 2


def render(G, name, title, outro, notes_end, step=1.6, tail=3.5):
    import replay as RP
    apply_brand(); M.HIRES = []
    globals().update({k: getattr(M, k) for k in ('INK', 'MUT', 'YEL', 'GRN', 'RED', 'EDGE', 'PANEL', 'BG')})
    tr = G.tr; SIZE.update(track_m=G.track_draw, car_m=5.6, fit=tr.fit)
    N = len(G.cars); F_main = int((N * step + tail) * FPS)
    segs = [dict(frames=80, brand=title, kind="title"), dict(frames=F_main, kind="main"),
            dict(frames=100, brand=outro, kind="outro", follow=True)]
    total = sum(s["frames"] for s in segs)
    reveal = [int((.3 + i * step) * FPS) for i in range(N)]
    aud = [dict(frames=80, note=[1, 1, 1]), dict(frames=F_main, call=[(r,) for r in reveal]), dict(frames=100)]
    wav = M.make_audio(name, motif=False)(aud, total)
    song = music.song(total / FPS + 1, [(0, "title"), (80 / FPS, "tension"), ((80 + F_main - tail * FPS) / FPS, "podium"), ((80 + F_main) / FPS, "outro")])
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
            u = ease(min(1, (fr - reveal[k]) / (.6 * FPS))) if k > 0 else 1
            c0, z0 = cams[max(0, k - 1)]; c1, z1 = cams[k]
            cx, cy = c0 + (c1 - c0) * u; z = z0 * (z1 / z0) ** u
            tf_ = fr - reveal[-1] - int(1.2 * FPS)
            if tf_ > 0: cx = cx + ((VX0 + VX1) / 2 - (VX0 + VXF) / 2) / (tr.fit * z) * ease(tf_ / 20)
            cam = (cx, cy - (VY0 + VY1 - NH) / 2 / (tr.fit * z), z)  # centre on the viewport, not the screen
            d = draw_map(im, tr, cam)
            fx_, fy_ = project(tr, cam, G.line); hw = track_w(z) / 2       # chequered line
            for q in range(-int(hw), int(hw) + 1):
                for r_ in (0, 1): d.point((fx_ + q, fy_ - r_), fill=INK if (q + r_) % 2 else BG)
            shown = [c for i, c in enumerate(G.cars) if fr >= reveal[i]]
            ppm = tr.fit * z                                                   # logical px per metre
            sprites = []
            for c in shown:
                sx, sy = project(tr, cam, c["p"]); L = CAR_L * ppm * SC          # car length in full-res px
                sp = car_sprite(c["lib"], 2026, "top", scale=1)
                k_ = L / 23.0; sp = sp.resize((max(4, round(sp.size[0] * k_)), max(5, round(sp.size[1] * k_))), Image.NEAREST)
                ang = -(math.degrees(c["h"]) + 90)
                if abs(ang) > .5: sp = sp.rotate(ang, expand=True, resample=Image.NEAREST)
                sprites.append((sp, int(sx * SC - sp.size[0] / 2), int(sy * SC - sp.size[1] / 2)))
            tend = fr - reveal[-1] - int(1.2 * FPS)
            if tend <= 0:                                                      # labels outside the track, per side
                for side in (-1, 1):
                    cs = sorted([c for c in shown if (c["lat"] >= 0) == (side > 0)], key=lambda c: c["p"][1])
                    prev = -99
                    for c in cs:
                        sx, sy = project(tr, cam, c["p"]); ex, _ = project(tr, cam, G.line + np.array([side * 8.5, 0]))
                        ly = max(int(sy - 2), prev + 8); prev = ly
                        lx = int(ex + 2) if side > 0 else int(ex - 2 - tw(c["code"]))
                        d.line([(sx + side * CAR_L * ppm * .2, sy), (lx if side < 0 else lx - 1, ly + 2)], fill=c["col"]) if False else None
                        d.rectangle([lx - 1, ly - 1, lx + tw(c["code"]), ly + 5], fill=BG); tx(d, lx, ly, c["code"], c["col"])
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
            # info box for the newest car: big metres, small time gap; pops in with each car
            c = G.cars[k]; y0 = 146; hh = 30
            im = shade(im, (SAFE_X0, y0, SAFE_X1 - 10, y0 + hh), .1); d = ImageDraw.Draw(im)
            d.rectangle([SAFE_X0, y0, SAFE_X1 - 11, y0 + hh - 1], outline=c["col"] if tend <= 0 else GRN)
            if tend <= 0:
                age = fr - reveal[k]; pop = age < 5
                tx(d, SAFE_X0 + 4, y0 + 5, f"P{c['pos']}", MUT, 2); tx(d, SAFE_X0 + 4, y0 + 16, c["code"], c["col"], 2)
                big = "POLE" if c["gap"] == 0 else f"+{c['m']:.0f} M"
                small = G.pole_time if c["gap"] == 0 else f"+{c['gap']:.3f} S"
                bx = SAFE_X1 - 15 - tw(big, 3)
                if age >= 2: tx(d, bx, y0 + 4, big, YEL if pop else GRN, 3)
                if age >= 6: tx(d, SAFE_X1 - 15 - tw(small), y0 + 20, small, INK)
            else:
                for i, (t_, col) in enumerate(notes_end):
                    if tend > 20 + i * 20: tx(d, SAFE_X0 + 4, y0 + 8 + i * 9, t_, col)
            if fr in (reveal[0] + 20, reveal[3] + 40, reveal[-1] + 40, s["frames"] - 4): snaps.append(im)
            big = finish_frame(im)
            for sp, x_, y_ in sprites: big.paste(sp, (x_, y_), sp)
            p.stdin.write(big.tobytes())
    p.stdin.close(); p.wait()
    sh = Image.new("RGB", (180 * len(snaps), 320))
    for i, s_ in enumerate(snaps): sh.paste(s_.resize((180, 320), Image.NEAREST), (i * 180, 0))
    sh.save(f"{OUT}/{name}_sheet.png"); print(name, "sec", round(total / FPS, 1))
