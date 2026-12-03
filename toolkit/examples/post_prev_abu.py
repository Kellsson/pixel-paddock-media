import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"post_fri.py")).read().split("def slide(")[0].replace('"out_fri"','"out_aprev"').replace('DATE = "07.11.26"','DATE = "03.12.26"').replace('HUD = "23.70S 46.70W"','HUD = "24.47N 54.60E"'))
from mock_v2 import track as load_track
# Abu Dhabi GP 2026 weekend briefing (Marius 02.12.: "weekend briefing: uhrzeiten, main story lines, strecken uebersicht").
# Sources (2 each, checked 02.12.26):
#  Times: Jolpica round 23 (FP1 09:30, FP2 13:00, FP3 10:30, Q 14:00, race 13:00 UTC) + The Race schedule 01.12. (UK/local/ET/PT), no sprint
#  Track: F1.com circuit page (5.281 km, 58 laps, 306.188 km, first GP 2009) + bacinger geojson (length 5281, firstgp 2009) + Jolpica 2025 winner 58 laps
#  Tyres C3/C4/C5: tyrepress.com + es.motorsport.com (Pirelli nominations end of 2026)
#  Antonelli 10 wins, 11 = Hamilton's Mercedes record (2014/18/19/20): Motorsport 01.12. + Jolpica (ANT wins 10, HAM 11 each year)
#  Standings after R22: ANT 427, VER 316, RUS 282, HAM 275, NOR 274, LEC 256; RBR 456 = MCL 456 (RBR 4 wins, MCL 3): Jolpica + F1.com standings
HARD, MED, SOFT = hx("#e5e7eb"), hx("#facc15"), hx("#ef4444")
TEAL, ORG, BLUE, FRED = hx("#27f4d2"), hx("#ff8000"), hx("#3671c6"), hx("#dc0000")

def s_sched():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"WEEKEND TIMETABLE",INK)
    tx(d,56,16,"UTC",MUT); tx(d,86,16,"CET",MUT); tx(d,116,16,"ABU DHABI",MUT); tx(d,160,16,"NEW YORK",MUT)
    rows=[("FRI","FP1","09:30","10:30","13:30","04:30"),("FRI","FP2","13:00","14:00","17:00","08:00"),("SAT","FP3","10:30","11:30","14:30","05:30"),
          ("SAT","QUALI","14:00","15:00","18:00","09:00"),("SUN","RACE","13:00","14:00","17:00","08:00")]
    for k,(day,s_,u,c,l,ny) in enumerate(rows):
        y=26+k*14; race = s_=="RACE"
        r(d,6,y,194,y+11,SL if race else BOXC)
        tx(d,10,y+3,day,MUT); tx(d,26,y+3,s_,INK); tx(d,56,y+3,u,GREEN if race else INK); tx(d,86,y+3,c,INK); tx(d,116,y+3,l,INK); tx(d,160,y+3,ny,INK)
    tx(d,6,98,"NO SPRINT THIS WEEKEND",MUT); calm(d); return im

def s_times():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"LIGHTS OUT, SUNDAY 6 DECEMBER",INK)
    rows=[("ABU DHABI","17:00",""),("UTC","13:00",""),("LONDON","13:00",""),("NEW YORK","08:00",""),("LOS ANGELES","05:00",""),("SAO PAULO","10:00",""),("TOKYO","22:00","")]
    for k,(city,t,n) in enumerate(rows):
        y=14+k*12
        r(d,6,y,194,y+10,SL if k==0 else BOXC)
        tx(d,12,y+3,city,INK); tx(d,120,y+3,t,GREEN if k==0 else INK); tx(d,150,y+3,n,MUT)
    tx(d,6,102,"QUALI SAT 14:00 UTC",MUT); calm(d); return im

def s_track():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"YAS MARINA CIRCUIT",INK)
    P = load_track(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","geo","ae.geojson"))
    xs=[p[0] for p in P]; ys=[p[1] for p in P]; bx=(8,16,104,102)
    S=min((bx[2]-bx[0])/(max(xs)-min(xs)),(bx[3]-bx[1])/(max(ys)-min(ys)))
    ox=bx[0]+((bx[2]-bx[0])-(max(xs)-min(xs))*S)/2; oy=bx[1]+((bx[3]-bx[1])-(max(ys)-min(ys))*S)/2
    Q=[(ox+(x-min(xs))*S, oy+(max(ys)-y)*S) for x,y in P]
    d.line(Q+[Q[0]],fill=INK,width=2)
    sx,sy=Q[0]; r(d,int(sx)-2,int(sy)-2,int(sx)+2,int(sy)+2,GREEN)
    facts=[("LENGTH","5.281 KM"),("LAPS","58"),("DISTANCE","306.2 KM"),("FIRST GP","2009")]
    for k,(a,b) in enumerate(facts):
        y=18+k*17; tx(d,112,y,a,MUT); tx(d,112,y+7,b,INK)
    tx(d,112,86,"TYRES",MUT)
    for i,(n,c) in enumerate((("C3",HARD),("C4",MED),("C5",SOFT))):
        cx=112+i*22; d.ellipse([cx,94,cx+11,105],fill=BOXC,outline=c); tx(d,cx+2,98,n[1],c)
    return im

def s_record():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"MOST WINS IN ONE SEASON, MERCEDES",INK)
    rows=[("HAM","2014",11,TEAL),("HAM","2018",11,TEAL),("HAM","2019",11,TEAL),("HAM","2020",11,TEAL),("ANT","2026",10,GREEN)]
    for k,(c,y_,w,col) in enumerate(rows):
        y=16+k*14
        tx(d,6,y+3,c,INK if c=="ANT" else MUT); tx(d,24,y+3,y_,MUT)
        for i in range(w):
            r(d,46+i*12,y,46+i*12+9,y+9,col)
        if c=="ANT":
            d.rectangle([46+10*12,y,46+10*12+9,y+9],outline=GREEN)
        tx(d,182,y+3,str(w),INK)
    tx(d,6,90,"ONE MORE WIN EQUALS THE RECORD",INK); tx(d,6,100,"NOBODY HAS 12 FOR MERCEDES",MUT)
    calm(d); return im

def s_p3():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"THE FIGHT FOR P3, ONE RACE LEFT",INK)
    rows=[("RUS",282),("HAM",275),("NOR",274),("LEC",256)]
    for k,(c,p) in enumerate(rows):
        y=18+k*16; w=int((p-240)/50*110)
        tx(d,6,y+4,f"P{k+3}",MUT); tx(d,22,y+4,c,INK)
        r(d,42,y+2,42+w,y+11,hx(TC[c])); tx(d,46+w,y+4,str(p),INK)
    tx(d,6,88,"25 POINTS FOR THE WIN",INK); tx(d,6,98,"RUSSELL 7 CLEAR, LECLERC OUT",MUT)
    calm(d); return im

def s_cons():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"TEAMS: THE FIGHT FOR P3",INK)
    for k,(n,p,wins,c) in enumerate((("RED BULL",456,4,BLUE),("MCLAREN",456,3,ORG))):
        y=20+k*24
        tx(d,6,y+4,n,INK); r(d,52,y,52+100,y+13,c); tx(d,158,y+4,str(p),INK)
        tx(d,52,y+16,f"{wins} WINS",MUT)
    r(d,6,74,194,100,BOXC); r(d,6,74,8,100,GREEN)
    tx(d,12,78,"LEVEL ON POINTS",INK); tx(d,12,86,"MORE WINS DECIDES A TIE",MUT); tx(d,12,94,"RED BULL AHEAD 4 TO 3",MUT)
    calm(d); return im

def s_lines():
    im = Image.new("RGB",(200,120),BG); d=ImageDraw.Draw(im)
    tx(d,6,4,"THREE STORYLINES FOR THE FINALE",INK)
    items=[("1","ANTONELLI CHASING WIN NO. 11","HAMILTON'S MERCEDES RECORD IS 11",TEAL),
           ("2","P3: RUS 282, HAM 275, NOR 274","THREE DRIVERS, 8 POINTS",FRED),
           ("3","TEAMS P3: RBR 456, MCL 456","LEVEL, RED BULL AHEAD ON WINS",ORG)]
    for k,(n,a,b,c) in enumerate(items):
        y=16+k*29
        r(d,6,y,194,y+24,BOXC); r(d,6,y,8,y+24,c)
        tx(d,13,y+5,n,c); tx(d,22,y+5,a,INK); tx(d,22,y+14,b,MUT)
    return im

def slide(k, head, scene, figt, bod, foot, name):
    im, d = page(k, 3, DATE)
    y = headline(im, head)
    y = cover_image(im, d, scene(), y + 75, HUD)
    fig(im, y + 60, figt, k)
    body(im, y + 95, bod)
    footer(im, d, k, foot); im.save(f"{OUT}/{name}.png")


TABS = ["1 TIMES", "2 TRACK", "3 STORIES"]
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

def slide_t(k, head, scene, figt, bod, foot, name):
    im, d = page(k, 3, DATE); tabs(im, d, k)
    y = headline(im, head, top=HEAD_TOP + 55)
    y = cover_image(im, d, scene(), y + 75, HUD)
    fig(im, y + 60, figt, k)
    body(im, y + 95, bod)
    footer(im, d, k, foot); im.save(f"{OUT}/{name}.png")

# V1: full briefing -> timetable, track, storylines
slide_t(1,"ABU DHABI BRIEFING: ALL SESSION TIMES FOR THE FINALE",s_sched,"Weekend timetable in four time zones.","Race on Sunday at 13:00 UTC, 17:00 in Abu Dhabi.","SWIPE >>>","1_1")
slide_t(2,"YAS MARINA: 58 LAPS, 5.281 KM, SOFTEST TYRES",s_track,"Circuit facts and tyre choice.","Pirelli brings C3, C4 and C5 for the last race of 2026.","SWIPE >>>","1_2")
slide_t(3,"THREE THINGS STILL TO SETTLE IN THE FINAL RACE",s_lines,"What's left to race for.","Both titles are decided, the places behind are not.","FOLLOW","1_3")
# V2: record -> P3 fight -> race times
slide(1,"ANTONELLI CAN EQUAL HAMILTON'S MERCEDES RECORD",s_record,"Most wins in a season for Mercedes.","Ten wins so far. Hamilton won 11 in four seasons.","SWIPE >>>","2_1")
slide(2,"RUSSELL, HAMILTON, NORRIS: 8 POINTS FOR P3",s_p3,"Drivers' standings before Abu Dhabi.","Hamilton and Norris are split by one point.","SWIPE >>>","2_2")
slide(3,"LIGHTS OUT SUNDAY 17:00 IN ABU DHABI, 13:00 UTC",s_times,"Race start in seven time zones.","Qualifying on Saturday at 14:00 UTC.","FOLLOW","2_3")
# V3: team tie -> track -> timetable
slide(1,"RED BULL AND MCLAREN LEVEL ON 456 POINTS",s_cons,"Constructors' standings before Abu Dhabi.","The last race decides third place.","SWIPE >>>","3_1")
slide(2,"YAS MARINA: 58 LAPS UNDER THE LIGHTS",s_track,"Circuit facts and tyre choice.","Softest Pirelli range: C3, C4 and C5.","SWIPE >>>","3_2")
slide(3,"ABU DHABI: EVERY SESSION, EVERY TIME",s_sched,"Weekend timetable in four time zones.","No sprint at the season finale.","FOLLOW","3_3")
names=[f"{v}_{i}" for v in "123" for i in "123"]
sh=Image.new("RGB",(3*550+10,3*685+10),(60,60,60))
for k,n in enumerate(names): sh.paste(Image.open(f"{OUT}/{n}.png").resize((540,675)),(10+(k%3)*550,10+(k//3)*685))
sh.save(f"{OUT}/sheet.png"); print("done")
