"""Ferrari 2026 long-form - the title page (shared by chapter 0 and the wipe into chapter 1)."""
import os, sys, math
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "shorts", "engine")); sys.path.insert(0, os.path.join(HERE, ".."))
import sb_v3 as SB, topview as TV
from topview import text, text_w, B
W, H = 1920, 1080
RED, YEL = SB.TEAM["Ferrari"], SB.HAMC
ease = lambda u: 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, u)))
def ctext(im, cx, y, s, p, col, font="ps2p"): text(im, cx, y, s, p, col, font, anchor="c", shadow=None)

def title_page(t):
    """title page t seconds after the wipe started (build starts at 0.9 s)"""
    page = SB.bg(); d = ImageDraw.Draw(page)
    # title build
    tt = t - 0.9
    if tt > 0:
        s = "FERRARI 2026"; n = min(len(s), int(tt / 0.06) + 1); ctext(page, W // 2, 170, s[:n], 12, B["ink"])
    if tt > 1.0:
        u = ease((tt - 1.0) / 0.4); w = text_w("THE TURBO GAMBLE", 7) + 80; ww = int(w * u)
        d.rectangle([W // 2 - ww // 2, 330, W // 2 + ww // 2, 450], fill=B["acc"])
        if u >= 1: ctext(page, W // 2, 356, "THE TURBO GAMBLE", 7, B["paper"])
    for k, (code, x, col) in enumerate((("LEC", 760, RED), ("HAM", 1160, YEL))):
        u = ease((tt - 1.8 - 0.25 * k) / 0.6)
        if u > 0:
            spr = TV.car_image("Ferrari", 12); y = int(520 + (1 - u) * 600)
            page.paste(spr, (x - spr.width // 2, y), spr)
            if u >= 1:
                ctext(page, x, 760, code, 5, B["ink"]); d.rectangle([x - 50, 820, x + 50, 828], fill=col)
    if tt > 3.1:      # (Marius, 11 Dec: no tagline, "season review in data" big)
        s = "A SEASON REVIEW IN DATA"; n = min(len(s), int((tt - 3.1) / 0.04) + 1); ctext(page, W // 2, 872, s[:n], 6, B["acc"])
    if tt > 4.3: ctext(page, W // 2, 960, "23 GRANDS PRIX", 3, B["ink"])
    text(page, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    return page

def race_card(t, country, sub, flag_key):
    """title card before a top-view start (Marius 14 Dec): big pixel flag, COUNTRY, green 'RACE START' box, one line of context;
    builds up in ~1.2 s, text centred"""
    import flags as FL
    page = SB.bg(); d = ImageDraw.Draw(page)
    u = ease(t / 0.35)
    if u > 0:
        f = FL.flag(flag_key, 14); fw = int(f.width * (0.7 + 0.3 * u)); f = f.resize((fw, int(f.height * fw / f.width)), Image.NEAREST)
        page.paste(f, (W // 2 - f.width // 2, 300 - f.height // 2), f)
    if t > 0.3:
        n = min(len(country), int((t - 0.3) / 0.05) + 1); ctext(page, W // 2, 470, country[:n], 10, B["ink"])
    if t > 0.8:
        w = text_w("RACE START", 6) + 80; uu = ease((t - 0.8) / 0.3); ww = int(w * uu)
        d.rectangle([W // 2 - ww // 2, 640, W // 2 + ww // 2, 740], fill=B["acc"])
        if uu >= 1: ctext(page, W // 2, 664, "RACE START", 6, B["paper"])
    if t > 1.2: ctext(page, W // 2, 800, sub, 3, B["mute"], "silk")
    text(page, W - 60, H - 56, "THE PIXEL PADDOCK", 2, B["rule"], "silk", anchor="r", shadow=None)
    return page
