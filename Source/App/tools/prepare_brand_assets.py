from pathlib import Path
from statistics import median
from PIL import Image
import math

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SOURCE = ASSETS / "context-logo-new.webp"
OUTPUT = ASSETS / "context-logo-outline.png"
PALETTE = ASSETS / "brand-palette.css"

if not SOURCE.is_file():
    raise SystemExit(f"Missing source logo: {SOURCE}")

image = Image.open(SOURCE).convert("RGBA")
width, height = image.size
patch = max(2, min(width, height) // 40)
samples = []
for left, top in ((0, 0), (width-patch, 0), (0, height-patch), (width-patch, height-patch)):
    for pixel in image.crop((left, top, left+patch, top+patch)).getdata():
        if pixel[3] > 200:
            samples.append(pixel[:3])
if not samples:
    samples = [pixel[:3] for pixel in image.getdata() if pixel[3] > 200][:1000]
if not samples:
    raise SystemExit("Logo has no opaque pixels from which to derive its background colour.")

background = tuple(round(median(channel)) for channel in zip(*samples))
pixels = image.load()
alpha_image = Image.new("L", image.size, 0)
alpha_pixels = alpha_image.load()
for y in range(height):
    for x in range(width):
        r, g, b, original_alpha = pixels[x, y]
        distance = max(abs(r-background[0]), abs(g-background[1]), abs(b-background[2]))
        # Remove the black field while retaining anti-aliased coloured outline pixels.
        alpha = max(0, min(255, round((distance-12) * 255 / 30)))
        alpha_pixels[x, y] = round(alpha * original_alpha / 255)

bounds = alpha_image.point(lambda value: 255 if value > 8 else 0).getbbox()
if not bounds:
    raise SystemExit("Background removal produced an empty logo.")
left, top, right, bottom = bounds
pad = max(8, round(min(width, height) * 0.035))
bounds = (max(0, left-pad), max(0, top-pad), min(width, right+pad), min(height, bottom+pad))
image.putalpha(alpha_image)
image = image.crop(bounds)
image.save(OUTPUT, format="PNG", optimize=True)
brand_black = "#{:02x}{:02x}{:02x}".format(*background)
PALETTE.write_text(
    f":root{{--brand-black:{brand_black};--bg:{brand_black}}}\\n",
    encoding="utf-8"
)
with Image.open(OUTPUT) as result:
    alpha = result.getchannel("A")
    transparent = sum(1 for value in alpha.getdata() if value == 0)
    if transparent == 0:
        raise SystemExit("Generated logo has no transparent background pixels.")
    print({
        "source": SOURCE.name,
        "output": OUTPUT.name,
        "source_size": [width, height],
        "output_size": list(result.size),
        "brand_black": brand_black,
        "transparent_pixels": transparent,
        "bytes": OUTPUT.stat().st_size
    })
