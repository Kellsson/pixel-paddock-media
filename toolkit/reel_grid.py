"""Starting-grid reel (1080x1920): staggered 2-wide grid builds from the back, pole slams in last,
then key facts and race-start times. Same look/sound as reel_v4. First used Qatar 2026 (29.11.26)."""
import os, sys, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from pp import C
from post_usgp import GREEN
from reel_results import big, width, R, TEAM, hx, W, H, FPS, OUT
from reel_v3 import BG, slam, LOGO
from reel_v4 import track_pts, draw_track, tone, noise, mix, write_wav, NOTE, SR

RED = (230, 80, 80)
CAR = [".wwwwwwwwwwwww.",
       ".......b.......",
       ".TT....b....TT.",
       ".TT...bbb...TT.",
       ".TTbbbbbbbbbTT.",
       ".TT...bbb...TT.",
       "......bbb......",
       ".....bbbbb.....",
       ".....bchcb.....",
       ".....bcccb.....",
       "....bbbbbbb....",
       "...bbbbbbbbb...",
       "...bbsbbbsbb...",
       "...bbbbbbbbb...",
       "....bbbbbbb....",
       "TTT..bbbbb..TTT",
       "TTT..bbbbb..TTT",
       "TTT.bbbbbbb.TTT",
       "TTT...bbb...TTT",
       "...wwwwwwwww...",
       "...w.......w..."]
def car_sprite(team, sc=7):
    tc = hx(TEAM[team]); dark = tuple(int(v * 0.6) for v in tc)
    pal = {"b": tc, "w": dark, "T": (92, 86, 76), "c": (20, 18, 16), "h": C["ink"], "s": C["ink"]}
    im = Image.new("RGBA", (len(CAR[0]), len(CAR)), (0, 0, 0, 0))
    for y, row in enumerate(CAR):
        for x, ch in enumerate(row):
            if ch in pal: im.putpixel((x, y), pal[ch] + (255,))
    return im.resize((im.width * sc, im.height * sc), Image.NEAREST)

def make(grid, out_name, gp, facts, times, pens=None, cover_frame=80):
    """grid: [(code, team, number)] P1 first. pens: {code: '-3'}. facts: 3 short lines. times: [(city, 'HH:MM', note)]."""
    pens = pens or {}
    TP = track_pts(gp); n = len(grid)
    INTRO = 110; G0 = INTRO + 8; STEP = 8
    T = {}  # appear frame per grid index (back to front, pole extra delay)
    for k, i in enumerate(range(n - 1, 0, -1)): T[i] = G0 + k * STEP
    T[0] = T[1] + 30
    G_END = T[0] + 80
    K0 = G_END + 20; KSTEP = 22; TT = {}
    for k, i in enumerate(range(9, 0, -1)): TT[i] = K0 + k * KSTEP
    TT[0] = TT[1] + 40; K_END = TT[0] + 90
    F_END = K_END + 120; Z_END = F_END + 125; total = Z_END + 120
    SPR = {t: car_sprite(t) for _, t, _ in grid[:10]}
    BIG = 14
    while width(gp, "head", BIG) > 1000: BIG -= 1
    # sound
    buf = np.zeros(int(SR * total / FPS) + SR)
    for t0 in (0, 14, 32, 54): mix(buf, noise(0.10, 0.18) + tone(110, 0.10, 0.15), t0 / FPS)
    mel = [("C5", 0, .12), ("E5", 7, .12), ("G5", 14, .12), ("C6", 21, .25), ("G5", 32, .12), ("A5", 39, .12), ("C6", 46, .12), ("E5", 54, .16), ("G5", 61, .16), ("C6", 68, .5)]
    for nm, f0, du in mel: mix(buf, tone(NOTE[nm], du, 0.11, decay=4), f0 / FPS)
    scale = ["C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5"]
    for k, i in enumerate(range(n - 1, 0, -1)): mix(buf, tone(NOTE[scale[min(8, k * 9 // (n - 1))]], 0.06, 0.12), T[i] / FPS)
    for f in ("C5", "E5", "G5", "C6"): mix(buf, tone(NOTE[f], 0.7, 0.12, decay=3), T[0] / FPS)
    mix(buf, noise(0.25, 0.2, 12), (T[0] + 6) / FPS)
    for k, i in enumerate(range(9, 0, -1)): mix(buf, tone(NOTE[scale[k]], 0.12, 0.14), (TT[i] + 14) / FPS)
    for f in ("C5", "E5", "G5", "C6"): mix(buf, tone(NOTE[f], 0.8, 0.12, decay=3), (TT[0] + 18) / FPS)
    mix(buf, noise(0.25, 0.2, 12), (TT[0] + 22) / FPS)
    for t0 in (K_END, F_END): mix(buf, tone(NOTE["A5"], 0.15, 0.15), t0 / FPS); mix(buf, tone(NOTE["E5"], 0.2, 0.12), (t0 + 5) / FPS)
    for k, f in enumerate(("C5", "E5", "G5")): mix(buf, tone(NOTE[f], 0.15, 0.15), (Z_END + k * 8) / FPS)
    wav = f"{OUT}/{out_name}.wav"; write_wav(buf * 0.9, wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", f"{OUT}/{out_name}.mp4"], stdin=subprocess.PIPE)
    ROWS = (n + 1) // 2; TOP = 440; PITCH = (1520 - TOP) / ROWS; SH = int(PITCH * 0.95)
    def slot(im, d, i, fi):
        code, team, num = grid[i]; pos = i + 1
        col = i % 2; row = i // 2
        x0 = 60 if col == 0 else 560; y = TOP + row * PITCH + (0 if col == 0 else PITCH / 2)
        u = min(1, (fi - T[i]) / 7); dy = int((1 - u) ** 2 * -160)
        y += dy; pole = i == 0
        R(d, x0, y, x0 + 460, y + SH - 10, GREEN if pole else C["box"])
        R(d, x0, y, x0 + 460, y + 6, C["ink"] if not pole else C["onred"])  # grid line
        ink = C["onred"] if pole else C["ink"]
        big(im, x0 + 16, y + SH - 32, f"P{pos}", "head", 4, C["onred"] if pole else C["mute"])
        R(d, x0 + 132, y + 18, x0 + 144, y + SH - 26, hx(TEAM[team]))
        big(im, x0 + 162, y + SH - 26, code, "head", 6, ink)
        if code in pens: big(im, x0 + 446, y + SH - 32, f"{pens[code]} PEN", "labelb", 4, RED, right=True)
        else: big(im, x0 + 446, y + SH - 32, f"No. {num}", "label", 4, ink if pole else C["mute"], right=True)
    snaps = {}
    for fi in range(total):
        im = BG.copy(); d = ImageDraw.Draw(im)
        if fi < INTRO:
            slam(im, fi, 0, 0, 520, "F1 STARTING GRID", "head", 7, C["mute"], center=True)
            slam(im, fi, 14, 0, 760, gp, "head", BIG, C["ink"], center=True)
            slam(im, fi, 32, 0, 960, "SUNDAY", "head", 12, GREEN, center=True)
            slam(im, fi, 54, 0, 1100, f"LIGHTS OUT {times[1][1]} UTC", "head", 6, C["mute"], center=True)
            draw_track(im, TP, min(1, max(0, fi / 70)))
            if fi == cover_frame: snaps["intro"] = im.copy(); im.save(f"{OUT}/{out_name}_cover.png")
        elif fi < G_END:
            big(im, 40, 330, f"F1 {gp}" if len(gp) <= 8 else gp, "head", 9 if len(gp) <= 8 else 7, C["ink"])
            big(im, W - 40, 330, "GRID", "head", 9, GREEN, right=True)
            big(im, 40, 390, "STARTING GRID · ALL 22", "label", 6, C["mute"])
            R(d, 40, 410, W - 40, 420, C["ink"])
            for i in range(n - 1, -1, -1):
                if fi >= T[i]: slot(im, d, i, fi)
            if fi >= T[0] + 12 and pens:
                big(im, 40, 1600, "PEN = GRID PENALTY (PLACES DROPPED)", "label", 5, RED)
            if T[0] + 6 <= fi < T[0] + 14:
                off = [6, -6, 4, -4, 3, -2, 1, 0][fi - T[0] - 6]
                im = im.transform(im.size, Image.AFFINE, (1, 0, off, 0, 1, 0), fillcolor=C["paper"])
            if fi == G_END - 1: snaps["grid"] = im.copy()
        elif fi < K_END:
            big(im, 40, 330, "TOP 10", "head", 9, C["ink"])
            big(im, W - 40, 330, "GRID", "head", 9, GREEN, right=True)
            big(im, 40, 390, f"{gp} GP · SUNDAY", "label", 6, C["mute"])
            R(d, 40, 410, W - 40, 420, C["ink"])
            KTOP, KP = 460, 210
            for i in range(9, -1, -1):
                if fi < TT[i]: continue
                code, team, num = grid[i]; col = i % 2; row = i // 2; pole = i == 0
                x0 = 60 if col == 0 else 560; y = KTOP + row * KP + (0 if col == 0 else KP // 2)
                R(d, x0, y, x0 + 460, y + 8, C["ink"])               # grid line
                R(d, x0, y + 8, x0 + 12, y + 160, C["rule"])         # box side
                u = min(1, (fi - TT[i]) / 20); e = 1 - (1 - u) ** 3
                cy = int(y + 20 + (1 - e) * (H - y)); spr = SPR[team]
                im.paste(spr, (x0 + 24, cy - 6), spr)
                if u >= 1:
                    big(im, x0 + 150, y + 62, f"P{i + 1}", "head", 5, GREEN if pole else C["mute"])
                    big(im, x0 + 150, y + 128, code, "head", 8, GREEN if pole else C["ink"])
                    big(im, x0 + 150, y + 168, f"No. {num}", "label", 5, C["mute"])
            if TT[0] + 20 <= fi < TT[0] + 28:
                off = [6, -6, 4, -4, 3, -2, 1, 0][fi - TT[0] - 20]
                im = im.transform(im.size, Image.AFFINE, (1, 0, off, 0, 1, 0), fillcolor=C["paper"])
            if fi >= TT[0] + 30: slam(im, fi, TT[0] + 30, 0, 1640, "ALL-MERCEDES FRONT ROW", "head", 5, GREEN, center=True)
            if fi == K_END - 1: snaps["top10"] = im.copy()
        elif fi < F_END:
            k0 = K_END
            slam(im, fi, k0, 0, 560, "WHAT TO WATCH", "label", 8, GREEN, center=True)
            yb = 800
            for i, line in enumerate(facts):
                sc = 12 if i == 0 else 7
                while width(line, "head", sc) > 980: sc -= 1
                slam(im, fi, k0 + 12 + i * 18, 0, yb, line, "head", sc, GREEN if i == 0 else C["ink"], center=True)
                yb += 160 if i == 0 else 110
            if fi == F_END - 1: snaps["facts"] = im.copy()
        elif fi < Z_END:
            k0 = F_END
            slam(im, fi, k0, 0, 520, "LIGHTS OUT", "head", 10, GREEN, center=True)
            for i, (city, t, note) in enumerate(times):
                y = 680 + i * 120
                if fi < k0 + 10 + i * 8: continue
                R(d, 90, y, W - 90, y + 96, C["box"] if i else hx("#1d2a17"))
                big(im, 130, y + 66, city, "head", 5, C["ink"])
                big(im, W - 130, y + 68, t, "head", 7, GREEN if i == 0 else C["ink"], right=True)
                if note: big(im, W - 130 - width(t, "head", 7) - 24, y + 62, note, "label", 5, C["mute"], right=True)
            if fi == Z_END - 1: snaps["times"] = im.copy()
        else:
            k = fi - Z_END
            slam(im, fi, Z_END, 0, 480, "FOLLOW", "head", 16, GREEN, center=True)
            slam(im, fi, Z_END + 14, 0, 620, "THE PIXEL", "head", 11, C["ink"], center=True)
            slam(im, fi, Z_END + 22, 0, 740, "PADDOCK", "head", 11, C["ink"], center=True)
            if k >= 32:
                im.paste(LOGO, ((W - 360) // 2, 800))
                s_ = "@THE.PIXEL.PADDOCK"; big(im, (W - width(s_, "labelb", 6)) // 2, 1230, s_, "labelb", 6, C["mute"])
            slam(im, fi, Z_END + 50, 0, 1340, "RESULTS REEL", "head", 6, C["ink"], center=True)
            slam(im, fi, Z_END + 58, 0, 1410, "AFTER THE FLAG.", "head", 6, GREEN, center=True)
            if fi == total - 1: snaps["outro"] = im.copy()
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    keys = [k for k in ("intro", "grid", "top10", "facts", "times", "outro") if k in snaps]
    sh = Image.new("RGB", (540 * len(keys), 960))
    for i, nm in enumerate(keys): sh.paste(snaps[nm].resize((540, 960)), (i * 540, 0))
    sh.save(f"{OUT}/{out_name}_sheet.png"); print("frames", total, "sec", round(total / FPS, 1))

if __name__ == "__main__":
    # Qatar GP 2026: FIA Doc 39 Provisional Starting Grid (28.11. 23:35) + The Race grid article (Camara -3, Perez -5)
    G = [("RUS","Mercedes",63),("ANT","Mercedes",12),("NOR","McLaren",1),("PIA","McLaren",81),("HAD","Red Bull",6),("VER","Red Bull",3),
         ("LEC","Ferrari",16),("LIN","Racing Bulls",41),("HAM","Ferrari",44),("LAW","Racing Bulls",30),("BEA","Haas",87),("GAS","Alpine",10),
         ("BOR","Audi",5),("COL","Alpine",43),("HUL","Audi",27),("SAI","Williams",55),("ALB","Williams",23),("CAM","Haas",51),
         ("ALO","Aston Martin",14),("STR","Aston Martin",18),("BOT","Cadillac",77),("PER","Cadillac",11)]
    make(G, "2026-11-29_grid", "QATAR",
         facts=["MERCEDES ROW 1", "27-LAP LIMIT PER SET", "AT LEAST TWO STOPS", "57 LAPS UNDER LIGHTS"],
         times=[("DOHA", "19:00", ""), ("UTC", "16:00", ""), ("LONDON", "16:00", ""), ("NEW YORK", "11:00", ""), ("LOS ANGELES", "08:00", ""), ("SAO PAULO", "13:00", ""), ("TOKYO", "01:00", "MON")],
         pens={"CAM": "-3", "PER": "-5"})
