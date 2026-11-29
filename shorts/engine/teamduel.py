"""Pixel Paddock F1 TEAM DUEL: a season of qualifying head-to-heads between two team-mates.
Rows (one per Grand Prix, with the flag of the event) drop into a timeline; the tug-of-war bar and the score build up;
each row has a centred gap bar (towards the faster driver in the last segment both set a time in).
H2H = qualifying classification (before grid penalties), Grand Prix qualifying only (no sprint qualifying)."""
import os, sys, math, json, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from replay import *                       # brand, tx/tw, finish_frame, brand_card, btext ...
import replay as RP, map_recap as M, music
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROW_H, LIST_Y0, LIST_Y1 = 14, 46, 170
AX, HALF, CAP, GAP_X = 66, 10, 0.5, 80                     # gap bar axis x, half width (px), full length = 0.5 s


def flag_img(cc):
    im = Image.open(f"{HERE}/flags/{cc}.png").convert("RGB")
    return im.resize((16, 12), Image.BOX)


class Season:
    def __init__(self, rows, a, b, col_a, col_b):
        self.rows, self.a, self.b, self.ca, self.cb = rows, a, b, col_a, col_b
        self.flags = {r["flag"]: flag_img(r["flag"]) for r in rows}


def draw_row(im, d, S, r, y, k_in, flash, dim=0.0):
    """one Grand Prix row; k_in 0..1 slide-in; flash>0 just revealed; dim 0..1 fades past rounds back"""
    x_off = int((1 - k_in) * 140)
    if y < LIST_Y0 - 1 or y > LIST_Y1: return
    win_a = r["win"] == S.a
    fade = lambda c: tuple(int(v * (1 - dim) + b * dim) for v, b in zip(c, BG))
    INK_, MUT_, EDGE_, ca, cb = fade(INK), fade(MUT), fade(EDGE), fade(S.ca), fade(S.cb)
    if flash > 0: d.rectangle([SAFE_X0 + x_off, y, SAFE_X1 - 1 + x_off, y + ROW_H - 2], fill=(40, 36, 30))
    fl = S.flags[r["flag"]]
    if dim: fl = Image.blend(fl, Image.new("RGB", fl.size, BG), dim)
    im.paste(fl, (SAFE_X0 + 1 + x_off, y + 1))
    tx(d, SAFE_X0 + 19 + x_off, y + 4, r["tag"], INK_ if not dim else MUT_)
    for side, pos, col, won in ((0, r["pa"], ca, win_a), (1, r["pb"], cb, not win_a)):
        lb = f"P{pos}"; x = (SAFE_X0 + 35 if side == 0 else SAFE_X1 - 17) + x_off; bw = 14
        if won:
            d.rectangle([x - 1, y + 1, x + bw - 2, y + 10], fill=col); tx(d, x + (bw - 2 - tw(lb)) // 2, y + 4, lb, BG)
        else:
            d.rectangle([x - 1, y + 1, x + bw - 2, y + 10], outline=EDGE_); tx(d, x + (bw - 2 - tw(lb)) // 2, y + 4, lb, MUT_)
    ax = AX + x_off
    d.line([(ax, y + 1), (ax, y + 10)], fill=EDGE_)
    if r.get("gap") is None:
        t = r.get("note", "-"); tx(d, ax - tw(t) // 2 + 8, y + 4, t, MUT_); return
    g = r["gap"]; L = max(1, int(round(min(abs(g), CAP) / CAP * HALF)))
    faster_a = g > 0                          # gap = time(b) - time(a): + means a faster
    col = ca if faster_a else cb
    if faster_a: d.rectangle([ax - L, y + 3, ax - 1, y + 8], fill=col)
    else: d.rectangle([ax + 1, y + 3, ax + L, y + 8], fill=col)
    if abs(g) > CAP:                           # capped: arrow tip
        tipx = ax - L - 1 if faster_a else ax + L + 1; d.line([(tipx, y + 4), (tipx, y + 7)], fill=col)
    t = f"{abs(g):.3f}"; tx(d, GAP_X, y + 4, t, col if r.get("seg") == "Q3" else MUT_)
    if r.get("seg") and r["seg"] != "Q3": tx(d, GAP_X + tw(t) + 2, y + 4, r["seg"], MUT_)


def header(im, d, S, na, nb, pop_a, pop_b, rnd, total):
    im = shade(im, (SAFE_X0, 7, SAFE_X1, 41), .15); d = ImageDraw.Draw(im)
    d.rectangle([SAFE_X0, 7, SAFE_X1 - 1, 40], outline=EDGE)
    tx(d, SAFE_X0 + 4, 11, S.a, S.ca); tx(d, SAFE_X1 - 5 - tw(S.b), 11, S.b, S.cb)
    mid = "QUALI H2H"; tx(d, (SAFE_X0 + SAFE_X1) // 2 - tw(mid) // 2, 11, mid, MUT)
    if rnd: rt = f"ROUND {rnd}/{total}"; tx(d, (SAFE_X0 + SAFE_X1) // 2 - tw(rt) // 2, 19, rt, MUT)
    sa, sb = str(na), str(nb)
    tx(d, SAFE_X0 + 4, 18, sa, GRN if pop_a else INK, 3); tx(d, SAFE_X1 - 5 - tw(sb, 3), 18, sb, GRN if pop_b else INK, 3)
    # tug of war
    x0, x1, y = SAFE_X0 + 4, SAFE_X1 - 5, 33; tot = na + nb
    split = x0 + (x1 - x0) * (na / tot if tot else .5)
    d.rectangle([x0, y, x1, y + 4], outline=EDGE)
    if tot:
        sp = int(split)
        if sp > x0 + 1: d.rectangle([x0 + 1, y + 1, sp, y + 3], fill=S.ca)
        if sp + 1 < x1 - 1: d.rectangle([sp + 1, y + 1, x1 - 1, y + 3], fill=S.cb)
    cx = (x0 + x1) // 2; d.line([(cx, y - 1), (cx, y + 5)], fill=MUT)
    return im, d


def hl_box(im, d, lines, y_row):
    """highlight fact: box at the top of the list, connector down to the row"""
    w = max(tw(t, s) for t, c, s in lines) + 10; h = sum(5 * s + 6 for t, c, s in lines) + 6
    x0 = (SAFE_X0 + SAFE_X1) // 2 - w // 2; y0 = LIST_Y0 + 4
    if y_row < y0 + h + 6: y0 = y_row + ROW_H + 4
    im = shade(im, (x0, y0, x0 + w, y0 + h), .05); d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=BG, outline=GRN)
    cy = y0 + h if y0 < y_row else y0
    d.line([(SAFE_X1 - 3, cy - (1 if y0 < y_row else 0)), (SAFE_X1 - 3, y_row + ROW_H // 2)], fill=GRN) if False else None
    yy = y0 + 5
    for t, c, s in lines:
        tx(d, x0 + (w - tw(t, s)) // 2, yy, t, c, s); yy += 5 * s + 6
    d.rectangle([SAFE_X0, y_row - 1, SAFE_X1 - 1, y_row + ROW_H - 2], outline=GRN)
    return im, d


def stats_card(im, lines, fr):
    d = ImageDraw.Draw(im); h = sum(5 * s + 8 for t, c, s in lines)
    y = 120 - h // 2
    for i, (t, c, s) in enumerate(lines):
        if fr >= 6 + i * 14: tx(d, (NW - tw(t, s)) // 2, y, t, c, s)
        y += 5 * s + 8
    return im


def render(S, name, title, outro, highlights, stats, step=26, hold=72):
    apply_brand(); M.HIRES = []
    globals().update({k: getattr(M, k) for k in ('INK', 'MUT', 'YEL', 'GRN', 'RED', 'EDGE', 'PANEL', 'BG')})
    # timeline: reveal frame of each row (+ pauses after highlight rows)
    rev, f = [], 10
    for r in S.rows:
        rev.append(f); f += step + (hold if r["rnd"] in highlights else 0)
    F_main = f + 60
    segs = [dict(frames=110, brand=title, kind="title"), dict(frames=F_main, kind="main"),
            dict(frames=130, kind="stats"), dict(frames=140, brand=outro, kind="outro", follow=True)]
    total = sum(s["frames"] for s in segs)
    # audio: a blip per row, fanfare-ish on highlights
    aud = [dict(frames=110, note=[1, 1, 1]), dict(frames=F_main, call=[(x,) for x in rev]),
           dict(frames=130, note=[1] * len(stats)), dict(frames=140)]
    wav = M.make_audio(name, motif=False)(aud, total)
    song = music.song(total / FPS + 1, [(0, "title"), (110 / FPS, "race"), ((110 + F_main) / FPS, "podium"), ((240 + F_main) / FPS, "outro")])
    with wave.open(wav) as w: fx = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32767
    n = min(len(fx), len(song)); mixd = np.tanh(fx[:n] * .9 + song[:n] * .55)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((mixd * 32767 * .9).astype(np.int16).tobytes())
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{NW*SC}x{NH*SC}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-af", "volume=7dB,alimiter=limit=0.95",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", f"{OUT}/{name}.mp4"], stdin=subprocess.PIPE)
    snaps = []; N = len(S.rows); vis = (LIST_Y1 - LIST_Y0) // ROW_H
    for s in segs:
        for fr in range(s["frames"]):
            if s["kind"] in ("title", "outro"):
                big = brand_card(fr, None, s["brand"], None, False, s.get("follow", False), False)
                if s["kind"] == "title": big = title_two(big, S, fr, 880)
                M.HIRES = []; p.stdin.write(big.tobytes())
                if fr == s["frames"] - 4: snaps.append(big.resize((NW, NH), Image.NEAREST))
                continue
            im = Image.new("RGB", (NW, NH), BG); d = ImageDraw.Draw(im)
            if s["kind"] == "main":
                shown = [i for i in range(N) if fr >= rev[i]]; k = len(shown)
                na = sum(1 for i in shown if S.rows[i]["win"] == S.a); nb = k - na
                last = shown[-1] if shown else None
                pop = last is not None and fr - rev[last] < 10
                # smooth scroll: keep the newest row at the bottom of the window
                tgt = max(0, k - vis); prev = max(0, k - 1 - vis)
                u = min(1, (fr - rev[last]) / 8) if last is not None else 1
                top = prev + (tgt - prev) * (1 - (1 - u) ** 2)
                for i in shown:
                    y = int(round(LIST_Y0 + (i - top) * ROW_H))
                    kin = min(1, (fr - rev[i]) / 7); kin = 1 - (1 - kin) ** 2
                    cur = i == last
                    if cur: d.rectangle([SAFE_X0, y - 1, SAFE_X1 - 1, y + ROW_H - 2], fill=(38, 34, 28), outline=EDGE)
                    draw_row(im, d, S, S.rows[i], y, kin, 0, 0.0 if cur else .6)
                im, d = header(im, d, S, na, nb, pop and S.rows[last]["win"] == S.a, pop and S.rows[last]["win"] == S.b,
                               S.rows[last]["rnd"] if last is not None else 0, S.total)
                if last is not None and S.rows[last]["rnd"] in highlights and 12 <= fr - rev[last] < step + hold - 4:
                    y = int(round(LIST_Y0 + (last - top) * ROW_H)); im, d = hl_box(im, d, highlights[S.rows[last]["rnd"]], y)
            else:
                im = stats_card(im, stats, fr)
            if fr == s["frames"] - 4 or (s["kind"] == "main" and fr in (rev[min(6, N - 1)] + 20, rev[N // 2] + 20)): snaps.append(im)
            p.stdin.write(finish_frame(im).tobytes())
    p.stdin.close(); p.wait()
    sh = Image.new("RGB", (180 * len(snaps), 320))
    for i, s_ in enumerate(snaps): sh.paste(s_.resize((180, 320), Image.NEAREST), (i * 180, 0))
    sh.save(f"{OUT}/{name}_sheet.png"); print(name, "sec", round(total / FPS, 1))


def title_two(big, S, fr, y0):
    W = big.size[0]; d = ImageDraw.Draw(big); K = 7
    for i, (code, key, last) in enumerate(S.title_cars):
        k = ease(min(1, max(0, fr - 30 - i * 4) / 14))
        if k <= 0: continue
        sm = Image.new("RGB", (34, 34), PP["paper"]); draw_car(ImageDraw.Draw(sm), 17, 17, -math.pi / 2, key, 30)
        car = sm.resize((34 * K, 34 * K), Image.NEAREST)
        mask = Image.fromarray((np.abs(np.asarray(car, int) - np.array(PP["paper"])).sum(2) > 6).astype(np.uint8) * 255)
        cx = int(W / 2 + (-1 if i == 0 else 1) * (W * .22 + (1 - k) * W * .5)); big.paste(car, (cx - 17 * K, y0), mask)
        if k >= 1:
            ln = btext(big, last, "label", 4, PP["ink"], y0 + 34 * K + 40, cx)
            d.rectangle([cx - ln // 2, y0 + 34 * K + 70, cx + ln // 2, y0 + 34 * K + 77], fill=S.ca if i == 0 else S.cb)
    if fr >= 46: btext(big, "VS", "head", 6, PP["acc"], y0 + 17 * K)
    return big
