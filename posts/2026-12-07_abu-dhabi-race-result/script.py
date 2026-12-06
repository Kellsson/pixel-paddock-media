import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import random
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_rres_abu"').replace('DATE = "07.11.26"','DATE = "06.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "24.47N 54.60E"'))
# Abu Dhabi GP 2026 race result carousel (Marius 06.12.: "ja gern ergebnis karussell bauen").
# Sources (2 each, checked 06.12.26):
#  Result/gaps: FIA Final Race Classification (incl. Car 1 +5 s) + The Race result / Motorsport report
#  Grid: FIA Doc 44 provisional starting grid + The Race starting grid (no penalties)
#  Norris penalty: FIA decision Car 1 (5 s, leaving track & gaining advantage vs Car 63) + The Race + Motorsport
#  VER pass on PIA lap 57 of 58: Motorsport report + The Race winners/losers
#  Final standings: F1.com standings + The Race (teams) / Jolpica R23 + FIA points (drivers)
#    drivers ANT 442, VER 341, RUS 294, NOR 284, HAM 283, LEC 262; teams MER 736, FER 545, RBR 485, MCL 484
GRIDP = {"VER":4,"PIA":5,"ANT":2,"RUS":3,"NOR":7,"HAM":6,"LEC":8,"HAD":1,"GAS":11,"BEA":14}
FIN = ["VER","PIA","ANT","RUS","NOR","HAM","LEC","HAD","GAS","BEA"]
TC.setdefault("BEA", TC.get("BEA", "#b6babd"))

def s_podium():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"PODIUM, ABU DHABI GP",INK)
    for c,x,h,p,g in (("PIA",22,34,"2","+1.672"),("VER",78,46,"1","WINNER"),("ANT",134,26,"3","+2.315")):
        col=hx(TC[c]); y=96-h
        r(d,x,y,x+44,96,BOXC); r(d,x,y,x+44,y+2,col)
        tx(d,x+20,y+6,p,GREEN if p=="1" else INK); tx(d,x+16,y-10,c,INK); tx(d,x+22-len(g)*2,y+16,g,MUT)
    d.line([(6,96),(194,96)],fill=SL)
    tx(d,6,104,"VER PASSED PIA ON LAP 57 OF 58",MUT); calm(d); return im

def s_slope():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"GRID > FINISH, TOP 10 FINISHERS",INK)
    tx(d,22,12,"GRID",MUT); tx(d,150,12,"FINISH",MUT)
    def Y(p): return 21+(p-1)*7.6
    order=sorted(FIN,key=lambda c:GRIDP[c])
    for j,c in enumerate(order):
        lab=f"P{GRIDP[c]} {c}"; tx(d,44-len(lab)*4,int(Y(j+1))-2,lab,INK)
        f=FIN.index(c)+1
        d.line([(46,int(Y(j+1))),(146,int(Y(f)))],fill=hx(TC[c]))
    for i,c in enumerate(FIN): tx(d,150,int(Y(i+1))-2,f"P{i+1} {c}",INK)
    calm(d); return im

def s_penalty():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"5 SECONDS, 2 POINTS, 1 TITLE PLACE",INK)
    r(d,6,16,194,44,BOXC); r(d,6,16,8,44,hx(TC["NOR"]))
    tx(d,12,20,"NORRIS",INK); tx(d,60,20,"ON THE ROAD",MUT); tx(d,140,20,"P4",INK)
    tx(d,60,30,"AFTER +5 S",MUT); tx(d,140,30,"P5",RED)
    tx(d,12,36,"",MUT)
    for k,(c,nm,p) in enumerate((("VER","RED BULL",485),("NOR","MCLAREN",484))):
        y=54+k*16; w=int((p-470)/20*100)
        tx(d,6,y+4,f"P{k+3}",MUT); tx(d,22,y+4,nm,INK)
        r(d,70,y+2,70+w,y+11,hx(TC[c])); tx(d,74+w,y+4,str(p),INK)
    tx(d,6,96,"LEFT TRACK AND GAINED AN ADVANTAGE",MUT); tx(d,6,104,"VS RUSSELL, SAID THE STEWARDS",MUT)
    calm(d); return im

def s_teams():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"FINAL 2026 CONSTRUCTORS",INK)
    rows=[("RUS","MERCEDES",736),("LEC","FERRARI",545),("VER","RED BULL",485),("NOR","MCLAREN",484)]
    for k,(c,nm,p) in enumerate(rows):
        y=16+k*16; w=int(p/736*96)
        tx(d,6,y+4,f"P{k+1}",MUT); tx(d,22,y+4,nm,INK)
        r(d,70,y+2,70+w,y+11,hx(TC[c])); tx(d,74+w,y+4,str(p),INK)
    tx(d,6,88,"RED BULL P3 BY ONE POINT",INK); tx(d,6,98,"DECIDED IN THE STEWARDS ROOM",MUT)
    calm(d); return im

def s_drivers():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"FINAL 2026 DRIVERS, TOP 6",INK)
    rows=[("ANT",442),("VER",341),("RUS",294),("NOR",284),("HAM",283),("LEC",262)]
    for k,(c,p) in enumerate(rows):
        y=14+k*13; w=int(p/442*110)
        tx(d,6,y+3,f"P{k+1}",MUT); tx(d,22,y+3,c,INK)
        r(d,42,y+1,42+w,y+9,hx(TC[c])); tx(d,46+w,y+3,str(p),INK)
    tx(d,6,96,"NORRIS P4, ONE POINT AHEAD OF HAM",INK); tx(d,6,104,"RUSSELL TAKES P3",MUT)
    calm(d); return im

TABS = []
def tabs(im, d, k):
    from pp2 import SECT
    tw = (W - 80 - 2*12) // 3
    for i, lab in enumerate(TABS):
        x0 = 40 + i*(tw + 12); x1 = x0 + tw; on = (i == k-1)
        if on: R(d, x0, 120, x1, 172, SECT[i])
        else:
            R(d, x0, 120, x1, 172, C["rule"]); R(d, x0+5, 125, x1-5, 167, C["paper"])
        lw = tlen("labelb" if on else "label", lab)
        text(im, x0 + (tw - lw)//2, 160, lab, "labelb" if on else "label", C["paper"] if on else C["mute"])

def slide(k, head, scene, figt, bod, foot, name):
    im, d = page(k, 3, DATE); tabs(im, d, k)
    y = headline(im, head, top=HEAD_TOP + 55)
    y = cover_image(im, d, scene(), y + 75, HUD)
    fig(im, y + 60, figt, k)
    body(im, y + 95, bod)
    footer(im, d, k, foot); im.save(f"{OUT}/{name}.png")

# V1: podium -> grid>finish -> penalty
TABS[:] = ["1 PODIUM", "2 GRID", "3 PENALTY"]
slide(1,"VERSTAPPEN WINS THE FINALE WITH A LATE PASS",s_podium,"Abu Dhabi GP podium.","He took the lead from Piastri on the penultimate lap.","SWIPE >>>","1_1")
slide(2,"FROM POLE TO P8: HADJAR'S TOUGH SUNDAY",s_slope,"Starting grid vs finish, top 10.","Verstappen climbed from fourth, Bearman gained four.","SWIPE >>>","1_2")
slide(3,"NORRIS PENALTY HANDS RED BULL P3 BY ONE POINT",s_penalty,"The 5-second penalty after the flag.","It cost Norris fourth and McLaren two points.","FOLLOW","1_3")
# V2: penalty -> grid>finish -> drivers
TABS[:] = ["1 PENALTY", "2 GRID", "3 DRIVERS"]
slide(1,"ONE POINT: RED BULL BEAT MCLAREN TO P3",s_penalty,"The 5-second penalty after the flag.","Norris dropped from fourth to fifth.","SWIPE >>>","2_1")
slide(2,"VERSTAPPEN FROM P4 TO VICTORY",s_slope,"Starting grid vs finish, top 10.","Polesitter Hadjar finished eighth.","SWIPE >>>","2_2")
slide(3,"FINAL STANDINGS: NORRIS P4 BY A SINGLE POINT",s_drivers,"Drivers' championship, top six.","Champion Antonelli finishes on 442 points.","FOLLOW","2_3")
# V3: grid>finish -> podium -> teams
TABS[:] = ["1 GRID", "2 PODIUM", "3 TEAMS"]
slide(1,"ABU DHABI: HOW THE TOP 10 MOVED",s_slope,"Starting grid vs finish, top 10.","Verstappen won from fourth on the grid.","SWIPE >>>","3_1")
slide(2,"VERSTAPPEN WINS, PIASTRI AND ANTONELLI ON PODIUM",s_podium,"Abu Dhabi GP podium.","The top three were covered by 2.315 seconds.","SWIPE >>>","3_2")
slide(3,"FINAL 2026 TEAMS: RED BULL THIRD BY ONE POINT",s_teams,"Constructors' championship, top four.","Mercedes champions with 736 points.","FOLLOW","3_3")

# --- Layout L2 (Marius 06.12.: wordmark/date into the footer, no S1-S3; tabs on top for focus on the headline) ---
def page_l2(n):
    im = Image.new("RGB", (W, H), C["paper"]); d = ImageDraw.Draw(im); rr = random.Random(n)
    for _ in range(1500):
        x, y = rr.randrange(0, W, G), rr.randrange(0, H, G); R(d, x, y, x + G, y + G, C["speck"])
    return im, d

def tabs_at(im, d, k, y0):
    from pp2 import SECT
    tw = (W - 80 - 2*12) // 3
    for i, lab in enumerate(TABS):
        x0 = 40 + i*(tw + 12); x1 = x0 + tw; on = (i == k-1)
        if on: R(d, x0, y0, x1, y0 + 52, SECT[i])
        else:
            R(d, x0, y0, x1, y0 + 52, C["rule"]); R(d, x0+5, y0+5, x1-5, y0+47, C["paper"])
        lw = tlen("labelb" if on else "label", lab)
        text(im, x0 + (tw - lw)//2, y0 + 40, lab, "labelb" if on else "label", C["paper"] if on else C["mute"])

def footer_l2(im, d, txt):
    R(d, 40, H - 90, W - 40, H - 85, C["ink"])
    flag(d, 40, H - 65)
    text(im, 85, H - 40, "THE PIXEL PADDOCK", "label", C["ink"])
    xs = W - 40 - tlen("label", txt)
    text(im, xs, H - 40, txt, "label", GREEN)
    xd = 85 + tlen("label", "THE PIXEL PADDOCK") + 30
    text(im, xd, H - 40, DATE, "label", C["mute"])

def slide_l2(k, head, scene, figt, bod, foot, name):
    im, d = page_l2(k); tabs_at(im, d, k, 40)
    y = headline(im, head, top=150)
    y = cover_image(im, d, scene(), y + 75, HUD)
    fig(im, y + 60, figt, k)
    body(im, y + 95, bod)
    footer_l2(im, d, foot); im.save(f"{OUT}/{name}.png")

TABS[:] = ["1 PENALTY", "2 GRID", "3 DRIVERS"]
slide_l2(1,"ONE POINT: RED BULL BEAT MCLAREN TO P3",s_penalty,"The 5-second penalty after the flag.","Norris dropped from fourth to fifth.","SWIPE >>>","2n_1")
slide_l2(2,"VERSTAPPEN FROM P4 TO VICTORY",s_slope,"Starting grid vs finish, top 10.","Polesitter Hadjar finished eighth.","SWIPE >>>","2n_2")
slide_l2(3,"FINAL STANDINGS: NORRIS P4 BY A SINGLE POINT",s_drivers,"Drivers' championship, top six.","Champion Antonelli finishes on 442 points.","FOLLOW","2n_3")
cmp=Image.new("RGB",(3*550+10,2*685+10),(60,60,60))
for k,n in enumerate(["2_1","2_2","2_3","2n_1","2n_2","2n_3"]): cmp.paste(Image.open(f"{OUT}/{n}.png").resize((540,675)),(10+(k%3)*550,10+(k//3)*685))
cmp.save(f"{OUT}/compare_v2.png")

# --- V3 in layout L2 with taller scenes (Marius 06.12.: "grafik etwas größer") ---
SH = 146
def calm_t(d): r(d, 130, SH-16, 199, SH-1, BG)

def s_slope_t():
    im = Image.new("RGB",(200,SH),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"GRID > FINISH, TOP 10 FINISHERS",INK)
    tx(d,22,14,"GRID",MUT); tx(d,150,14,"FINISH",MUT)
    def Y(p): return 25+(p-1)*10.4
    order=sorted(FIN,key=lambda c:GRIDP[c])
    for j,c in enumerate(order):
        lab=f"P{GRIDP[c]} {c}"; tx(d,44-len(lab)*4,int(Y(j+1))-2,lab,INK)
        f=FIN.index(c)+1
        d.line([(46,int(Y(j+1))),(146,int(Y(f)))],fill=hx(TC[c]))
    for i,c in enumerate(FIN): tx(d,150,int(Y(i+1))-2,f"P{i+1} {c}",INK)
    calm_t(d); return im

def s_podium_t():
    im = Image.new("RGB",(200,SH),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"PODIUM, ABU DHABI GP",INK)
    base=116
    for c,x,h,p,g in (("PIA",20,46,"2","+1.672"),("VER",78,62,"1","WINNER"),("ANT",136,34,"3","+2.315")):
        col=hx(TC[c]); y=base-h
        r(d,x,y,x+46,base,BOXC); r(d,x,y,x+46,y+2,col)
        tx(d,x+21,y+8,p,GREEN if p=="1" else INK); tx(d,x+17,y-10,c,INK); tx(d,x+23-len(g)*2,y+20,g,MUT)
    d.line([(6,base),(194,base)],fill=SL)
    tx(d,6,124,"VER PASSED PIA ON LAP 57 OF 58",MUT); calm_t(d); return im

def s_teams_t():
    im = Image.new("RGB",(200,SH),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"FINAL 2026 CONSTRUCTORS",INK)
    rows=[("RUS","MERCEDES",736),("LEC","FERRARI",545),("VER","RED BULL",485),("NOR","MCLAREN",484)]
    for k,(c,nm,p) in enumerate(rows):
        y=20+k*22; w=int(p/736*96)
        tx(d,6,y+5,f"P{k+1}",MUT); tx(d,22,y+5,nm,INK)
        r(d,70,y+1,70+w,y+14,hx(TC[c])); tx(d,74+w,y+5,str(p),INK)
    tx(d,6,112,"RED BULL P3 BY ONE POINT",INK); tx(d,6,122,"DECIDED IN THE STEWARDS ROOM",MUT)
    calm_t(d); return im

def slide_l2t(k, head, scene, figt, bod, foot, name):
    im, d = page_l2(k); tabs_at(im, d, k, 40)
    y = headline(im, head, top=150)
    y = cover_image(im, d, scene(), y + 70, HUD)
    fig(im, y + 55, figt, k)
    body(im, y + 90, bod)
    footer_l2(im, d, foot); im.save(f"{OUT}/{name}.png")

TABS[:] = ["1 GRID", "2 PODIUM", "3 TEAMS"]
slide_l2t(1,"ABU DHABI: HOW THE TOP 10 MOVED",s_slope_t,"Starting grid vs finish, top 10.","Verstappen won from fourth on the grid.","SWIPE >>>","3n_1")
slide_l2t(2,"VERSTAPPEN WINS, PIASTRI AND ANTONELLI ON PODIUM",s_podium_t,"Abu Dhabi GP podium.","The top three were covered by 2.315 seconds.","SWIPE >>>","3n_2")
slide_l2t(3,"FINAL 2026 TEAMS: RED BULL THIRD BY ONE POINT",s_teams_t,"Constructors' championship, top four.","Mercedes champions with 736 points.","FOLLOW","3n_3")
sh3=Image.new("RGB",(3*550+10,685+10),(60,60,60))
for k,n in enumerate(["3n_1","3n_2","3n_3"]): sh3.paste(Image.open(f"{OUT}/{n}.png").resize((540,675)),(10+k*550,10))
sh3.save(f"{OUT}/v3_new.png")

names=[f"{v}_{i}" for v in "123" for i in "123"]
sh=Image.new("RGB",(3*550+10,3*685+10),(60,60,60))
for k,n in enumerate(names): sh.paste(Image.open(f"{OUT}/{n}.png").resize((540,675)),(10+(k%3)*550,10+(k//3)*685))
sh.save(f"{OUT}/sheet.png"); print("done")
