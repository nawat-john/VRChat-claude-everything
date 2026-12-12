"""P1 evidence: matched ortho renders of work/p1/model.blend, silhouette IoU against breakdown.png, comparison sheets.
An outdir under work/p4 renders the accessories.
An outdir under work/p3 renders the stress poses and face keys of work/p3/rig.blend.
An outdir under work/p2 renders the painted model (work/p2/model_uv.blend) instead.
usage: sh scripts/blender.sh scripts/p1_render.py [outdir]   then   python scripts/p1_compare.py [outdir]"""
import math, os, sys
import bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts")); from p1_parts import PARTS
PART = sys.argv[sys.argv.index("part") + 1] if "part" in sys.argv else None      # p1_render.py part NAME: that part alone
out = os.path.join(ROOT, sys.argv[-1] if sys.argv[-1].startswith("work/") else f"work/p1/parts/{PART}" if PART else "work/p1/render"); os.makedirs(out, exist_ok=True)
P4 = "work/p4" in out.replace("\\", "/")
P3 = "work/p3" in out.replace("\\", "/")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "work/p4/avatar.blend" if P4 else "work/p3/rig.blend" if P3 else "work/p2/model_uv.blend" if "work/p2" in out.replace("\\", "/") else "work/p1/model.blend"))
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"; sc.render.film_transparent = True; sc.view_settings.view_transform = "Standard"
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
FLAT = ("Eye", "Iris", "Lash", "Brow", "Mouth", "Tongue", "Teeth", "Drool", "Blush")               # drawn features: unlit, no outline
UNLIT = {"white", "iris_D", "iris_P", "lash", "mouth", "face_flat", "fx", "veil"}

def toon(m):
    nt = m.node_tree; col = m.diffuse_color[:]; img = next((n.image for n in nt.nodes if n.type == "TEX_IMAGE"), None); nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0]); em.inputs[0].default_value = col
    if img: tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; nt.links.new(tex.outputs[0], em.inputs[0])
    if m.name in ("fx", "veil"):                                          # see-through: blush and face veil
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); m.surface_render_method = "BLENDED"
        for a, b in ((tex.outputs[1], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): nt.links.new(a, b)
    if m.name in UNLIT: return
    d, s2r, ramp, mix = (nt.nodes.new("ShaderNode" + n) for n in ("BsdfDiffuse", "ShaderToRGB", "ValToRGB", "MixRGB"))
    d.inputs[0].default_value = (1, 1, 1, 1); e = ramp.color_ramp.elements
    e[0].position, e[0].color = .30, (0, 0, 0, 1); e[1].position, e[1].color = .36, (1, 1, 1, 1)
    mix.inputs[1].default_value = (col[0] * .62, col[1] * .50, col[2] * .58, 1); mix.inputs[2].default_value = col
    for a, b in ((d.outputs[0], s2r.inputs[0]), (s2r.outputs[0], ramp.inputs[0]), (ramp.outputs[0], mix.inputs[0]), (mix.outputs[0], em.inputs[0])): nt.links.new(a, b)
    if img:
        sh = nt.nodes.new("ShaderNodeMixRGB"); sh.blend_type = "MULTIPLY"; sh.inputs[0].default_value = 1; sh.inputs[2].default_value = (.62, .50, .58, 1)
        for a, b in ((tex.outputs[0], sh.inputs[1]), (sh.outputs[0], mix.inputs[1]), (tex.outputs[0], mix.inputs[2])): nt.links.new(a, b)

for m in list(bpy.data.materials): toon(m)
line = bpy.data.materials.new("outline"); line.use_nodes = True; line.diffuse_color = (.02, .015, .02, 1); line.use_backface_culling = True
nt = line.node_tree; nt.nodes.clear(); e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = line.diffuse_color; nt.links.new(e.outputs[0], o.inputs[0])
for o in [o for o in sc.objects if o.type == "MESH" and not o.name.startswith(FLAT) and not P4]:
    o.data.materials.append(line); k = o.modifiers.new("outline", "SOLIDIFY")
    k.thickness, k.offset, k.use_flip_normals, k.use_rim, k.material_offset = .0011, 1, True, False, len(o.data.materials) - 1
for rot, e in (((math.radians(50), 0, math.radians(-14)), 3.0), ((math.radians(60), 0, math.radians(150)), 1.4)):
    l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = e; l.data.use_shadow = False; l.rotation_euler = rot; sc.collection.objects.link(l)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.clip_end = 50
PPM, K = 300, 3                              # same scale as p1_refs.py, rendered 3x larger
VIEWS = {"front": (262, 462, 138.5 - 8, 0), "side": (266, 462, 340 - 262, 90), "back": (260, 462, 561.5 - 432, 180)}

def shot(name, w, h, scale, loc, rot, hide=()):
    for o in sc.objects:
        if o.type == "MESH": o.hide_render = any(o.name.startswith(p) for p in hide)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam.data.ortho_scale = scale; cam.location = loc; cam.rotation_euler = rot
    sc.render.filepath = f"{out}/{name}.png"; bpy.ops.render.render(write_still=True)

def ortho(name, az, cx, cz, scale, w, h, hide=()):
    """az 0 = front, 90 = the character's left side (image right is the back, as drawn), 180 = back. cx is along image right."""
    a = math.radians(az); right = (math.cos(a), math.sin(a)); fwd = (-math.sin(a), math.cos(a))
    shot(name, w, h, scale, (right[0] * cx - fwd[0] * 10, right[1] * cx - fwd[1] * 10, cz), (math.pi / 2, 0, a), hide)

if PART:
    pre, z0, z1, hw, y0, y1, _ = PARTS[PART]; h = 1000; s = (z1 - z0) / h; cz = (z0 + z1) / 2
    others = [o.name for o in sc.objects if o.type == "MESH" and not o.name.startswith(pre)]
    for n, az, a, b in (("front", 0, -hw, hw), ("side", 90, y0, y1), ("back", 180, -hw, hw), ("q_front", 35, -hw * 1.1, hw * 1.1), ("q_back", 145, -hw * 1.1, hw * 1.1)):
        w = round((b - a) / s); ortho(n, az, (a + b) / 2, cz, s * max(w, h), w, h, hide=tuple(others))
    w = round(2.4 * hw / s); ortho("context", 25, 0, cz, s * max(w, h), w, h)
    print("PART", PART, "tris", sum(len(p.vertices) - 2 for o in sc.objects if o.type == "MESH" and o.name.startswith(pre) for p in o.data.polygons)); sys.exit(0)

if P4:                                                          # joined mesh with the veil and the face cover on (no outline here: it would cover the flat face)
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); import rig_common as rc; rc.set_pose(arm, "relax")
    for n, az in (("f", 0), ("q", 35), ("s", 90), ("b", 180), ("bq", 145)): ortho("veil_" + n, az, 0 if az != 90 else .1, 1.15, .95, 800, 800)
    k = bpy.data.objects["Body"].data.shape_keys.key_blocks["ears_up"]; k.value = 1; bpy.data.objects["Accessories"].hide_set(True); ortho("ears_f", 0, 0, 1.30, .65, 800, 800, hide=("Acc",)); ortho("ears_q", 145, 0, 1.30, .65, 800, 800, hide=("Acc",)); sys.exit(0)
if P3:
    import numpy as np, rig_common as rc
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); meshes = [o for o in sc.objects if o.type == "MESH"]; E = {o.name: np.array([e.vertices[:] for e in o.data.edges]) for o in meshes}
    if "face" not in sys.argv:
        ref = None
        for pose in rc.POSES:
            rc.set_pose(arm, pose); dg = bpy.context.evaluated_depsgraph_get(); worst = []
            for o in meshes:
                n = len(o.data.vertices); c = np.array([v.co for v in o.evaluated_get(dg).data.vertices[:n]]); L = np.linalg.norm(c[E[o.name][:, 0]] - c[E[o.name][:, 1]], axis=1); worst.append((o.name, L))
            if ref is None: ref = dict(worst)
            R = sorted(((float(np.percentile(L[ref[n] > .003] / ref[n][ref[n] > .003], 99)), n) for n, L in worst if (ref[n] > .003).any()), reverse=True)[:5]
            print("STRETCH", pose, [(n, round(r, 2)) for r, n in R])
            z = .62 if pose == "squat" else .76
            for v, az in (("f", 0), ("q", 40), ("s", 90), ("b", 200)): ortho(f"{pose}_{v}", az, 0, z, 1.75, 600, 700)
        rc.set_pose(arm, "tpose")
    KEYS = list(dict.fromkeys(k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:] if k.name != "ears_up"))
    hide = tuple(o.name for o in meshes if o.name.startswith("Bang"))
    for key in ["Basis"] + KEYS:
        for o in meshes:
            if o.data.shape_keys:
                for k in o.data.shape_keys.key_blocks: k.value = 1 if k.name == key and key != "Basis" else 0
        ortho("face_" + key, 0, 0, 1.325, .19, 420, 420, hide=hide)
    for o in meshes:
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks: k.value = 0
    for g, e in (("in", (0, 0, 7)), ("up", (-7, 0, 0)), ("down", (7, 0, 0)), ("left", (0, 0, 7))):
        rc.POSES["gaze"] = {"LeftEye": e, "RightEye": e if g != "in" else (0, 0, -7)}; rc.set_pose(arm, "gaze"); ortho("face_z_gaze_" + g, 0, 0, 1.325, .19, 420, 420, hide=hide)
    if "face" not in sys.argv:
        for i, (pose, az, x, z, w) in enumerate((("relax", 20, .03, 1.08, .5), ("arms_up", 20, .03, 1.2, .5), ("sit", 40, .0, .80, .6), ("squat", 60, -.1, .75, .7), ("twist", -20, 0, 1.12, .55), ("tilt", 20, .22, .80, .26), ("walk", 60, 0, .75, .7), ("sit", 150, 0, .85, .6))): rc.set_pose(arm, pose); ortho(f"zoom{i}_{pose}", az, x, z, w, 800, 800)
    sys.exit(0)

for v, (w, h, ax, az) in VIEWS.items():
    # crop row 0 is y=30, so z = (487 - 30 - row) / 300
    cx, cz, s = (w / 2 - ax) / PPM, (457 - h / 2) / PPM, max(w, h) / PPM
    ortho(v, az, cx, cz, s, w * K, h * K)
    ortho(v + "_sil", az, cx, cz, s, w * K, h * K, hide=("Tail",) if v != "side" else ("Arm", "Hand", "Cuff"))
ortho("q_front", 35, 0, .76, 1.6, 900, 1200)
ortho("q_back", 145, 0, .76, 1.6, 900, 1200)
for n, az in (("head_front", 0), ("head_q", 35), ("head_side", 90), ("head_back", 180)):
    ortho(n, az, 0 if az in (0, 180) else .04, 1.33, .62, 900, 900)
tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == "MESH"}
print("TRIS", sum(tris.values()), sorted(tris.items(), key=lambda t: -t[1])[:12])
