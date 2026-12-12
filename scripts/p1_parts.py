"""The parts of the model, one per drawing in breakdown.png. Each is fixed and judged alone, then everything is assembled.
python scripts/p1_parts.py NAME [outdir]  builds the sheet from the renders of  p1_render.py part NAME  (scripts/p1_part.sh runs both)."""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLEATS = 14
APRON = {-1: [(1.0, .062), (.95, .087), (.90, .109), (.84, .131), (.786, .146)], 1: [(1.0, .060), (.95, .082), (.90, .104), (.885, .111), (.870, .117)]}      # (z, half width), front and back; shared by the mesh and the painter
def pleat_phase(a):
    """Skirt angle (front = -90 degrees) -> pleat phase: 0 on a crest, pi in a valley, a little uneven like real cloth. Shared by the mesh and the painter."""
    import numpy as np
    b = a + math.pi / 2; return PLEATS * b + .9 * np.sin(2 * b) + .70 * np.sin(5 * b) + .42 * np.sin(9 * b)
def pleat_rise(phase, t):
    """How far a fold is open at height t (0 waist, 1 hem). The top is broad, nearly smooth panels: every other fold is a shallow crease from the waist, the rest start just above the ruffle."""
    import numpy as np
    k = np.clip((t - .56) / .30, 0, 1); k = k * k * (3 - 2 * k); return k + (1 - k) * .40 * np.clip(.5 + np.sin(phase / 2), 0, 1) * np.clip(t / .12, 0, 1)
# name: object prefixes, height range z0 z1, front half width, side y0 y1, breakdown.png boxes
PARTS = {
    "head": (("Head", "Ear_", "Neck", "Eye", "Iris", "Lash", "Brow", "Mouth"), 1.20, 1.49, .16, -.14, .14, [(728, 378, 960, 492), (985, 388, 1092, 440), (995, 480, 1308, 500)]),
    "bangs": (("Wing", "HairLoopIn", "Bang"), 1.22, 1.52, .19, -.16, .20, [(733, 38, 855, 130)]),
    "sidelocks": (("SideLock",), 1.20, 1.42, .20, -.14, .14, [(868, 38, 950, 128)]),
    "earlocks": (("EarLock", "HairClip"), 1.18, 1.46, .30, -.05, .25, [(955, 38, 1062, 128), (1108, 45, 1242, 132)]),
    "backhair": (("HairCap", "HairUnder", "Back", "SideA", "SideB", "SideC", "SideTop", "SideVeil", "Tip"), .99, 1.52, .28, -.08, .32, [(730, 160, 895, 305)]),
    "pinkhair": (("HairInner", "InTip"), .94, 1.33, .22, -.02, .24, [(928, 185, 1088, 302)]),
    "hair": (("Wing", "HairLoopIn", "Bang", "SideLock", "EarLock", "HairClip", "HairCap", "HairUnder", "Back", "SideA", "SideB", "SideC", "SideTop", "SideVeil", "Tip", "HairInner", "InTip", "Horn", "Head", "Ear_", "Neck", "Eye", "Iris", "Lash", "Brow", "Mouth"), .94, 1.52, .29, -.14, .32, [(733, 38, 855, 130), (730, 160, 895, 305)]),
    "horns": (("Horn",), 1.36, 1.50, .19, .02, .16, [(50, 538, 570, 602)]),
    "tail": (("Tail",), .14, .92, .20, 0, .65, [(65, 660, 575, 730), (65, 742, 575, 800)]),
    "blouse": (("Torso", "Collar", "Flap", "Bow", "Button", "Bell", "Strap"), .97, 1.26, .15, -.16, .10, [(615, 545, 748, 642), (750, 545, 885, 642), (630, 705, 712, 755), (1040, 572, 1122, 685)]),
    "sleeves": (("Arm", "Cuff", "Hand"), .74, 1.24, .44, -.12, .12, [(885, 548, 1008, 640), (848, 882, 958, 962)]),
    "skirt": (("Skirt", "Apron", "Frill", "UnderSkirt", "Belt"), .67, 1.08, .31, -.28, .28, [(712, 684, 876, 804), (878, 690, 1036, 804), (632, 848, 815, 930)]),
    "legs": (("Leg", "Hips", "Shoe", "Heel"), -.01, .90, .15, -.14, .10, [(1005, 862, 1108, 1112), (1165, 885, 1282, 960)]),
}

if __name__ == "__main__":
    from PIL import Image
    name = sys.argv[1]; R = os.path.join(ROOT, sys.argv[2] if len(sys.argv) > 2 else f"work/p1/parts/{name}")
    _, z0, z1, hw, y0, y1, boxes = PARTS[name]; H = 520; G = 16
    brk, sht = (Image.open(f"{ROOT}/{f}.png").convert("RGB") for f in ("breakdown", "character-sheet"))
    fit = lambda im, h=H: im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
    def flat(p): a = Image.open(p).convert("RGBA"); b = Image.new("RGBA", a.size, "white"); b.alpha_composite(a); return b.convert("RGB")
    V = {"front": (138.5 - 8, -hw, hw), "side": (340 - 262, y0, y1), "back": (561.5 - 432, -hw, hw)}; S = {"front": 370, "side": 655}
    turn = [fit(Image.open(f"{ROOT}/work/p1/refs/{v}.png").convert("RGB").crop(tuple(round(q) for q in (ax + a * 300, 457 - z1 * 300, ax + b * 300, 457 - z0 * 300)))) for v, (ax, a, b) in V.items()]
    sheet = [sht.crop(tuple(round(q) for q in (S[v] + V[v][1] * 432, 30 + (1.507 - z1) * 432, S[v] + V[v][2] * 432, 30 + (1.507 - z0) * 432))) for v in S] if z0 > .3 else []
    rows = [turn, [flat(f"{R}/{v}.png") for v in V], [fit(i) for i in sheet] + [fit(brk.crop(b), min(H, round(900 * (b[3] - b[1]) / (b[2] - b[0])))) for b in boxes], [flat(f"{R}/{v}.png") for v in ("q_front", "q_back")] + [flat(f"{R}/context.png")]]
    rows[1] = [fit(i) for i in rows[1]]; rows[3] = [fit(i) for i in rows[3]]
    W = max(sum(i.width + G for i in r) for r in rows); out = Image.new("RGB", (W, (H + G) * 4), "gray")
    for k, r in enumerate(rows):
        x = 0
        for i in r: out.paste(i, (x, k * (H + G))); x += i.width + G
    out.save(f"{R}/sheet.png"); print(f"{R}/sheet.png", out.size)
