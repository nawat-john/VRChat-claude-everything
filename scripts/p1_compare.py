"""python scripts/p1_compare.py [renderdir]: silhouette IoU per view and per height band, plus reference | render | overlay sheets."""
import os, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "work/p1/render"); REF = os.path.join(ROOT, "work/p1/refs")
BANDS = {"head+hair": (1.22, 1.52), "torso": (1.0, 1.22), "skirt": (.70, 1.0), "legs": (.0, .70)}
res = {}
for v, ax in {"front": 138.5 - 8, "side": 340 - 262, "back": 561.5 - 432}.items():
    ref = np.asarray(Image.open(f"{REF}/{v}_mask.png")) > 127; h, w = ref.shape
    got = np.asarray(Image.open(f"{R}/{v}_sil.png").resize((w, h), Image.BOX))[..., 3] > 127
    z = (457 - np.arange(h))[:, None] / 300; x = (np.arange(w)[None] - ax) / 300
    use = np.ones_like(ref)
    if v != "side":                          # the drawn tail curls sideways; ours rests straight behind, so compare legs only there
        use &= ~((z < .715) & (np.abs(x) > .112)) & ~((z < .70) & (np.abs(x) < .03))
        if v == "back": use &= z > .0; use &= ~((z < .74) & (x > -.005))
    iou = lambda m: (ref & got & m).sum() / max(1, ((ref | got) & m).sum())
    res[v] = {"all": iou(use), **{b: iou(use & (z >= a) & (z < c)) for b, (a, c) in BANDS.items()}}
    rgb = np.asarray(Image.open(f"{REF}/{v}.png").convert("RGB"))
    ov = np.full((h, w, 3), 255, "uint8"); ov[ref & got] = (205, 205, 205); ov[ref & ~got] = (230, 60, 60); ov[got & ~ref] = (50, 110, 235); ov[~use] = ov[~use] // 2 + 120
    ren = Image.open(f"{R}/{v}.png"); bg = Image.new("RGBA", ren.size, "white"); bg.alpha_composite(ren)
    K = 3; s = Image.new("RGB", (w * K * 3, h * K), "white")
    for i, im in enumerate((Image.fromarray(rgb).resize((w * K, h * K), Image.LANCZOS), bg.convert("RGB"), Image.fromarray(ov).resize((w * K, h * K), 0))): s.paste(im, (i * w * K, 0))
    s.save(f"{R}/cmp_{v}.png")
for v, r in res.items(): print(v, " ".join(f"{k}={x:.3f}" for k, x in r.items()))
print("MEAN IoU", round(float(np.mean([r["all"] for r in res.values()])), 3))
# one sheet with the free views on white
names = ("q_front", "q_back", "head_front", "head_q", "head_side", "head_back"); W = Image.new("RGB", (2700, 1800), "white")
for i, n in enumerate(names):
    im = Image.open(f"{R}/{n}.png"); im.thumbnail((900, 900)); W.paste(im, (i % 3 * 900 + (900 - im.width) // 2, i // 3 * 900), im)
W.save(f"{R}/views.png")
