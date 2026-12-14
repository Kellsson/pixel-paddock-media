import os, sys, random, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_tpc"').replace('DATE = "07.11.26"','DATE = "14.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "TEAM BOSSES"'))
from pp2 import SECT, flag
# TEAM BOSS CAROUSEL 2027 (14.12.26) – Marius OK 14.12. ("Ja gute idee")
# Sources: Vasseur resigns – Ferrari statement via Motorsport + The Race + RACER (14.12.);
#  Ferrari wins/constructors' place 2023-26 – Jolpica (3/1, 2/5, 4/0, 2/2), wins also Motorsport;
#  Binotto 4 years before Vasseur – The Race; Aston bosses Szafnauer > Krack (2022–Jan 2025) > Cowell (to late 2025) > Newey > Wheatley 2027 – The Race + Motorsport
FER, ASTON = hx("#dc0000"), hx("#229971")
STORIES = {
 "fer": dict(col=FER, tab="FERRARI", teaser="FERRARI LOSES ITS BOSS"),
 "num": dict(col=FER, tab="NUMBERS", teaser="VASSEUR IN NUMBERS"),
 "ast": dict(col=ASTON, tab="ASTON", teaser="ASTON'S NEW BOSS"),
}
HEAD = {"fer": "VASSEUR QUITS FERRARI WITH IMMEDIATE EFFECT", "num": "FOUR SEASONS, EIGHT WINS, NO TITLE", "ast": "ASTON MARTIN'S FIFTH BOSS IN SIX YEARS"}
SHC = 146
def gantt(title, sub, y0, y1, rows, col, foot):
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, title, INK); tx(d, 6, 12, sub, MUT)
    n = y1 - y0 + 1; step = (194 - 50) // n
    X = lambda yr: 50 + (yr - y0) * step
    for yr in range(y0, y1 + 1):
        tx(d, X(yr) + step//2 - 4, 24, str(yr)[2:], MUT); r(d, X(yr), 31, X(yr), 31 + len(rows)*16, BOXC)
    for k, (nm, a, b_, c, lab) in enumerate(rows):
        y = 34 + k*16
        tx(d, 6, y + 4, nm, INK if c else MUT)
        r(d, X(a) + 1, y, X(b_ + 1) - 1, y + 12, c or BOXC)
        if lab: tx(d, X(a) + 3, y + 4, lab, BG if c else INK)
    tx(d, 6, 34 + len(rows)*16 + 8, foot, GREEN)
    return im
def ch_fer():
    return gantt("FERRARI TEAM PRINCIPALS", "BY SEASON SINCE 2019", 2019, 2027,
                 [("BINOTTO", 2019, 2022, hx("#8a1c1c"), "4 YEARS"), ("VASSEUR", 2023, 2026, FER, "4 YEARS"),
                  ("VIGNA", 2027, 2027, None, "?")], FER, "CEO VIGNA INTERIM, NEW BOSS BEFORE 2027")
def ch_num():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "VASSEUR AT FERRARI", INK); tx(d, 6, 12, "WINS AND CONSTRUCTORS' PLACE", MUT)
    data = [(2023, 1, 3), (2024, 5, 2), (2025, 0, 4), (2026, 2, 2)]
    for k, (yr, w, p) in enumerate(data):
        x = 14 + k*46; base_y = 104
        h = w*13; r(d, x, base_y - h, x + 30, base_y, FER if w else BOXC)
        if not w: r(d, x, base_y - 2, x + 30, base_y, MUT)
        s_ = f"{w} WIN" + ("" if w == 1 else "S"); tx(d, x + 15 - len(s_)*2, base_y - h - 9, s_, INK)
        tx(d, x + 7, base_y + 5, str(yr), MUT)
        r(d, x + 5, base_y + 14, x + 25, base_y + 26, GREEN if p == 2 else BOXC); tx(d, x + 11, base_y + 18, f"P{p}", BG if p == 2 else INK)
    tx(d, 6, 136, "TOTAL: 8 WINS, 0 TITLES", GREEN)
    return im
def ch_ast():
    return gantt("ASTON MARTIN TEAM PRINCIPALS", "BY SEASON SINCE 2021", 2021, 2027,
                 [("SZAFNAUER", 2021, 2021, hx("#145c44"), ""), ("KRACK", 2022, 2024, hx("#1b7a5a"), "2022-24"),
                  ("COWELL", 2025, 2025, ASTON, ""), ("NEWEY", 2026, 2026, hx("#4cc39a"), ""),
                  ("WHEATLEY", 2027, 2027, GREEN, "NEW")], ASTON, "WHEATLEY TAKES OVER FOR 2027")

CH = {"fer": ch_fer, "num": ch_num, "ast": ch_ast}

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
    text(im, 40, 150, "TEAM BOSS CAROUSEL", "labelb", C["red"])
    y = headline(im, HEAD[key], top=200)
    yb = framed(im, CH[key](), 40, y + 60)
    nxt = f"NEXT: {STORIES[order[i+1]]['teaser']}  >>>" if i < 2 else "THAT'S ALL 3. FOLLOW FOR MORE"
    text(im, 40, yb + 75, nxt, "labelb", C["red"])
    footer_at(im, d, H, "SWIPE >>>" if i < 2 else "FOLLOW"); im.save(f"{OUT}/{name}.png")

V = {"1": ["fer", "num", "ast"], "2": ["ast", "fer", "num"], "3": ["num", "fer", "ast"]}
for v, order in V.items():
    for i in range(3): slide(order, i, f"{v}_{i+1}")
names = [f"{v}_{i}" for v in "123" for i in "123"]
sh = Image.new("RGB", (3*550+10, 3*685+10), (60, 60, 60))
for k, n in enumerate(names): sh.paste(Image.open(f"{OUT}/{n}.png").resize((540, 675)), (10+(k%3)*550, 10+(k//3)*685))
sh.save(f"{OUT}/sheet.png"); print("carousel done")

