#!/usr/bin/env python3
"""Generate raw RGBA menu assets from official Hedgewars art (GFDL) and
DejaVuSans-Bold, so menu.py only needs core SDL2 via ctypes."""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "src/QTfrontend/res")
OUT = os.path.join(ROOT, "port/hedgewars/menu")
FONT = os.path.join(ROOT, "port/hedgewars/Data/Fonts/DejaVuSans-Bold.ttf")
os.makedirs(OUT, exist_ok=True)

# Background: official frontend Background.png (1024x768) -> 640x480
bg = Image.open(os.path.join(RES, "Background.png")).convert("RGBA")
bg = bg.resize((640, 480), Image.LANCZOS)
# Slight darken for text legibility
dark = Image.new("RGBA", bg.size, (10, 18, 38, 70))
bg.alpha_composite(dark)
bg.save(os.path.join(OUT, "background.png"))
open(os.path.join(OUT, "background.rgba"), "wb").write(bg.tobytes())

# Title logo scaled to width 380
title = Image.open(os.path.join(RES, "HedgewarsTitle.png")).convert("RGBA")
w = 260; h = round(title.height * w / title.width)
title = title.resize((w, h), Image.LANCZOS)
title.save(os.path.join(OUT, "title.png"))
open(os.path.join(OUT, "title.rgba"), "wb").write(title.tobytes())

# Font atlas: white glyphs, tinted at runtime with SDL_SetTextureColorMod
CHARS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
         "áéíóúñüÁÉÍÓÚÑÜ¡¿.,:;!?()[]<>«»·—-+/%'\"=x")
SIZES = [19, 26]
atlas_w = 1024
metrics = {}
# first pass to compute height
placed = []
x = y = 0; row_h = 0
for size in SIZES:
    font = ImageFont.truetype(FONT, size)
    for ch in CHARS:
        bbox = font.getbbox(ch)
        gw = bbox[2] - bbox[0] + 2; gh = bbox[3] - bbox[1] + 2
        if x + gw > atlas_w:
            x = 0; y += row_h + 2; row_h = 0
        placed.append((size, ch, x, y, gw, gh, bbox, font.getlength(ch)))
        x += gw + 2; row_h = max(row_h, gh)
    x = 0; y += row_h + 4; row_h = 0
atlas_h = y + 4
atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
draw = ImageDraw.Draw(atlas)
for size, ch, gx, gy, gw, gh, bbox, adv in placed:
    font = ImageFont.truetype(FONT, size)
    draw.text((gx + 1 - bbox[0], gy + 1 - bbox[1]), ch, font=font,
              fill=(255, 255, 255, 255))
    metrics.setdefault(str(size), {})[ch] = {
        "x": gx, "y": gy, "w": gw, "h": gh,
        "adv": round(adv, 2), "top": bbox[1]}
atlas.save(os.path.join(OUT, "font.png"))
open(os.path.join(OUT, "font.rgba"), "wb").write(atlas.tobytes())
meta = {"background": [640, 480], "title": [w, h],
        "font_atlas": [atlas_w, atlas_h], "glyphs": metrics}
json.dump(meta, open(os.path.join(OUT, "assets.json"), "w"),
          ensure_ascii=False)
print("bg 640x480 title", w, h, "atlas", atlas_w, atlas_h)
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(os.path.join(OUT, f)))
