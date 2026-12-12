"""python scripts/p1_zoom.py PART VIEW a b z0 z1: character-sheet | breakdown turnaround | our part, same scale, enlarged -> parts/PART/zoom.png"""
import sys
from PIL import Image
from p1_parts import PARTS, ROOT
part, v, *q = sys.argv[1:]; a, b, z0, z1 = map(float, q); H = 900; R = f"{ROOT}/work/p1/parts/{part}"
_, pz0, pz1, hw, y0, _y1, _b = PARTS[part]; k = 1000 / (pz1 - pz0); left = y0 if v == "side" else -hw
g = Image.open(f"{R}/{v}.png").convert("RGBA"); w = Image.new("RGBA", g.size, "white"); w.alpha_composite(g)
ims = [w.convert("RGB").crop((round((a - left) * k), round((pz1 - z1) * k), round((b - left) * k), round((pz1 - z0) * k)))]
ax = {"front": 130.5, "side": 78, "back": 129.5}[v]
ims.insert(0, Image.open(f"{ROOT}/work/p1/refs/{v}.png").convert("RGB").crop((round(ax + a * 300), round(457 - z1 * 300), round(ax + b * 300), round(457 - z0 * 300))))
if v != "back": c = {"front": 370, "side": 655}[v]; ims.insert(0, Image.open(f"{ROOT}/character-sheet.png").convert("RGB").crop((round(c + a * 432), round(30 + (1.507 - z1) * 432), round(c + b * 432), round(30 + (1.507 - z0) * 432))))
ims = [i.resize((round(H * (b - a) / (z1 - z0)), H), Image.LANCZOS) for i in ims]
W = Image.new("RGB", (sum(i.width + 10 for i in ims), H), "gray"); x = 0
for i in ims: W.paste(i, (x, 0)); x += i.width + 10
W.save(f"{R}/zoom.png")
