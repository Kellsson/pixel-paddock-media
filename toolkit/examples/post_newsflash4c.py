import os, sys, random, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_flash4c"').replace('DATE = "07.11.26"','DATE = "09.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "NEWS FLASH 04"'))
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
HEAD = {"tst": "HADJAR TOPS THE LAST TEST OF 2026", "mcl": "MCLAREN RESETS ITS DRIVER ACADEMY", "ast": "MIKE KRACK LEAVES ASTON MARTIN"}

def px(s, col, k):
    t = Image.new("RGB", (len(s)*4+1, 7), BG); tx(ImageDraw.Draw(t), 0, 1, s, col)
    return t.resize((t.width*k, t.height*k), Image.NEAREST)

SHC = 146
def ch_test():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "ABU DHABI TEST, GAP TO FASTEST", INK); tx(d, 6, 12, "TOP 8 OF THE DAY", MUT)
    rows = [("HAD", "HAD", 0), ("NOR", "NOR", .582), ("VES", "RUS", .606), ("IWA", "VER", .636),
            ("PIA", "PIA", .698), ("MIN", "MIN", .917), ("SLA", "BOR", 1.147), ("CAM", "CAM", 1.231)]
    for k, (c, tc, g) in enumerate(rows):
        y = 24 + k*14
        tx(d, 6, y+3, f"P{k+1}", MUT); tx(d, 20, y+3, c, INK)
        w = 3 + int(g/1.231*120); r(d, 36, y, 36+w, y+10, hx(TC[tc]))
        tx(d, 40+w, y+3, "1:24.870" if g == 0 else f"+{g:.3f}", INK)
    return im

def ch_mcl():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "MCLAREN DRIVER LADDER 2027", INK); tx(d, 6, 12, "SELECTED NAMES, BY SERIES", MUT)
    rows = [("WEC HYPERCAR", "FORNAROLI, SAUCY", "UP"), ("FORMULA REGIONAL", "VAN LANGENDONCK", ""),
            ("ITALIAN F4", "COSTOYA", ""), ("SPANISH F4", "ARIAS", "NEW"), ("F1 ACADEMY", "HAKKINEN", "NEW")]
    for k, (ser, nm, tag) in enumerate(rows):
        y = 24 + k*23; x0 = 6 + k*8
        r(d, x0, y, 194, y+19, BOXC); r(d, x0, y, x0+2, y+19, MCL)
        tx(d, x0+6, y+4, ser, MUT); tx(d, x0+6, y+11, nm, INK)
        if tag: r(d, 194-len(tag)*4-6, y+4, 190, y+12, MCL if tag == "NEW" else GREEN); tx(d, 194-len(tag)*4-3, y+6, tag, BG)
    return im

def ch_ast():
    im = Image.new("RGB", (200, SHC), BG); d = ImageDraw.Draw(im)
    tx(d, 6, 4, "MIKE KRACK AT ASTON MARTIN", INK); tx(d, 6, 12, "ROLE BY SEASON", MUT)
    X = lambda yr: 14 + (yr-2022)*36
    for yr in range(2022, 2027):
        tx(d, X(yr)+8, 30, str(yr), MUT); r(d, X(yr), 38, X(yr), 120, BOXC)
    r(d, X(2022)+1, 46, X(2025)-2, 64, ASTON); tx(d, X(2022)+5, 53, "TEAM PRINCIPAL", BG)
    r(d, X(2025)+1, 72, X(2027)-6, 90, hx("#7fd1b2")); tx(d, X(2025)+5, 75, "CHIEF TRACK-", BG); tx(d, X(2025)+5, 82, "SIDE OFFICER", BG)
    r(d, X(2023)+2, 98, X(2023)+72, 118, BOXC); r(d, X(2023)+2, 98, X(2023)+3, 118, ASTON)
    tx(d, X(2023)+7, 101, "8 ALONSO PODIUMS", INK); tx(d, X(2023)+7, 110, "IN 2023", MUT)
    r(d, X(2027)-6, 38, X(2027)-4, 120, C["red"]); tx(d, 138, 128, "OUT: 7 DEC 2026", C["red"])
    return im

CH = {"tst": ch_test, "mcl": ch_mcl, "ast": ch_ast}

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
    yb = framed(im, CH[key](), 40, y + 60)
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

