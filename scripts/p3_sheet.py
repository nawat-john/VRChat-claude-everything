"""Contact sheets of the P3 renders. usage: python scripts/p3_sheet.py work/p3/outdir"""
import glob, os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; load = lambda p: (lambda i: Image.alpha_composite(Image.new("RGBA", i.size, "white"), i).convert("RGB"))(Image.open(p).convert("RGBA"))
def sheet(files, cols, out, w):
    ims = [load(f) for f in files]; h = w * ims[0].height // ims[0].width; S = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h), "white"); D = ImageDraw.Draw(S)
    for i, (f, im) in enumerate(zip(files, ims)): S.paste(im.resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h)); D.text((i % cols * w + 6, i // cols * h + 4), os.path.basename(f)[:-4], fill="red")
    S.save(f"{d}/{out}.png")
P = [f for p in "tpose relax arms_up sit squat walk twist tilt".split() for f in (f"{d}/{p}_{v}.png" for v in "fqsb") if os.path.exists(f)]
if P: sheet(P[:16], 4, "poses1", 500); sheet(P[16:], 4, "poses2", 500)
F = sorted(glob.glob(d + "/face_*.png")); A = sorted(glob.glob(d + "/veil_?*.png") + glob.glob(d + "/ears_?.png"))
if F: sheet(F, 6, "faces", 320)
if A: sheet(A, 4, "accessories", 600)
Z = sorted(glob.glob(d + "/zoom*.png"))
if Z: sheet(Z, 4, "joints", 600)
