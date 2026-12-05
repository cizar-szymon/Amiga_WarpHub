"""python tools/make_default_tile.py

The default game tile from the 16:9 AI picture: the frame of the window kept
whole (title bar, rust borders), the inside scaled with its own proportions and
the gap above / below it filled with the reflected edge of the inside."""
from PIL import Image, ImageOps

import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'private', 'Gra_kafelek.jpeg')     # the user's AI picture (not in git)
DST = os.path.join(HERE, 'amiga', 'icon', 'WarpHub-mygame.png')

im = Image.open(SRC).convert("RGB")
w, h = im.size                       # 1376 x 768
L, R, T, B = 31, 1343, 30, 744       # the inside of the window
H = h
W = round(H * 224 / 140)             # 1229
out = Image.new("RGB", (W, H))

# title bar: "Workbench" on the left and the gadgets on the right unscaled, the middle stretched
left, right = 560, 150
bar = im.crop((0, 0, w, T))
out.paste(bar.crop((0, 0, left, T)), (0, 0))
out.paste(bar.crop((w - right, 0, w, T)), (W - right, 0))
mid = bar.crop((left, 0, w - right, T)).resize((W - left - right, T), Image.LANCZOS)
out.paste(mid, (left, 0))
# bottom border: stretched (a texture); side borders unscaled
out.paste(im.crop((0, B, w, h)).resize((W, h - B), Image.LANCZOS), (0, B))
out.paste(im.crop((0, T, L, B)), (0, T))
out.paste(im.crop((R, T, w, B)), (W - (w - R), T))

# the inside, own proportions, centred; the gaps: its edge rows reflected
iw = W - L - (w - R)
ih = B - T
inside = im.crop((L, T, R, B))
sh = round(inside.height * iw / inside.width)
small = inside.resize((iw, sh), Image.LANCZOS)
gap = ih - sh
top = gap // 2
box = Image.new("RGB", (iw, ih))
box.paste(small, (0, top))
box.paste(ImageOps.flip(small.crop((0, 0, iw, top))), (0, 0))
bot = gap - top
box.paste(ImageOps.flip(small.crop((0, sh - bot, iw, sh))), (0, top + sh))
out.paste(box, (L, T))

tile = out.resize((224 * 4, 140 * 4), Image.LANCZOS).resize((224, 140), Image.LANCZOS)
tile.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(DST, optimize=True)

print(DST, W, H, iw, sh, gap)
