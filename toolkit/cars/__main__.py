import sys, os
from PIL import Image, ImageDraw, ImageFont
from . import sprite, teams, HERE
season = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
T = list(teams(season)); cell = 180
im = Image.new("RGB", (cell * 6, cell * 2 + 40), (20, 18, 15)); d = ImageDraw.Draw(im)
for i, t in enumerate(T):
    s = sprite(t, season, scale=7); x, y = (i % 6) * cell, (i // 6) * cell
    im.paste(s, (x + (cell - s.width) // 2, y + 6), s); d.text((x + 10, y + cell - 24), t.upper(), fill=(236, 227, 207))
out = os.path.join(HERE, f"{season}_top.png"); im.save(out); print(out)
