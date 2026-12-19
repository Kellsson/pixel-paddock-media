import os, sys, random, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_flash5"').replace('DATE = "07.11.26"','DATE = "20.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "NEWS FLASH 05"'))
from pp2 import SECT, flag
# NEWS FLASH No. 5 (19.12.26) – Marius OK 19.12. ("Ja gerne newsflash bauen")
# Sources (2+ each):
#  Togninalli leaves Ferrari, head of track engineering since 2016 (11 seasons), 20+ years at Ferrari – Ferrari statement via Motorsport + The Race + RACER + F1.com 18.12.
#   (join year differs: Motorsport 2003, The Race 2005 -> only "20+ YEARS")
#  Vasseur exit announced 14.12. – Motorsport + The Race + RACER; SF-27 launch 17.2.2027 Maranello – Motorsport + F1.com (Vigna)
#  GM/Cadillac engine plant Concord NC: 9 dyno cells, 6 component test cells, battery test lab, machine shop, works V8 2030 – Motorsport + The Race (+ RACER headline) 18.12.
#  Lambiase: Red Bull since 2015 (F1.com, Autosport), Verstappen engineer since 2016 (Autosport, Flashscore), 4 titles 2021-24 (Flashscore),
#   McLaren chief racing officer from 1 July 2027 after gardening leave – McLaren statement via RACER + Motorsport/Autosport + Crash 15.12.
FER, CAD, MCL, RBR = hx("#dc0000"), hx("#c8ccd2"), hx("#ff8000"), hx("#3671c6")
STORIES = {
 "fer": dict(col=FER, tab="FERRARI", teaser="FERRARI LOSES ANOTHER"),
 "cad": dict(col=CAD, tab="CADILLAC", teaser="CADILLAC'S V8 FACTORY"),
 "mcl": dict(col=MCL, tab="MCLAREN", teaser="LAMBIASE'S START DATE"),
}
HEAD = {"fer": "FERRARI LOSES ITS TRACK ENGINEERING CHIEF", "cad": "CADILLAC OPENS ITS OWN F1 ENGINE FACTORY", "mcl": "LAMBIASE STARTS AT MCLAREN ON 1 JULY"}
SHC = 146

def ch_fer():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "MATTEO TOGNINALLI", INK); tx(d, 6, 12, "20+ YEARS AT FERRARI", MUT)
    X = lambda yr: 10 + (yr - 2016) * 16
    for yr in range(2016, 2027):
        tx(d, X(yr) + 4, 24, str(yr)[2:], MUT); r(d, X(yr), 31, X(yr), 52, BOXC)
    r(d, X(2016) + 1, 36, X(2027) - 2, 50, FER); tx(d, X(2016) + 5, 41, "HEAD OF TRACK ENGINEERING, 11 SEASONS", BG)
    tx(d, 6, 64, "TWO SENIOR EXITS IN FIVE DAYS", INK)
    for k, (dt, nm) in enumerate([("14 DEC", "VASSEUR"), ("18 DEC", "TOGNINALLI")]):
        x = 6 + k*96
        r(d, x, 74, x + 90, 104, BOXC); r(d, x, 74, x + 2, 104, FER)
        tx(d, x + 8, 80, dt, MUT); tx(d, x + 8, 90, nm + " OUT", INK)
    r(d, 6, 118, 194, 119, BOXC)
    tx(d, 6, 128, "NEXT UP: SF-27 LAUNCH, 17 FEB 2027", GREEN)
    return im

def ch_cad():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "GM ENGINE PLANT, CONCORD NC", INK); tx(d, 6, 12, "WHAT IS INSIDE", MUT)
    rows = [("ENGINE DYNO CELLS", 9), ("COMPONENT TEST CELLS", 6), ("BATTERY TEST LAB", 1), ("MACHINE SHOP", 1)]
    for k, (lab, n) in enumerate(rows):
        y = 26 + k*26
        tx(d, 6, y, lab, MUT)
        for i in range(n): r(d, 6 + i*16, y + 8, 6 + i*16 + 12, y + 20, CAD)
        tx(d, 6 + n*16 + 4, y + 12, str(n), INK)
    tx(d, 6, 134, "BUILDS THE WORKS V8 FOR 2030", GREEN)
    return im

def ch_mcl():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "GIANPIERO LAMBIASE", INK); tx(d, 6, 12, "BY SEASON SINCE 2015", MUT)
    X = lambda yr: 46 + (yr - 2015) * 9          # 2015-2026: 9 px per season
    H1, H2, END = X(2027), X(2027) + 21, 194     # 2027 zoomed: first half / second half
    for yr in range(2015, 2027):
        r(d, X(yr), 31, X(yr), 82, BOXC)
        if yr % 3 == 0: tx(d, X(yr) + 1, 24, str(yr), MUT)
    r(d, H1, 31, H1, 82, BOXC); r(d, END, 31, END, 82, BOXC)
    tx(d, H1 + 12, 24, "2027", GREEN)
    rows = [("RED BULL", X(2015) + 1, H1 - 1, RBR, "2015-2026"),
            ("ENG. VER", X(2016) + 1, H1 - 1, hx("#5b8fe0"), "4 TITLES"),
            ("LEAVE", H1 + 1, H2 - 1, MUT, ""),
            ("MCLAREN", H2 + 1, END - 1, MCL, "")]
    for k, (nm, a, b_, c, lab) in enumerate(rows):
        y = 34 + k*12
        tx(d, 6, y + 3, nm, INK); r(d, a, y, b_, y + 9, c)
        if lab: tx(d, a + 4, y + 3, lab, BG)
    tx(d, H1 + 3, 37 + 24, "JAN", BG); tx(d, H2 + 3, 37 + 36, "JUL", BG)
    tx(d, 6, 96, "4 TITLES WITH VERSTAPPEN, 2021-24", MUT)
    tx(d, 6, 106, "GARDENING LEAVE UNTIL 30 JUNE", MUT)
    tx(d, 6, 128, "1 JULY 2027: CHIEF RACING OFFICER", GREEN)
    return im

CH = {"fer": ch_fer, "cad": ch_cad, "mcl": ch_mcl}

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
    text(im, 40, 150, "NEWS FLASH NO. 5", "labelb", C["red"])
    y = headline(im, HEAD[key], top=200)
    yb = framed(im, CH[key](), 40, y + 60)
    nxt = f"NEXT: {STORIES[order[i+1]]['teaser']}  >>>" if i < 2 else "THAT'S ALL 3. FOLLOW FOR MORE"
    text(im, 40, yb + 75, nxt, "labelb", C["red"])
    footer_at(im, d, H, "SWIPE >>>" if i < 2 else "FOLLOW"); im.save(f"{OUT}/{name}.png")

V = {"1": ["fer", "cad", "mcl"], "2": ["cad", "fer", "mcl"], "3": ["mcl", "fer", "cad"]}
for v, order in V.items():
    for i in range(3): slide(order, i, f"{v}_{i+1}")
names = [f"{v}_{i}" for v in "123" for i in "123"]
sh = Image.new("RGB", (3*550+10, 3*685+10), (60, 60, 60))
for k, n in enumerate(names): sh.paste(Image.open(f"{OUT}/{n}.png").resize((540, 675)), (10+(k%3)*550, 10+(k//3)*685))
sh.save(f"{OUT}/sheet.png"); print("carousel done")

