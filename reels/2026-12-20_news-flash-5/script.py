import os, sys, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "post_newsflash5.py")).read()
exec(src.split("def ch_fer")[0])          # setup: fonts, colours, STORIES, HEAD, tx, r, hx ...
exec(src[src.index("def tabs_at"):src.index("def footer_at")])
from pp import para
# NEWS FLASH No. 5 – REEL with charts that build up (Marius 19.12.: "reel bauen mit sich aufbauenden grafiken")
# Same facts/sources as post_newsflash5.py. 1080x1920, 30 fps.
RW, RH, FPS = 1080, 1920, 30
OUTDIR = os.path.join(HERE, "..", "..", "reels", "2026-12-20_news-flash-5"); os.makedirs(OUTDIR, exist_ok=True)

def cl(x): return max(0.0, min(1.0, x))
def seg(p, a, b): return cl((p - a) / (b - a))
def ease(x): return 1 - (1 - x) ** 3

# ---------- animated charts (p = 0..1)
def ch_mcl(p):
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "GIANPIERO LAMBIASE", INK); tx(d, 6, 12, "BY SEASON SINCE 2015", MUT)
    X = lambda yr: 46 + (yr - 2015) * 9
    H1, H2, END = X(2027), X(2027) + 21, 194
    g = seg(p, 0, .12)
    for yr in range(2015, 2027):
        if (yr - 2015) / 12 <= g:
            r(d, X(yr), 31, X(yr), 82, BOXC)
            if yr % 3 == 0: tx(d, X(yr) + 1, 24, str(yr), MUT)
    if g >= 1: r(d, H1, 31, H1, 82, BOXC); r(d, END, 31, END, 82, BOXC); tx(d, H1 + 12, 24, "2027", GREEN)
    rows = [("RED BULL", X(2015) + 1, H1 - 1, RBR, "2015-2026", .12, .40),
            ("ENG. VER", X(2016) + 1, H1 - 1, hx("#5b8fe0"), "4 TITLES", .30, .55),
            ("LEAVE", H1 + 1, H2 - 1, MUT, "JAN", .55, .65),
            ("MCLAREN", H2 + 1, END - 1, MCL, "JUL", .65, .75)]
    for k, (nm, a, b_, c, lab, t0, t1) in enumerate(rows):
        q = ease(seg(p, t0, t1)); y = 34 + k*12
        if q <= 0: continue
        tx(d, 6, y + 3, nm, INK)
        e = a + int((b_ - a) * q); r(d, a, y, max(a, e), y + 9, c)
        if q >= 1: tx(d, a + (4 if len(lab) > 3 else 3), y + 3, lab, BG)
    if p > .80: tx(d, 6, 96, "4 TITLES WITH VERSTAPPEN, 2021-24", MUT)
    if p > .85: tx(d, 6, 106, "GARDENING LEAVE UNTIL 30 JUNE", MUT)
    if p > .92: tx(d, 6, 128, "1 JULY 2027: CHIEF RACING OFFICER", GREEN)
    return im

def ch_fer(p):
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "MATTEO TOGNINALLI", INK); tx(d, 6, 12, "20+ YEARS AT FERRARI", MUT)
    X = lambda yr: 10 + (yr - 2016) * 16
    g = seg(p, 0, .12)
    for yr in range(2016, 2027):
        if (yr - 2016) / 10 <= g: tx(d, X(yr) + 4, 24, str(yr)[2:], MUT); r(d, X(yr), 31, X(yr), 52, BOXC)
    q = ease(seg(p, .12, .45))
    if q > 0:
        r(d, X(2016) + 1, 36, X(2016) + 1 + int((X(2027) - 3 - X(2016)) * q), 50, FER)
        n = 1 + int(q * 10.999)
        if q >= 1: tx(d, X(2016) + 5, 41, "HEAD OF TRACK ENGINEERING, 11 SEASONS", BG)
        else: tx(d, X(2016) + 5, 41, f"{n} SEASON" + ("" if n == 1 else "S"), BG)
    if p > .50: tx(d, 6, 64, "TWO SENIOR EXITS IN FIVE DAYS", INK)
    for k, (dt, nm) in enumerate([("14 DEC", "VASSEUR"), ("18 DEC", "TOGNINALLI")]):
        q = ease(seg(p, .55 + k*.12, .65 + k*.12))
        if q <= 0: continue
        x = 6 + k*96; hgt = int(30 * q)
        r(d, x, 74 + 30 - hgt, x + 90, 104, BOXC); r(d, x, 74 + 30 - hgt, x + 2, 104, FER)
        if q >= 1: tx(d, x + 8, 80, dt, MUT); tx(d, x + 8, 90, nm + " OUT", INK)
    if p > .85: r(d, 6, 118, 194, 119, BOXC)
    if p > .90: tx(d, 6, 128, "NEXT UP: SF-27 LAUNCH, 17 FEB 2027", GREEN)
    return im

def ch_cad(p):
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "GM ENGINE PLANT, CONCORD NC", INK); tx(d, 6, 12, "WHAT IS INSIDE", MUT)
    rows = [("ENGINE DYNO CELLS", 9), ("COMPONENT TEST CELLS", 6), ("BATTERY TEST LAB", 1), ("MACHINE SHOP", 1)]
    total = 17; i_all = 0
    for k, (lab, n) in enumerate(rows):
        y = 26 + k*26; shown = 0
        for i in range(n):
            t0 = .05 + i_all / total * .75; i_all += 1
            q = seg(p, t0, t0 + .04)
            if q <= 0: continue
            if k == 0 or shown == 0: pass
            sz = int(12 * ease(q)); cx, cy = 6 + i*16 + 6, y + 14
            r(d, cx - sz//2, cy - sz//2, cx - sz//2 + sz, cy - sz//2 + sz, CAD); shown += 1
        if shown: tx(d, 6, y, lab, MUT); tx(d, 6 + shown*16 + 4, y + 12, str(shown), INK)
    if p > .88: tx(d, 6, 134, "BUILDS THE WORKS V8 FOR 2030", GREEN)
    return im

CHA = {"mcl": ch_mcl, "fer": ch_fer, "cad": ch_cad}
BIG = {"mcl": "1 JULY 2027", "fer": "11 SEASONS", "cad": "9 DYNO CELLS"}
BIGSUB = {"mcl": "MCLAREN CHIEF RACING OFFICER", "fer": "AS FERRARI'S HEAD OF TRACK ENGINEERING", "cad": "FOR CADILLAC'S OWN 2030 V8"}
ORDER = ["mcl", "fer", "cad"]

# ---------- static layers
def rbase(seed=1):
    im = Image.new("RGB", (RW, RH), C["paper"]); d = ImageDraw.Draw(im); rr = random.Random(seed)
    for _ in range(2100):
        x, y = rr.randrange(0, RW, G), rr.randrange(0, RH, G); R(d, x, y, x + G, y + G, C["speck"])
    R(d, 40, RH - 150, RW - 40, RH - 145, C["ink"]); flag(d, 40, RH - 125)
    text(im, 85, RH - 100, "THE PIXEL PADDOCK", "label", C["ink"])
    text(im, 85 + tlen("label", "THE PIXEL PADDOCK") + 30, RH - 100, DATE, "label", C["mute"])
    return im
BASE = rbase()

def story_layer(k):
    key = ORDER[k]; im = BASE.copy(); d = ImageDraw.Draw(im)
    tabs_at(im, d, ORDER, k, 220, w=RW)
    text(im, 40, 340, "NEWS FLASH NO. 5", "labelb", C["red"])
    return im
LAYERS = [story_layer(k) for k in range(3)]

def headline_img(key):
    im = Image.new("RGB", (RW, 340), C["paper"]); y = headline(im, HEAD[key], top=40)
    return im.crop((0, 0, RW, y + 10))
HEADS = {k: headline_img(k) for k in ORDER}

def big_img(key):
    im = Image.new("RGB", (RW, 200), C["paper"])
    text(im, 40, 70, BIG[key], "head", GREEN)
    text(im, 40, 140, BIGSUB[key], "labelb", C["ink"])
    return im

# ---------- timeline
INTRO, STORY, OUTRO = 1.6, 6.0, 2.2
def frame(t):
    if t < INTRO:
        im = BASE.copy(); d = ImageDraw.Draw(im); q = ease(seg(t, 0, .5))
        text(im, 40, 720, "NEWS FLASH", "head", C["ink"])
        text(im, 40, 820, "NO. 5", "head", C["red"])
        R(d, 40, 870, 41 + int(999 * q), 880, C["red"])
        if t > .7: text(im, 40, 960, "3 STORIES, 3 CHARTS", "labelb", GREEN)
        for i, key in enumerate(ORDER):
            if t > .9 + i*.15: text(im, 40, 1040 + i*60, f"{i+1} {STORIES[key]['tab']}", "labelb", C["ink"])
        return im
    t -= INTRO
    if t < 3 * STORY:
        k = int(t // STORY); lt = t - k*STORY; key = ORDER[k]
        im = LAYERS[k].copy(); d = ImageDraw.Draw(im)
        h = HEADS[key]; q = ease(seg(lt, 0, .4))
        im.paste(h, (int(-RW * (1 - q)), 360))
        p = seg(lt, .5, 4.2)
        yb = framed(im, CHA[key](p), 40, 360 + h.height + 40)
        if lt > 4.3:
            im.paste(big_img(key), (0, yb + 40))
        nxt = f"NEXT: {STORIES[ORDER[k+1]]['teaser']}  >>>" if k < 2 else "THAT'S ALL 3"
        if lt > 4.8: text(im, 40, RH - 240, nxt, "labelb", C["red"])
        return im
    t -= 3 * STORY
    im = BASE.copy(); d = ImageDraw.Draw(im); q = ease(seg(t, 0, .4))
    text(im, 40, 760, "FOLLOW", "head", C["ink"]); text(im, 40, 860, "FOR MORE", "head", C["ink"])
    R(d, 40, 910, 41 + int(999 * q), 920, GREEN)
    text(im, 40, 1000, "@THE.PIXEL.PADDOCK", "labelb", GREEN)
    return im

if __name__ == "__main__":
    total = INTRO + 3 * STORY + OUTRO; n = int(total * FPS)
    if len(sys.argv) > 1:   # stills: python3 reel_newsflash5.py 2.5 6 ...
        for s in sys.argv[1:]: frame(float(s)).save(f"/tmp/rf_{s}.png")
        sys.exit()
    out = os.path.join(OUTDIR, "reel.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-",
                           "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n): ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    frame(INTRO + 5.5).save(os.path.join(OUTDIR, "cover.png")); print("reel done", n, "frames")
