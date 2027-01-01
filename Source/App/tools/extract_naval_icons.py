"""Cut the 39 owner-supplied icons out of the reference sheets. Artwork is not redrawn."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
SHEETS = ROOT / "Docs/Design/icon-sources/naval"
OUT = ROOT / "assets/icons/naval"
# Per sheet: rows of (top, bottom) art bands, and the ids in reading order, left to right.
LAYOUT = {
    1: [((180, 345), "spaceport aircraft-carrier cruiser destroyer frigate"),
        ((460, 625), "corvette amphibious-assault-ship landing-helicopter-dock landing-platform-dock landing-ship")],
    2: [((170, 325), "offshore-patrol-vessel patrol-boat fast-attack-craft missile-boat coastal-defence-vessel"),
        ((450, 605), "minehunter minesweeper minelayer mcm-support-vessel fleet-replenishment-ship")],
    3: [((108, 246), "naval-oiler cargo-supply-ship repair-vessel salvage-vessel naval-tug"),
        ((325, 462), "submarine-support-vessel intelligence-vessel sigint-vessel hydrographic-survey-vessel oceanographic-research-vessel"),
        ((530, 690), "training-vessel hospital-ship icebreaker nuclear-attack-submarine ballistic-missile-submarine")],
    4: [((112, 302), "guided-missile-submarine diesel-electric-submarine"),
        ((420, 692), "aip-submarine strike-group")],
}
# Icons whose white areas are part of the drawing: only the outer background is removed.
KEEP_WHITE = {"hospital-ship"}


def cut(cell: np.ndarray, keep_white: bool) -> Image.Image:
    rgb = cell.astype(float)
    distance = (255 - rgb).max(axis=2)
    alpha = np.clip((distance - 12) / 80, 0, 1)
    if keep_white:
        labels, _ = ndimage.label(distance < 40)
        edge = set(labels[0]) | set(labels[-1]) | set(labels[:, 0]) | set(labels[:, -1])
        outside = np.isin(labels, list(edge - {0}))
        alpha = np.where(outside, alpha, 1.0)
    colour = rgb.copy()
    soft = (alpha > 0) & (alpha < 1)
    colour[soft] = np.clip(255 - (255 - rgb[soft]) / alpha[soft, None], 0, 255)
    image = Image.fromarray(np.dstack([colour, alpha * 255]).astype("uint8"), "RGBA")
    return image.crop(image.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for sheet, rows in LAYOUT.items():
        pixels = np.array(Image.open(SHEETS / f"sheet{sheet}.jpeg").convert("RGB"))
        width = pixels.shape[1]
        for (top, bottom), names in rows:
            ids = names.split()
            for column, name in enumerate(ids):
                cell = pixels[top:bottom, column * width // len(ids):(column + 1) * width // len(ids)]
                art = cut(cell, name in KEEP_WHITE)
                side = max(art.size) + 8
                square = Image.new("RGBA", (side, side))
                square.paste(art, ((side - art.width) // 2, (side - art.height) // 2))
                square.save(OUT / f"{name}.png")
                manifest[name] = {"file": f"{name}.png", "source_sheet": sheet}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
