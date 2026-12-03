import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_flash3"').replace('DATE = "07.11.26"','DATE = "04.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "NEWS FLASH 03"'))
from pp import text, tlen, framed
# NEWS FLASH No. 3 (Marius 03.12.: "newsflash vor dem freien training").
# Sources (2+ each, checked 03.12.26):
#  Verstappen Daytona: Motorsport ("Official") + The Race + F1.com 02.12.26 (Rolex 24 30-31 Jan 2027, GTD, Mercedes-AMG GT3 No. 3 Lone Star Racing, Gounon + Juncadella; first current F1 driver since Alonso 2019 = The Race)
#  Mercedes split aero spec: The Race + Motorsport 03.12.26 (Russell Qatar/latest spec, Antonelli hybrid: pre-Sepang sidepods + latest floor; goal: understand Malaysia upgrade)
#     (Macarena wing / Vesti FP1 only The Race -> left out)
#  Cadillac test: Motorsport (Herta absent) + The Race (Drugovich + Zhou, not Herta) 02./03.12.26; Bottas + Perez 2027 = grid complete (NEWS FLASH 2 sources)
STORIES = {
 "day": dict(col=hx(TC["VER"]), tag="DAYTONA 24", teaser="VERSTAPPEN TO DAYTONA",
             cards=[("24H", "VERSTAPPEN RACES AT DAYTONA", "ROLEX 24, 30-31 JANUARY 2027", "GTD CLASS, MERCEDES-AMG GT3"),
                    ("NO.3", "LONE STAR RACING CAR", "WITH GOUNON AND JUNCADELLA", "FIRST CURRENT F1 DRIVER SINCE 2019")]),
 "mer": dict(col=hx(TC["RUS"]), tag="ABU DHABI FRIDAY", teaser="TWO DIFFERENT W17S",
             cards=[("RUS", "RUSSELL: LATEST PACKAGE", "SAME SPEC AS IN QATAR", "AS RACED IN LUSAIL"),
                    ("ANT", "ANTONELLI: HYBRID SPEC", "OLD SIDEPODS, NEW FLOOR", "TO DECODE THE SEPANG UPGRADE")]),
 "cad": dict(col=hx(TC["PER"]), tag="CADILLAC", teaser="NO HERTA IN THE TEST",
             cards=[("TEST", "NO HERTA IN THE ABU DHABI TEST", "DRUGOVICH AND ZHOU DRIVE", "POST-SEASON TEST NEXT WEEK"),
                    ("2027", "BOTTAS AND PEREZ STAY", "SAME PAIRING AS IN 2026", "PEREZ NO. 11, BOTTAS NO. 77")]),
}

def px(s, col, k):           # pixel-font text block scaled k times (same 3x5 font as the scenes)
    t = Image.new("RGB", (len(s)*4+1, 7), BG); tx(ImageDraw.Draw(t), 0, 1, s, col)
    return t.resize((t.width*k, t.height*k), Image.NEAREST)
def paste_px(im, x, y, s, col, k):
    b = px(s, col, k); m = Image.eval(b.convert("L"), lambda v: 255 if v > 30 else 0); im.paste(b, (x, y), m)

def counter(im, d, i, st, first):
    y = 135
    paste_px(im, 40, y, f"0{i+1}", st["col"], 12)                       # 01 in story colour
    d.line([(158, y+80), (182, y+4)], fill=C["rule"], width=10)         # slash
    paste_px(im, 196, y, "03", hx("#3b4656"), 12)                       # 03 big, subdued
    lab = "NEWS FLASH"; text(im, W-40-tlen("labelb", lab), y+36, lab, "labelb", C["red"])
    text(im, W-40-tlen("label", st["tag"]), y+70, st["tag"], "label", C["mute"])

def card(d, im, y, c, stat, h1, h2, ctx):
    r(d, 6, y, 194, y+38, BOXC); r(d, 6, y, 8, y+38, c)
    sc = px(stat, c, 2); m = Image.eval(sc.convert("L"), lambda v: 255 if v > 30 else 0)
    im.paste(sc, (12 + max(0, (34-sc.width)//2), y+12), m)
    tx(d, 50, y+7, h1, INK); tx(d, 50, y+15, h2, INK); tx(d, 50, y+28, ctx, MUT)

def scene_for(order, i):
    st = STORIES[order[i]]
    def s():
        im = Image.new("RGB", (200, 94), BG); d = ImageDraw.Draw(im)
        for k, cd in enumerate(st["cards"]): card(d, im, 6+k*44, st["col"], *cd)
        return im
    return s

def slide(k, head, order, foot, name):
    im, d = page(k, 3, DATE)
    counter(im, d, k-1, STORIES[order[k-1]], k == 1)
    y = headline(im, head, top=330)
    yb = framed(im, scene_for(order, k-1)(), 40, y + 100)
    i = k-1
    nxt = f"NEXT: {STORIES[order[i+1]]['teaser']}  >>>" if i < 2 else "THAT'S ALL 3. FOLLOW FOR MORE"
    text(im, 40, yb + 80, nxt, "labelb", C["red"])
    footer(im, d, k, foot); im.save(f"{OUT}/{name}.png")

HEAD = {"day": "VERSTAPPEN WILL RACE THE DAYTONA 24 HOURS", "mer": "MERCEDES RUNS TWO DIFFERENT W17S IN ABU DHABI", "cad": "HERTA MISSING FROM CADILLAC'S ABU DHABI TEST"}
V = {"1": ["day", "mer", "cad"], "2": ["mer", "day", "cad"], "3": ["day", "cad", "mer"]}
for v, order in V.items():
    for i in range(3):
        slide(i+1, HEAD[order[i]], order, "", f"{v}_{i+1}")
names = [f"{v}_{i}" for v in "123" for i in "123"]
sh = Image.new("RGB", (3*550+10, 3*685+10), (60, 60, 60))
for k, n in enumerate(names): sh.paste(Image.open(f"{OUT}/{n}.png").resize((540, 675)), (10+(k%3)*550, 10+(k//3)*685))
sh.save(f"{OUT}/sheet.png"); print("done")
