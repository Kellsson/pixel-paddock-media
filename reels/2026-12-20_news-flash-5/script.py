import os, sys, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "post_newsflash5.py")).read()
exec(src.split("def ch_fer")[0])          # setup: fonts, colours, STORIES, tx, r, hx ...
import pp
from pp import wrap, cap, snap
# NEWS FLASH No. 5 – REEL v2 (Marius 19.12.: less text, more time to read, bigger fonts,
#  only headline + graphic; title slide = "F1 NEWS FLASH" + date). Same facts/sources as post_newsflash5.py.
RW, RH, FPS = 1080, 1920, 30
pp.FONTS["headxl"] = (pp.FONTS["head"][0], 8, 7)
OUTDIR = os.path.join(HERE, "..", "..", "reels", "2026-12-20_news-flash-5"); os.makedirs(OUTDIR, exist_ok=True)
ORDER = ["mcl", "fer", "cad"]
RHEAD = {"mcl": "LAMBIASE|TO MCLAREN|ON 1 JULY", "fer": "ANOTHER EXIT|AT FERRARI", "cad": "CADILLAC OPENS|ITS F1 ENGINE|FACTORY"}
CW, CH_ = 140, 112; SC = 7                 # chart canvas, scaled x7 -> 980 px wide

def cl(x): return max(0.0, min(1.0, x))
def seg(p, a, b): return cl((p - a) / (b - a))
def ease(x): return 1 - (1 - x) ** 3
def rtx(d, xr, y, s, c, sc=1): tx(d, xr - len(s)*4*sc + sc, y, s, c, sc)

def ch_mcl(p):
    im = Image.new("RGB", (CW, CH_), BG); d = ImageDraw.Draw(im)
    X = lambda yr: 6 + (yr - 2015) * 8          # 2015-2026
    H1, H2, END = X(2027), X(2027) + 16, 134    # 2027 zoomed: Jan-Jun / Jul-Dec
    g = seg(p, 0, .1)
    for yr in range(2015, 2027):
        if (yr - 2015) / 11 <= g: r(d, X(yr), 14, X(yr), 78, BOXC)
    if g > 0: tx(d, 6, 4, "2015", MUT)
    if g >= 1: r(d, H1, 14, H1, 78, BOXC); r(d, END, 14, END, 78, BOXC); tx(d, H1 + 2, 4, "2027", GREEN)
    q = ease(seg(p, .1, .45))
    if q > 0:
        r(d, X(2015) + 1, 18, X(2015) + 1 + int((H1 - 2 - X(2015)) * q), 32, RBR)
        if q >= 1: tx(d, 10, 23, "RED BULL", BG)
    q = ease(seg(p, .5, .62))
    if q > 0:
        r(d, H1 + 1, 40, H1 + 1 + int((H2 - 2 - H1) * q), 54, MUT); rtx(d, H1 - 3, 45, "LEAVE", MUT)
    q = ease(seg(p, .67, .8))
    if q > 0:
        r(d, H2 + 1, 62, H2 + 1 + int((END - 2 - H2) * q), 76, MCL); rtx(d, H2 - 3, 67, "MCLAREN", INK)
    if p > .88: tx(d, 6, 92, "1 JULY 2027", GREEN, 2)
    return im

def ch_fer(p):
    im = Image.new("RGB", (CW, CH_), BG); d = ImageDraw.Draw(im)
    if p > 0: tx(d, 6, 4, "HEAD OF TRACK ENGINEERING", MUT)
    q = ease(seg(p, .05, .45))
    if q > 0:
        r(d, 6, 14, 6 + int(128 * q), 30, FER)
        n = min(11, 1 + int(q * 11)); tx(d, 10, 20, f"{n} SEASON" + ("" if n == 1 else "S"), BG)
        tx(d, 6, 34, "2016", MUT)
        if q >= 1: rtx(d, 134, 34, "2026", MUT)
    for k, (dt, nm) in enumerate([("14 DEC", "VASSEUR"), ("18 DEC", "TOGNINALLI")]):
        q = ease(seg(p, .52 + k*.15, .62 + k*.15))
        if q <= 0: continue
        x = 6 + k*66; h = int(34 * q)
        r(d, x, 84 - h, x + 62, 84, BOXC); r(d, x, 84 - h, x + 2, 84, FER)
        if q >= 1: tx(d, x + 7, 58, dt, MUT); tx(d, x + 7, 70, nm, INK)
    if p > .9: tx(d, 6, 96, "TWO EXITS IN FIVE DAYS", GREEN)
    return im

def ch_cad(p):
    im = Image.new("RGB", (CW, CH_), BG); d = ImageDraw.Draw(im)
    rows = [("DYNO CELL", 9, 4), ("TEST CELL", 6, 34), ("BATTERY LAB", 1, 64)]
    i_all = 0
    for lab, n, y in rows:
        shown = 0
        for i in range(n):
            t0 = .03 + i_all / 16 * .72; i_all += 1
            q = seg(p, t0, t0 + .035)
            if q <= 0: continue
            sz = max(1, int(12 * ease(q))); cx, cy = 6 + i*14 + 6, y + 16
            r(d, cx - sz//2, cy - sz//2, cx - sz//2 + sz - 1, cy - sz//2 + sz - 1, CAD); shown += 1
        if shown:
            s = lab if (lab.endswith("LAB") or shown == 1) else lab + "S"
            tx(d, 6, y, f"{shown} {s}", INK)
    if p > .88: tx(d, 6, 92, "V8 FOR 2030", GREEN, 2)
    return im

CHA = {"mcl": ch_mcl, "fer": ch_fer, "cad": ch_cad}

# ---------- layers
def rbase(seed=1):
    im = Image.new("RGB", (RW, RH), C["paper"]); d = ImageDraw.Draw(im); rr = random.Random(seed)
    for _ in range(2100):
        x, y = rr.randrange(0, RW, G), rr.randrange(0, RH, G); R(d, x, y, x + G, y + G, C["speck"])
    R(d, 40, RH - 150, RW - 40, RH - 145, C["ink"]); flag(d, 40, RH - 125)
    text(im, 85, RH - 100, "THE PIXEL PADDOCK", "label", C["ink"])
    return im
BASE = rbase()

def progress(im, d, k):
    sw = (RW - 80 - 2*12) // 3
    for i in range(3):
        x0 = 40 + i*(sw + 12); R(d, x0, 290, x0 + sw, 302, SECT[k] if i == k else C["rule"])

def headline_xl(key):
    im = Image.new("RGB", (RW, 420), C["paper"]); base = snap(30 + cap("headxl")); lh = cap("headxl") + 40
    for ln in RHEAD[key].split("|"):
        text(im, 40, base, ln, "headxl", C["ink"]); base += lh
    return im.crop((0, 0, RW, base - lh + 30))
HEADS = {k: headline_xl(k) for k in ORDER}

TITLE, STORY, OUTRO = 2.0, 7.0, 1.5
def frame(t):
    if t < TITLE:
        im = BASE.copy(); d = ImageDraw.Draw(im); q = ease(seg(t, 0, .6))
        text(im, 40, 820, "F1", "headxl", C["red"])
        text(im, 40, 930, "NEWS FLASH", "headxl", C["ink"])
        R(d, 40, 975, 41 + int(999 * q), 990, C["red"])
        if t > .5: text(im, 40, 1080, "20 DECEMBER 2026", "labelb", C["mute"])
        return im
    t -= TITLE
    if t < 3 * STORY:
        k = int(t // STORY); lt = t - k*STORY; key = ORDER[k]
        im = BASE.copy(); d = ImageDraw.Draw(im); progress(im, d, k)
        h = HEADS[key]; q = ease(seg(lt, 0, .45))
        im.paste(h, (int(-RW * (1 - q)), 350))
        p = seg(lt, .9, 5.0)
        ch = CHA[key](p); framed(im, ch, 50, 350 + h.height + 60, s=SC)
        return im
    t -= 3 * STORY
    im = BASE.copy(); d = ImageDraw.Draw(im); q = ease(seg(t, 0, .4))
    text(im, 40, 880, "FOLLOW", "headxl", C["ink"])
    R(d, 40, 925, 41 + int(999 * q), 940, GREEN)
    text(im, 40, 1030, "@THE.PIXEL.PADDOCK", "labelb", GREEN)
    return im

if __name__ == "__main__":
    total = TITLE + 3 * STORY + OUTRO; n = int(total * FPS)
    if len(sys.argv) > 1:
        for s in sys.argv[1:]: frame(float(s)).save(f"/tmp/rf_{s}.png")
        sys.exit()
    out = os.path.join(OUTDIR, "reel.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-",
                           "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n): ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    frame(TITLE + 6.5).save(os.path.join(OUTDIR, "cover.png")); print("reel done", n, "frames")
