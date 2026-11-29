"""Starting-grid reel v3 (Marius 29.11.26): one continuous top-down camera flight over the whole grid,
from the back row to pole, ~8 cars (4 rows) in view, pixel cars in team colours in their grid boxes.
Then 'what to watch', race-start times, outro. Same look/sound family as reel_v4."""
import os, sys, subprocess, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from pp import C
from post_usgp import GREEN
from reel_results import big, width, R, TEAM, hx, W, H, FPS, OUT
from reel_v3 import BG, slam, LOGO
from reel_v4 import track_pts, draw_track, tone, noise, mix, write_wav, NOTE, SR
from reel_grid import RED

# top-down car, 15x21 cells: b body, a accent band/nose, w wings, s detail dots, T tyres, c cockpit, h helmet
CAR = [".wwwwwwwwwwwww.",
       ".......a.......",
       ".TT....b....TT.",
       ".TT...bbb...TT.",
       ".TTbbbbbbbbbTT.",
       ".TT...bbb...TT.",
       "......bab......",
       ".....bbbbb.....",
       ".....bchcb.....",
       ".....bcccb.....",
       "....bbbbbbb....",
       "...baaaaaaab...",
       "...bbsbbbsbb...",
       "...bbbbbbbbb...",
       "....bbbabbb....",
       "TTT..bbabb..TTT",
       "TTT..bbbbb..TTT",
       "TTT.bbbbbbb.TTT",
       "TTT...bbb...TTT",
       "...wwwwwwwww...",
       "...w.......w..."]
# plain-colour team schemes (body, accent, wings, detail) - no logos
LIVERY = {"Mercedes": ("#c2c8cc", "#27f4d2", "#16181b", "#27f4d2"), "Ferrari": ("#dc0000", "#f2f2f2", "#1a1a1a", "#ffd400"),
          "Red Bull": ("#22306a", "#e8233f", "#e8233f", "#ffcc00"), "Racing Bulls": ("#f2f2f2", "#2e5bff", "#2e5bff", "#e8233f"),
          "McLaren": ("#ff8000", "#1a1a1a", "#1a1a1a", "#00b2ff"), "Haas": ("#f2f2f2", "#1a1a1a", "#e10600", "#e10600"),
          "Audi": ("#a3a8ac", "#1a1a1a", "#1a1a1a", "#e5003a"), "Alpine": ("#1f4fd6", "#ff87bc", "#ff87bc", "#f2f2f2"),
          "Williams": ("#1868db", "#0b1e46", "#0b1e46", "#f2f2f2"), "Aston Martin": ("#229971", "#cedc00", "#0b3d35", "#cedc00"),
          "Cadillac": ("#262626", "#e8e8e8", "#e8e8e8", "#c9a96e")}
def car_sprite(team, sc=8):
    b, a, w, s_ = (hx(x) for x in LIVERY[team])
    pal = {"b": b, "a": a, "w": w, "s": s_, "T": (92, 86, 76), "c": (20, 18, 16), "h": C["ink"]}
    cw, ch = len(CAR[0]), len(CAR)
    im = Image.new("RGBA", (cw + 2, ch + 2), (0, 0, 0, 0))
    for y, row in enumerate(CAR):
        for x, k in enumerate(row):
            if k in pal: im.putpixel((x + 1, y + 1), pal[k] + (255,))
    ol = (120, 112, 100, 255); src = im.copy()      # 1-cell outline so dark liveries stand out on asphalt
    for y in range(ch + 2):
        for x in range(cw + 2):
            if src.getpixel((x, y))[3] == 0 and any(0 <= x + dx < cw + 2 and 0 <= y + dy < ch + 2 and src.getpixel((x + dx, y + dy))[3]
                                                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                im.putpixel((x, y), ol)
    return im.resize((im.width * sc, im.height * sc), Image.NEAREST)

VY0, VY1 = 430, 1600            # viewport on screen
PITCH = 290                     # row pitch in world px (4 rows ≈ 8 cars visible)
ASPH, ASPH2 = hx("#1b1916"), hx("#201d19")

def world(grid, pens, front_label="START"):
    n = len(grid); rows = (n + 1) // 2
    top_pad, bot_pad = 330, 260
    WH = top_pad + rows * PITCH + PITCH // 2 + bot_pad
    im = Image.new("RGB", (W, WH), ASPH); d = ImageDraw.Draw(im); r = random.Random(7)
    for _ in range(WH * 3):                                    # asphalt grain
        x, y = r.randrange(0, W, 5), r.randrange(0, WH, 5); R(d, x, y, x + 5, y + 5, ASPH2)
    R(d, 30, 0, 36, WH, C["rule"]); R(d, W - 36, 0, W - 30, WH, C["rule"])   # subtle track edges
    # start line (chequered) above pole
    sy = top_pad - 150
    for x in range(40, W - 40, 30):
        for k in range(2):
            if ((x // 30) + k) % 2: R(d, x, sy + k * 30, x + 30, sy + k * 30 + 30, C["ink"])
    big(im, W // 2 - width(front_label, "head", 6) // 2, sy - 40, front_label, "head", 6, C["mute"])
    slots = {}
    for i, (code, team, num) in enumerate(grid):
        col = i % 2; row = i // 2
        cx = 230 if col == 0 else 660
        y = top_pad + row * PITCH + (0 if col == 0 else PITCH // 2)
        slots[i] = (cx, y)
        # grid box: white bracket (top line + two short sides)
        R(d, cx - 95, y, cx + 95, y + 8, C["ink"]); R(d, cx - 95, y, cx - 87, y + 50, C["ink"]); R(d, cx + 87, y, cx + 95, y + 50, C["ink"])
        spr = car_sprite(team, 8); im.paste(spr, (cx - spr.width // 2, y + 14), spr)
        # label to the right of the car
        lx = cx + 80
        big(im, lx, y + 90, f"P{i + 1}", "head", 5, GREEN if i == 0 else C["mute"])
        big(im, lx, y + 160, code, "head", 8, GREEN if i == 0 else C["ink"])
        if code in pens: big(im, lx, y + 200, f"{pens[code]} PEN", "labelb", 5, RED)
        else: big(im, lx, y + 200, f"No. {num}", "label", 5, C["mute"])
    return im, slots, WH

def ease(u): return u * u * (3 - 2 * u)

def make(grid, out_name, gp, facts, times, pens=None, pole_line="ALL-MERCEDES FRONT ROW", cover_frame=80, year=2026):
    pens = pens or {}
    WIM, slots, WH = world(grid, pens)
    VH = VY1 - VY0
    cam_start = WH - VH                     # show the back of the grid
    cam_end = slots[0][1] - 260             # pole + start line near the top of the view
    TP = track_pts(gp)
    INTRO = 110; F0 = INTRO; HOLD0 = 30; FLY = 420; F_END_FLY = F0 + HOLD0 + FLY; POLE_HOLD = 95
    K_END = F_END_FLY + POLE_HOLD; F_END = K_END + 120; Z_END = F_END + 125; total = Z_END + 120
    SB = 16
    while width("STARTING", "head", SB) > 1000: SB -= 1
    # sound: intro jingle, soft row ticks during the flight, pole chord
    buf = np.zeros(int(SR * total / FPS) + SR)
    for t0 in (0, 14, 32, 54): mix(buf, noise(0.10, 0.18) + tone(110, 0.10, 0.15), t0 / FPS)
    mel = [("C5", 0, .12), ("E5", 7, .12), ("G5", 14, .12), ("C6", 21, .25), ("G5", 32, .12), ("A5", 39, .12), ("C6", 46, .12), ("E5", 54, .16), ("G5", 61, .16), ("C6", 68, .5)]
    for nm, f0, du in mel: mix(buf, tone(NOTE[nm], du, 0.11, decay=4), f0 / FPS)
    scale = ["C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6"]
    def cam_at(fi):
        u = min(1, max(0, (fi - F0 - HOLD0) / FLY)); return cam_start + (cam_end - cam_start) * ease(u)
    rows = (len(grid) + 1) // 2; passed = set()
    for fi in range(F0, F_END_FLY + 1):
        c = cam_at(fi)
        for r_ in range(rows):
            y = slots[r_ * 2][1]
            if r_ not in passed and c + VH * 0.45 <= y:
                passed.add(r_); mix(buf, tone(NOTE[scale[max(0, min(10, rows - 1 - r_))]], 0.10, 0.12), fi / FPS)
    for f in ("C5", "E5", "G5", "C6"): mix(buf, tone(NOTE[f], 0.8, 0.12, decay=3), F_END_FLY / FPS)
    mix(buf, noise(0.25, 0.2, 12), (F_END_FLY + 4) / FPS)
    for t0 in (K_END, F_END): mix(buf, tone(NOTE["A5"], 0.15, 0.15), t0 / FPS); mix(buf, tone(NOTE["E5"], 0.2, 0.12), (t0 + 5) / FPS)
    for k, f in enumerate(("C5", "E5", "G5")): mix(buf, tone(NOTE[f], 0.15, 0.15), (Z_END + k * 8) / FPS)
    wav = f"{OUT}/{out_name}.wav"; write_wav(buf * 0.9, wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", f"{OUT}/{out_name}.mp4"], stdin=subprocess.PIPE)
    snaps = {}
    for fi in range(total):
        im = BG.copy(); d = ImageDraw.Draw(im)
        if fi < INTRO:
            slam(im, fi, 0, 0, 520, f"F1 {gp} {year}", "head", 7, C["ink"], center=True)
            slam(im, fi, 14, 0, 760, "STARTING", "head", SB, GREEN, center=True)
            slam(im, fi, 30, 0, 960, "GRID", "head", SB, GREEN, center=True)
            slam(im, fi, 54, 0, 1100, f"LIGHTS OUT {times[1][1]} UTC", "head", 6, C["mute"], center=True)
            draw_track(im, TP, min(1, max(0, fi / 70)))
            if fi == cover_frame: snaps["intro"] = im.copy(); im.save(f"{OUT}/{out_name}_cover.png")
        elif fi < K_END:
            c = int(round(cam_at(fi) / 5) * 5)       # snap to pixel grid
            view = WIM.crop((0, c, W, c + VH)); im.paste(view, (0, VY0))
            # pole flash once the camera has arrived
            if fi >= F_END_FLY:
                k = fi - F_END_FLY; cx, y = slots[0]; sy = VY0 + (y - c)
                if (k // 8) % 2 == 0 or k > 40:
                    for t in range(3): d.rectangle([cx - 110 - t * 5, sy - 16 - t * 5, cx + 300 + t * 5, sy + 225 + t * 5], outline=GREEN)
                if k > 24: slam(im, fi, F_END_FLY + 24, 0, VY1 + 150, pole_line, "head", 5, GREEN, center=True)
            if F_END_FLY + 4 <= fi < F_END_FLY + 12:
                off = [6, -6, 4, -4, 3, -2, 1, 0][fi - F_END_FLY - 4]
                im = im.transform(im.size, Image.AFFINE, (1, 0, off, 0, 1, 0), fillcolor=C["paper"])
            d = ImageDraw.Draw(im)
            R(d, 0, 0, W, VY0, C["paper"]); im.paste(BG.crop((0, 0, W, VY0)), (0, 0))       # header band
            big(im, 40, 300, f"F1 {gp}" if len(gp) <= 8 else gp, "head", 9 if len(gp) <= 8 else 7, C["ink"])
            big(im, W - 40, 300, "GRID", "head", 9, GREEN, right=True)
            big(im, 40, 370, "STARTING GRID · BACK TO FRONT", "label", 6, C["mute"])
            R(d, 40, 400, W - 40, 410, C["ink"])
            R(d, 0, VY1, W, VY1 + 10, C["ink"])
            if pens and fi < F_END_FLY: big(im, 40, VY1 + 80, "PEN = GRID PENALTY (PLACES DROPPED)", "label", 5, RED)
            if fi == F0 + HOLD0 + FLY // 2: snaps["fly"] = im.copy()
            if fi == K_END - 1: snaps["pole"] = im.copy()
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
    keys = [k for k in ("intro", "fly", "pole", "facts", "times", "outro") if k in snaps]
    sh = Image.new("RGB", (540 * len(keys), 960))
    for i, nm in enumerate(keys): sh.paste(snaps[nm].resize((540, 960)), (i * 540, 0))
    sh.save(f"{OUT}/{out_name}_sheet.png"); print("frames", total, "sec", round(total / FPS, 1))

if __name__ == "__main__":
    # Qatar GP 2026: FIA Doc 39 Provisional Starting Grid + The Race (Camara -3, Perez -5)
    G = [("RUS","Mercedes",63),("ANT","Mercedes",12),("NOR","McLaren",1),("PIA","McLaren",81),("HAD","Red Bull",6),("VER","Red Bull",3),
         ("LEC","Ferrari",16),("LIN","Racing Bulls",41),("HAM","Ferrari",44),("LAW","Racing Bulls",30),("BEA","Haas",87),("GAS","Alpine",10),
         ("BOR","Audi",5),("COL","Alpine",43),("HUL","Audi",27),("SAI","Williams",55),("ALB","Williams",23),("CAM","Haas",51),
         ("ALO","Aston Martin",14),("STR","Aston Martin",18),("BOT","Cadillac",77),("PER","Cadillac",11)]
    make(G, "2026-11-29_gridfly", "QATAR",
         facts=["MERCEDES ROW 1", "27-LAP LIMIT PER SET", "AT LEAST TWO STOPS", "57 LAPS UNDER LIGHTS"],
         times=[("DOHA", "19:00", ""), ("UTC", "16:00", ""), ("LONDON", "16:00", ""), ("NEW YORK", "11:00", ""), ("LOS ANGELES", "08:00", ""), ("SAO PAULO", "13:00", ""), ("TOKYO", "01:00", "MON")],
         pens={"CAM": "-3", "PER": "-5"})
