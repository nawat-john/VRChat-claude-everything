"""python scripts/p1_crops.py [renderdir]: per-region strips for the critic: breakdown | character-sheet | our render -> <renderdir>/crops/."""
import os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "work/p1/render"); os.makedirs(f"{R}/crops", exist_ok=True)
AX = {"front": 138.5 - 8, "side": 340 - 262, "back": 561.5 - 432}
SHEET = {"front": (370, 30), "side": (655, 30)}              # axis x, hair-top y; 432 px per metre, hair top at z 1.507
REG = {"head": (1.21, 1.52, -.19, .19), "hair": (.95, 1.52, -.30, .30), "torso": (.96, 1.24, -.17, .17), "arm": (.76, 1.22, .06, .44), "skirt": (.67, 1.02, -.31, .31), "legs": (.0, .73, -.17, .17), "shoes": (-.01, .31, -.16, .16)}
sheet = Image.open(f"{ROOT}/character-sheet.png").convert("RGB"); H = 900
for v, ax in AX.items():
    ref = Image.open(f"{ROOT}/work/p1/refs/{v}.png").convert("RGB"); g = Image.open(f"{R}/{v}.png"); ren = Image.new("RGBA", g.size, "white"); ren.alpha_composite(g)
    for n, (z0, z1, x0, x1) in REG.items():
        if v == "side":
            if n == "arm": continue
            x0, x1 = (-.17, .33) if n in ("head", "hair") else (-.28, .30) if n == "skirt" else (x0, x1)
        box = lambda a, top, s: tuple(round(q) for q in (a + x0 * s, top - z1 * s, a + x1 * s, top - z0 * s))
        ims = [ref.crop(box(ax, 457, 300))]
        if v in SHEET:
            a, t = SHEET[v]; b = box(a, t + 1.507 * 432, 432)
            if b[3] < sheet.height + 60: ims.append(sheet.crop(b))
        ims.append(ren.convert("RGB").crop(box(ax * 3, 457 * 3, 900)))
        ims = [i.resize((round(i.width * H / i.height), H), Image.LANCZOS) for i in ims]
        s = Image.new("RGB", (sum(i.width for i in ims) + 20 * len(ims), H), "gray"); x = 0
        for i in ims: s.paste(i, (x, 0)); x += i.width + 20
        s.save(f"{R}/crops/{v}_{n}.png")
