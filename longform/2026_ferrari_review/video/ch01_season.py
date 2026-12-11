"""Ferrari 2026 long-form - chapter 1 "The season" (1920x1080, 30 fps).
1) a Ferrari drives across and pulls the chapter in (wipe from the last title frame)
2) hook: "23" counts up, one race flag per count
3) hero chart: constructors' points round by round (GP + sprints, Jolpica = FIA classification), built up step by step:
   tab/title, axes, then the lines draw round by round with a flag popping in under each round, live values at the line heads,
   all 11 teams (Mercedes / Ferrari coloured, rest grey); the lines pause at each Ferrari win with a callout naming the winner,
   then the end labels get their positions, Ferrari's P2 is framed + callout, then "-191" (whole season shown, Marius 11 Dec)
Usage: python3 ch01_season.py [still|video] [out_dir]"""
import os, sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "shorts", "engine")); sys.path.insert(0, os.path.join(HERE, ".."))
MODE = sys.argv[1] if len(sys.argv) > 1 else "still"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
import sb_v3 as SB, topview as TV, flags as FL, music
from topview import text, text_w, B
W, H, FPS = 1920, 1080, 30
ease = lambda u: 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, u)))
def ctext(im, cx, y, s, p, col, font="ps2p"): text(im, cx, y, s, p, col, font, anchor="c", shadow=None)

# ---- data: cumulative constructors' points after each round (GP + sprint)
cum, OUTR = {}, []
for r in range(1, 24):
    for f, k in ((f"res_{r}.json", "Results"), (f"spr_{r}.json", "SprintResults")):
        Rr = SB._j(f)["RaceTable"]["Races"]
        for x in (Rr[0].get(k, []) if Rr else []): c = x["Constructor"]["name"]; cum[c] = cum.get(c, 0) + float(x["points"])
    OUTR.append(dict(cum))
FIN = dict(OUTR[-1])                                                     # all 11 teams
TEAMS = sorted(FIN, key=lambda n: (n in ("Mercedes", "Ferrari"), FIN[n]))   # muted first, Mercedes + Ferrari drawn on top
POS = {n: i + 1 for i, n in enumerate(sorted(FIN, key=lambda n: -FIN[n]))}
LABELLED = ("Mercedes", "Ferrari", "Red Bull", "McLaren")
assert POS["Ferrari"] == 2
assert (FIN["Mercedes"], FIN["Ferrari"]) == (736, 545), FIN            # = final FIA standings (storyboard data)
GAP = int(FIN["Mercedes"] - FIN["Ferrari"])

# ---- timeline (seconds)
T_WIPE, T_HOOK, T_PAGE = 1.0, 4.6, 1.6         # wipe, hook "23", page + axes build
RND = 0.5                                       # seconds per round while the lines draw
WINS = {7: ("WIN 1 OF 2", "BARCELONA GP (R7)", "LEWIS HAMILTON", SB.HAMC, "HAM"),        # Jolpica res_7 / res_9 winners
        9: ("WIN 2 OF 2", "BRITISH GP (R9)", "CHARLES LECLERC", SB.TEAM["Ferrari"], "LEC")}
PAUSE = 3.4                                     # the lines stop at each Ferrari win
T_LINES = 22 * RND + len(WINS) * PAUSE + 0.6
T_WINS, T_GAP = 3.6, 6.0                        # P2 moment, then "-191" + final hold
def p_at(tl):
    """fractional round reached tl seconds after the lines start, holding PAUSE at each win; also returns the win being shown"""
    r = 1.0
    for w in sorted(WINS):
        need = (w - r) * RND
        if tl < need: return r + tl / RND, None
        tl -= need; r = w
        if tl < PAUSE: return r, (w, tl)
        tl -= PAUSE
    return min(23.0, r + tl / RND), None
def t_of_round(rr):
    """lines time at which round rr is reached (start of its pause)"""
    return (rr - 1) * RND + sum(PAUSE for w in WINS if w < rr)
TOTAL = T_WIPE + T_HOOK + T_PAGE + T_LINES + T_WINS + T_GAP
t_hook0 = T_WIPE; t_page0 = t_hook0 + T_HOOK; t_lines0 = t_page0 + T_PAGE; t_wins0 = t_lines0 + T_LINES; t_gap0 = t_wins0 + T_WINS

X0, X1, Y0, Y1 = 260, 1520, 290, 860
fx = lambda r: X0 + (r - 1) / 22 * (X1 - X0); fy = lambda v: Y1 - v / 800 * (Y1 - Y0)
def val(name, p):
    """cumulative points at fractional round p (1..23), linear between rounds"""
    i = int(math.floor(p)); f = p - i
    a = OUTR[i - 1].get(name, 0); b = OUTR[min(i, 22)].get(name, 0)
    return a + (b - a) * f

def callout_c(im, cx, y, lines, col, u=1.0, cols=None):
    """callout box, text centred, pops in (u 0..1)"""
    ws = [text_w(l, 5 if i == 0 else 3, "ps2p" if i == 0 else "silk") for i, l in enumerate(lines)]
    w = max(ws) + 60; h = 40 + 56 + 42 * (len(lines) - 1); k = 0.6 + 0.4 * ease(u)
    d = ImageDraw.Draw(im); bw, bh = w * k, h * k
    d.rectangle([cx - bw / 2, y + (h - bh) / 2, cx + bw / 2, y + (h + bh) / 2], fill=B["paper"], outline=col, width=5)
    if u >= 1:
        ctext(im, cx, y + 22, lines[0], 5, col)
        for i, l in enumerate(lines[1:]): ctext(im, cx, y + 22 + 62 + 42 * i, l, 3, (cols or {}).get(i + 1, B["ink"]), "silk")
    return cx - w / 2, y, w, h

def page(t):
    """chapter page at scene time t (t >= t_page0)"""
    im = SB.bg(); d = ImageDraw.Draw(im); tp = t - t_page0
    # tab, title, subtitle, source appear in turn
    tab = "01  THE SEASON"; tw = text_w(tab, 3, "silk") + 40; u = ease(tp / 0.3)
    d.rectangle([60, 50, 60 + tw * u, 100], fill=SB.SEC[0])
    if u >= 1: text(im, 80, 60, tab, 3, B["paper"], "silk", shadow=None)
    if tp > 0.3:
        s = "CONSTRUCTORS' POINTS, ROUND BY ROUND"; n = min(len(s), int((tp - 0.3) / 0.02) + 1); text(im, 60, 130, s[:n], 5, B["ink"], shadow=None)
    if tp > 0.9: text(im, 62, 200, "CUMULATIVE POINTS AFTER EACH OF THE 23 ROUNDS, GRANDS PRIX + SPRINTS", 3, B["mute"], "silk", shadow=None)
    text(im, 60, H - 56, "DATA: JOLPICA (FIA CLASSIFICATION). MATCHES THE FINAL FIA STANDINGS.", 2, B["mute"], "silk", shadow=None)
    text(im, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    # axes: grid lines grow from the left, labels pop
    ug = ease((tp - 0.6) / 0.8)
    for k, v in enumerate(range(0, 801, 200)):
        uu = ease((tp - 0.6 - 0.1 * k) / 0.6)
        if uu > 0: SB.grid_y(d, X0, X0 + (X1 - X0) * uu, fy(v))
        if uu >= 1: text(im, X0 - 20, fy(v) - 12, str(v), 2, B["mute"], "silk", anchor="r", shadow=None)
    if t < t_lines0: return im
    p, win = p_at(t - t_lines0)                                           # current round (fractional), win pause
    # flags: pop in under each round when the lines reach it
    for r in range(1, 24):
        if p >= r - 0.001:
            a = (t - t_lines0 - t_of_round(r)); dy = int(14 * (1 - ease(a / 0.25)))
            f = FL.flag(SB.COUNTRY[r], 3); im.paste(f, (int(fx(r) - f.width / 2), int(Y1 + 30 + dy)), f)
            if r in (1, 6, 12, 18, 23): text(im, fx(r), Y1 + 72, f"R{r}", 2, B["mute"], "silk", anchor="c", shadow=None)
    heads = []
    for name in TEAMS:
        hl = name in ("Mercedes", "Ferrari"); col = SB.TEAM[name] if hl else B["rule"]
        rs = [r for r in range(1, 24) if r <= p]
        pts = [(fx(r), fy(OUTR[r - 1].get(name, 0))) for r in rs]
        if p > rs[-1]: pts.append((fx(p), fy(val(name, p))))
        if len(pts) > 1: d.line(pts, fill=col, width=7 if hl else 3)
        if hl:
            for q in pts[:len(rs)]: d.rectangle([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=col)
        heads.append((name, val(name, p), pts[-1], hl))
    # live labels at the line heads (pushed apart, top to bottom)
    heads = [h for h in heads if h[0] in LABELLED]; heads.sort(key=lambda e: -e[1]); last = -99; done = t >= t_wins0
    for name, v, (x, y), hl in heads:
        y = max(y, last + 34); last = y; lab = f"{SB.SHORT.get(name, name.upper())} {int(round(v))}"
        if done: lab = f"P{POS[name]}  " + lab
        text(im, x + 24, y - 12, lab, 3 if hl else 2, B["ink"] if hl else B["mute"], "silk", shadow=None)
        if done and name == "Ferrari":                                     # P2 highlighted: red frame pops round the label
            a = ease((t - t_wins0) / 0.3); w_ = text_w(lab, 3, "silk") + 24; g = int(10 * (1 - a))
            d.rectangle([x + 12 - g, y - 22 - g, x + 12 + w_ + g, y + 22 + g], outline=SB.TEAM["Ferrari"], width=4)
            FER_LAB = (x + 12 + w_ - 34, y + 22)
    if p >= 22.99:
        sm = [n for n in FIN if n not in LABELLED]; top = max(FIN[n] for n in sm)
        text(im, fx(23) + 24, max(fy(top) - 6, 800), f"{len(sm)} OTHER TEAMS", 2, B["mute"], "silk", shadow=None)
    # Ferrari wins: ring pops when the line reaches the round
    for r, (l0, l1, l2, dc, code) in WINS.items():
        if p >= r:
            a = ease((t - t_lines0 - t_of_round(r)) / 0.3); rr = 16 + 14 * (1 - a)
            x, y = fx(r), fy(OUTR[r - 1]["Ferrari"]); d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=B["acc"], width=4)
            if not (win and win[0] == r): ctext(im, x, y + 26, code, 2, dc, "silk")          # winner stays as a small tag under the ring
    if win:                                                               # pause: callout with the winner, arrow onto the ring
        r, tw_ = win; l0, l1, l2, dc, code = WINS[r]; u = min(tw_ / 0.3, (PAUSE - tw_) / 0.25)
        x, y = fx(r), fy(OUTR[r - 1]["Ferrari"]); cx = x + 60
        bx, cy, cw, ch_ = callout_c(im, cx, 300, [l0, l1, l2], B["acc"], max(0, u), cols={2: dc})
        if u >= 1:
            a = ease((tw_ - 0.3) / 0.3); x0, y0 = x, cy + ch_; SB.arrow(d, x0, y0, x0, y0 + (y - 26 - y0) * a)
    if t >= t_wins0 and "FER_LAB" in locals():                            # P2 callout below the end labels, arrow up to Ferrari
        u = (t - t_wins0 - 0.3) / 0.3
        if u > 0:
            cx = 1700; bx, cy, cw, ch_ = callout_c(im, cx, 596, ["P2", "CONSTRUCTORS'", f"+{int(FIN['Ferrari'] - FIN['Red Bull'])} ON RED BULL"], SB.TEAM["Ferrari"], u)
            if u >= 1:
                a = ease((t - t_wins0 - 0.6) / 0.3); x1, y1 = FER_LAB[0], FER_LAB[1] + 4; x0 = min(x1, bx + cw - 20)
                SB.arrow(d, x0, cy, x0 + (x1 - x0) * a, cy + (y1 - cy) * a, col=SB.TEAM["Ferrari"])
    if t >= t_gap0:
        m, f = FIN["Mercedes"], FIN["Ferrari"]; xg = fx(23) - 30; a = ease((t - t_gap0) / 0.5)
        ym = fy(m); yf = ym + (fy(f) - ym) * a
        d.line([(xg, ym), (xg, yf)], fill=SB.TEAM["Ferrari"], width=4)
        for yy in (ym, yf): d.line([(xg - 10, yy), (xg + 10, yy)], fill=SB.TEAM["Ferrari"], width=4)
        if a >= 1:
            u = (t - t_gap0 - 0.5) / 0.3; cx = 900
            bx, cy, cw, ch_ = callout_c(im, cx, 290, [f"-{GAP}", "BEHIND MERCEDES", "AFTER 23 ROUNDS"], SB.TEAM["Ferrari"], u)
            if u >= 1:
                aa = ease((t - t_gap0 - 0.8) / 0.3); x0, y0 = bx + cw, cy + ch_ / 2; x1, y1 = xg - 14, (fy(m) + fy(f)) / 2
                SB.arrow(d, x0, y0, x0 + (x1 - x0) * aa, y0 + (y1 - y0) * aa, col=SB.TEAM["Ferrari"])
    return im

def hook(t):
    """'23' counts up, one flag per count in a row below; 'RACES' and the date span"""
    im = SB.bg(); th = t - t_hook0; n = max(1, min(23, int(th / 0.09) + 1))
    ctext(im, W // 2, 250, str(n), 30, B["ink"])
    xs = {r: W / 2 + (r - 12) * 66 for r in range(1, n + 1)}; SB.flag_row(im, xs, 620, 4)
    if n == 23 and th > 2.3:
        ctext(im, W // 2, 520, "RACES", 6, B["acc"])
    if th > 2.9: ctext(im, W // 2, 740, "MELBOURNE, 8 MARCH  -  ABU DHABI, 6 DECEMBER", 3, B["mute"], "silk")
    return im

TITLE_LAST = None
def title_last():
    global TITLE_LAST
    if TITLE_LAST is None:
        from ch00_title import title_page
        TITLE_LAST = title_page(99)
    return TITLE_LAST

def frame_at(t):
    if t < t_hook0:                                                        # wipe: Ferrari drives across, pulls the hook page in
        last = title_last(); nxt = hook(t_hook0); u = ease(t / T_WIPE)
        spr = TV.car_image("Ferrari", 10).rotate(-90, resample=Image.NEAREST, expand=True)
        x = int(-spr.width + u * (W + 2 * spr.width)); edge = max(0, min(W, x - spr.width // 2))
        im = last.copy(); im.paste(nxt.crop((0, 0, edge, H)), (0, 0))
        ImageDraw.Draw(im).rectangle([edge - 6, 0, edge, H], fill=SB.TEAM["Ferrari"])
        im.paste(spr, (x - spr.width, H // 2 - spr.height // 2), spr); return im
    if t < t_page0 - 0.4: return hook(t)
    if t < t_page0: return Image.blend(hook(t), page(t_page0), (t - (t_page0 - 0.4)) / 0.4)
    return page(t)

if __name__ == "__main__":
    if MODE == "still":
        for t in (t_lines0 + t_of_round(7) + 1.5, t_lines0 + t_of_round(9) + 1.5, t_wins0 + 2, TOTAL - 0.1): frame_at(t).save(f"{OUT}/c1_{t:05.2f}.png")
        print("total", TOTAL); sys.exit()
    tmp = f"{OUT}/ch01.tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)): ff.stdin.write(frame_at(i / FPS).tobytes())
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, f"{OUT}/ch01_video.mp4")
    song = music.song(TOTAL + 1, [(0, "title"), (t_hook0, "tension"), (t_lines0, "race"), (t_gap0, "finish")]); fx_ = np.zeros(len(song))
    def blip(t, m, du, v):
        n = int(du * music.SR); i0 = int(t * music.SR); tt = np.arange(n) / music.SR
        if i0 + n < len(fx_): fx_[i0:i0 + n] += np.sign(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * tt)) * v * np.exp(-tt * 8)
    for k in range(23): blip(t_hook0 + k * 0.09, 72 + k % 12, .04, .04)     # count-up
    blip(t_hook0 + 2.3, 84, .4, .08)                                         # RACES
    for r in range(2, 24): blip(t_lines0 + t_of_round(r), 76, .03, .025)    # each round
    for r in WINS:                                                          # wins: little fanfare
        for k, m in enumerate((79, 84, 88)): blip(t_lines0 + t_of_round(r) + k * .1, m, .2 if k < 2 else .5, .08)
    blip(t_wins0, 84, .08, .07); blip(t_wins0 + 0.3, 88, .3, .08); blip(t_gap0 + 0.5, 64, .5, .09)   # P2, -191
    mix = (song * 0.8 + fx_)[:int(TOTAL * music.SR)]
    with wave.open(f"{OUT}/ch01.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(music.SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/ch01_video.mp4", "-i", f"{OUT}/ch01.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{OUT}/ch01_season.tmp.mp4"], check=True)
    os.replace(f"{OUT}/ch01_season.tmp.mp4", f"{OUT}/ch01_season.mp4"); print("done", TOTAL)
