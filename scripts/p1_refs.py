"""P1: cut front / side / back figures out of breakdown.png, build silhouette masks, and write zoomed crops with a metric grid.
Scale: 300 px = 1 m, sole at y=487 -> the figure is 1.50 m to the top of the hair. Output: work/p1/refs/"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work/p1/refs"); os.makedirs(OUT, exist_ok=True)
PPM, FLOOR = 300, 487
# view: (x range, y range, x of the body axis). The axis of the side view is the ankle / ear line.
VIEWS = {"front": ((8, 270), (30, 492), 138.5), "side": ((262, 528), (30, 492), 340.0), "back": ((432, 692), (30, 492), 561.5)}
im = Image.open(os.path.join(ROOT, "breakdown.png")).convert("RGB")

def mask(a):
    """Figure = everything that is not connected to the near-white page."""
    page = a.min(-1) > 238
    lab, _ = ndi.label(page)
    border = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    m = ~np.isin(lab, border[border > 0])
    lab, n = ndi.label(m)                       # keep the figure, drop the neighbour's tail tip and label text
    size = ndi.sum(m, lab, range(1, n + 1))
    return lab == 1 + int(np.argmax(size))

if __name__ == "__main__":
    for v, ((x0, x1), (y0, y1), cx) in VIEWS.items():
        c = im.crop((x0, y0, x1, y1)); m = mask(np.asarray(c))
        c.save(f"{OUT}/{v}.png"); Image.fromarray((m * 255).astype("uint8")).save(f"{OUT}/{v}_mask.png")
        k = 4; g = c.resize((c.width * k, c.height * k), Image.LANCZOS); d = ImageDraw.Draw(g)
        for i in range(-20, 21):                # 5 cm grid, labels in cm
            x = (cx + i * .05 * PPM - x0) * k
            d.line([(x, 0), (x, g.height)], fill=(0, 120, 255) if i % 2 == 0 else (170, 210, 255), width=2 if i == 0 else 1)
            if i % 2 == 0:
                for yy in (2, 900): d.text((x + 2, yy), str(i * 5), fill=(0, 60, 200))
        for i in range(0, 32):
            y = (FLOOR - i * .05 * PPM - y0) * k
            d.line([(0, y), (g.width, y)], fill=(255, 90, 0) if i % 2 == 0 else (255, 205, 170), width=1)
            if i % 2 == 0:
                for xx in (2, g.width - 30): d.text((xx, y - 11), str(i * 5), fill=(200, 40, 0))
        g.save(f"{OUT}/{v}_grid.png")
        ys, xs = np.nonzero(m)
        print(v, g.size, "z", round((FLOOR - ys.max() - y0) / PPM, 3), round((FLOOR - ys.min() - y0) / PPM, 3), "x", round((xs.min() + x0 - cx) / PPM, 3), round((xs.max() + x0 - cx) / PPM, 3))
    for v in VIEWS:
        g = Image.open(f"{OUT}/{v}_grid.png"); g.crop((0, 0, g.width, 1000)).save(f"{OUT}/{v}_top.png"); g.crop((0, 860, g.width, g.height)).save(f"{OUT}/{v}_bot.png")
