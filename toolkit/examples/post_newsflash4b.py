import os, sys, random, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_flash4b"').replace('DATE = "07.11.26"','DATE = "09.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "NEWS FLASH 04"'))
from pp2 import SECT, flag
# NEWS FLASH No. 4 (refresh 09.12.) – No. 4 from 07.12. was never posted; Marius 09.12.: "newsflash vorschlagen"
# Sources (2+ each, checked 09.12.26):
#  Abu Dhabi test 08.12.: Hadjar fastest 1:24.870, Norris P2 >0.5 s back, Vesti P3 best rookie, on 2027 tyres – F1.com + Motorsport + RACER
#  McLaren junior programme 2027: The Race + Motorsport 08.12. (younger drivers lower down ladder; Ella Hakkinen F1 Academy 2027 – also F1.com)
#  Krack leaves Aston Martin: The Race + Motorsport + F1.com 07.12.
ASTON, RBR, MCL = hx("#229971"), hx("#3671c6"), hx("#ff8000")
STORIES = {
 "tst": dict(col=RBR, tab="TEST", teaser="HADJAR TOPS THE TEST",
             cards=[("P1", "HADJAR FASTEST: 1:24.870", "RED BULL, YAS MARINA", "POST-SEASON TEST, 8 DECEMBER"),
                    ("P2", "NORRIS OVER HALF A SEC BACK", "VESTI P3, FASTEST ROOKIE", "RUNNING ON 2027 PIRELLIS")]),
 "mcl": dict(col=MCL, tab="MCLAREN", teaser="MCLAREN ACADEMY RESET",
             cards=[("NEW", "NEW JUNIOR LINE-UP", "FOCUS ON YOUNGER DRIVERS", "LOWER DOWN THE LADDER"),
                    ("F1A", "ELLA HAKKINEN SIGNED", "DAUGHTER OF MIKA HAKKINEN", "F1 ACADEMY DEBUT IN 2027")]),
 "ast": dict(col=ASTON, tab="ASTON", teaser="KRACK LEAVES ASTON",
             cards=[("2022", "TEAM PRINCIPAL FROM 2022", "8 ALONSO PODIUMS IN 2023", "THEN CHIEF TRACKSIDE OFFICER"),
                    ("OUT", "KRACK LEAVES THE TEAM", "CONFIRMED 7 DECEMBER", "AFTER MORE THAN FIVE YEARS")]),
}
HEAD = {"tst": "HADJAR SETS THE PACE IN THE LAST TEST OF 2026", "mcl": "MCLAREN REBUILDS ITS JUNIOR PROGRAMME FOR 2027", "ast": "MIKE KRACK LEAVES ASTON MARTIN"}

def px(s, col, k):
    t = Image.new("RGB", (len(s)*4+1, 7), BG); tx(ImageDraw.Draw(t), 0, 1, s, col)
    return t.resize((t.width*k, t.height*k), Image.NEAREST)

def card(d, im, y, c, stat, h1, h2, ctx):
    r(d, 6, y, 194, y+56, BOXC); r(d, 6, y, 8, y+56, c)
    sc = px(stat, c, 2); m = Image.eval(sc.convert("L"), lambda v: 255 if v > 30 else 0)
    im.paste(sc, (12 + max(0, (34-sc.width)//2), y+21), m)
    tx(d, 50, y+12, h1, INK); tx(d, 50, y+23, h2, INK); tx(d, 50, y+39, ctx, MUT)

def scene(key, ncards=2):
    st = STORIES[key]; im = Image.new("RGB", (200, 136), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, f"NEWS FLASH 04: {st['tab']}", MUT)
    for k, cd in enumerate(st["cards"][:ncards]): card(d, im, 16+k*62, st["col"], *cd)
    return im

def tabs_at(im, d, order, k, y0, w=W):
    tw = (w - 80 - 2*12) // 3
    for i, key in enumerate(order):
        lab = f"{i+1} {STORIES[key]['tab']}"
        x0 = 40 + i*(tw + 12); x1 = x0 + tw; on = (i == k)
        if on: R(d, x0, y0, x1, y0 + 52, SECT[i])
        else:
            R(d, x0, y0, x1, y0 + 52, C["rule"]); R(d, x0+5, y0+5, x1-5, y0+47, C["paper"])
        lw = tlen("labelb" if on else "label", lab)
        text(im, x0 + (tw - lw)//2, y0 + 40, lab, "labelb" if on else "label", C["paper"] if on else C["mute"])

def base(h, seed):
    im = Image.new("RGB", (W, h), C["paper"]); d = ImageDraw.Draw(im); rr = random.Random(seed)
    for _ in range(int(1500*h/1350)):
        x, y = rr.randrange(0, W, G), rr.randrange(0, h, G); R(d, x, y, x + G, y + G, C["speck"])
    return im, d

def footer_at(im, d, h, txt):
    R(d, 40, h - 90, W - 40, h - 85, C["ink"]); flag(d, 40, h - 65)
    text(im, 85, h - 40, "THE PIXEL PADDOCK", "label", C["ink"])
    text(im, 85 + tlen("label", "THE PIXEL PADDOCK") + 30, h - 40, DATE, "label", C["mute"])
    text(im, W - 40 - tlen("label", txt), h - 40, txt, "label", GREEN)

def slide(order, i, name):
    key = order[i]; im, d = base(H, i)
    tabs_at(im, d, order, i, 40)
    text(im, 40, 150, "NEWS FLASH NO. 4", "labelb", C["red"])
    y = headline(im, HEAD[key], top=200)
    yb = framed(im, scene(key), 40, y + 80)
    nxt = f"NEXT: {STORIES[order[i+1]]['teaser']}  >>>" if i < 2 else "THAT'S ALL 3. FOLLOW FOR MORE"
    text(im, 40, yb + 75, nxt, "labelb", C["red"])
    footer_at(im, d, H, "SWIPE >>>" if i < 2 else "FOLLOW"); im.save(f"{OUT}/{name}.png")

V = {"1": ["tst", "mcl", "ast"], "2": ["mcl", "tst", "ast"], "3": ["ast", "tst", "mcl"]}
for v, order in V.items():
    for i in range(3): slide(order, i, f"{v}_{i+1}")
names = [f"{v}_{i}" for v in "123" for i in "123"]
sh = Image.new("RGB", (3*550+10, 3*685+10), (60, 60, 60))
for k, n in enumerate(names): sh.paste(Image.open(f"{OUT}/{n}.png").resize((540, 675)), (10+(k%3)*550, 10+(k//3)*685))
sh.save(f"{OUT}/sheet.png"); print("carousel done")

# ---------- REEL (1080x1920, 30 fps) ----------
RH, FPS = 1920, 30
def reel(order, out="flash4b_reel"):
    fr = os.path.join(OUT, "frames"); shutil.rmtree(fr, ignore_errors=True); os.makedirs(fr)
    n = [0]
    def emit(im, k):
        for _ in range(k): im.save(f"{fr}/{n[0]:05d}.png"); n[0] += 1
    # intro 1.6 s
    im, d = base(RH, 99)
    paste = lambda s, col, k, x, y: im.paste(px(s, col, k), (x, y), Image.eval(px(s, col, k).convert("L"), lambda v: 255 if v > 30 else 0))
    paste("NEWS", GREEN, 22, 40, 560); paste("FLASH", GREEN, 22, 40, 760); paste("NO. 4", INK, 22, 40, 960)
    text(im, 40, 1260, "THREE CONFIRMED STORIES", "labelb", C["ink"]); text(im, 40, 1310, "BEFORE THE WINTER BREAK", "label", C["mute"])
    footer_at(im, d, RH, ""); emit(im, 48)
    for i, key in enumerate(order):
        for step, (nc, hold) in enumerate(((0, 18), (1, 45), (2, 105))):
            im, d = base(RH, i)
            tabs_at(im, d, order, i, 330)
            text(im, 40, 470, "NEWS FLASH NO. 4", "labelb", C["red"])
            y = headline(im, HEAD[key], top=530)
            framed(im, scene(key, nc), 40, max(y + 110, 760))
            footer_at(im, d, RH, f"{i+1} / 3")
            emit(im, hold)
    # outro
    im, d = base(RH, 7)
    paste("FOLLOW", GREEN, 18, 40, 700); paste("FOR MORE", INK, 18, 40, 860)
    text(im, 40, 1100, "@THE.PIXEL.PADDOCK", "labelb", C["ink"])
    footer_at(im, d, RH, ""); emit(im, 60)
    mp4 = os.path.join(OUT, f"{out}.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", f"{fr}/%05d.png", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", mp4], check=True)
    Image.open(f"{fr}/{20:05d}.png").save(os.path.join(OUT, f"{out}_cover.png"))
    sheet = Image.new("RGB", (6*270, 480), (60, 60, 60))
    for j, f in enumerate((30, 70, 140, 230, 400, n[0]-10)): sheet.paste(Image.open(f"{fr}/{min(f, n[0]-1):05d}.png").resize((270, 480)), (j*270, 0))
    sheet.save(os.path.join(OUT, f"{out}_sheet.png")); print("reel done", n[0]/FPS, "s")

if __name__ == "__main__":
    reel(V[sys.argv[1]] if len(sys.argv) > 1 else V["1"])
