"""P2 step 1: one UV atlas for the whole model. Right-hand parts reuse the left-hand texels (mirror), except the odd eyes and horns.
work/p1/model.blend -> work/p2/model_uv.blend + work/p2/tris.npz (what the painter needs)."""
import os, sys
import bpy, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(ROOT + "/work/p2", exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=ROOT + "/work/p1/model.blend")
ODD = ("Horn", "Iris", "Eye"); FLAT = ("Eye", "Iris", "Lash", "Brow", "Mouth")
WEIGHT = (  # texel density against the average
    (("Iris", "MouthTex"), 7), (("EyeWhite",), 4), (("Eye", "Lash", "Brow", "Mouth"), 2.2), (("Torso", "Flap", "Collar", "Cuff", "Belt", "Apron", "Head", "Horn"), 1.5), (("UnderSkirt", "HairCap", "HairUnder", "Hips", "ShoeSole"), .35),
    (("HairInner", "InTip", "FrillHem"), .6), (("Back", "Side", "Tip", "Bang", "Wing", "EarLock", "Skirt", "FrillTop", "Tail"), .85))
weight = lambda n: next((w for p, w in WEIGHT if n.startswith(p)), 1.0)
obs = [o for o in bpy.data.objects if o.type == "MESH"]
own = [o for o in obs if not (o.name.endswith("_R") and not o.name.startswith(ODD))]
for o in obs:
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
bpy.ops.object.select_all(action="DESELECT")
for o in own: o.select_set(True)
bpy.context.view_layer.objects.active = own[0]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0, area_weight=0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
for o in own:
    uv = np.empty(len(o.data.loops) * 2, "f"); L = o.data.uv_layers.active.data; L.foreach_get("uv", uv); L.foreach_set("uv", uv * weight(o.name)); o.data.update()
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0016, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
for o in obs:                                                  # mirrored parts: same vertex order, opposite winding
    if o in own: continue
    src = bpy.data.objects[o.name[:-2] + "_L"].data; L = src.uv_layers.active.data; D = o.data.uv_layers.active.data
    assert len(src.polygons) == len(o.data.polygons), o.name
    for a, b in zip(src.polygons, o.data.polygons):
        m = {src.loops[i].vertex_index: L[i].uv[:] for i in a.loop_indices}
        for i in b.loop_indices: D[i].uv = m[o.data.loops[i].vertex_index]
T = {k: [] for k in ("uv", "co", "no", "s", "obj", "mat")}; names = [o.name for o in own]; mats = sorted({m.name for o in own for m in o.data.materials})
for k, o in enumerate(own):
    me = o.data; me.calc_loop_triangles()
    co = np.array([v.co for v in me.vertices]); no = np.array([v.normal for v in me.vertices]); uv = np.array([l.uv for l in me.uv_layers.active.data])
    g = np.full((len(co), 2), .5)
    for j, a in enumerate(("su", "sv")):
        if a in me.attributes: q = np.empty(len(co), "f"); me.attributes[a].data.foreach_get("value", q); g[:, j] = q
    li = np.array([t.loops for t in me.loop_triangles]); vi = np.array([t.vertices for t in me.loop_triangles])
    s = g[vi]; wrap = s[:, :, 1].max(1) - s[:, :, 1].min(1) > .5; s[wrap, :, 1] = np.where(s[wrap, :, 1] < .5, s[wrap, :, 1] + 1, s[wrap, :, 1])   # the seam column
    for key, q in (("uv", uv[li]), ("co", co[vi]), ("no", no[vi]), ("s", s)): T[key].append(q)
    T["obj"].append(np.full(len(li), k)); T["mat"].append([mats.index(me.materials[t.material_index].name) for t in me.loop_triangles])
np.savez(ROOT + "/work/p2/tris.npz", names=names, mats=mats, **{k: np.concatenate(v) for k, v in T.items()})
uv = np.concatenate(T["uv"]); e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
print("UV tris", len(uv), "range", uv.min().round(3), uv.max().round(3), "coverage %.2f" % area.sum(), "empty", int((area < 1e-12).sum()))
img = bpy.data.images.new("atlas", 8, 8); img.source = "FILE"; img.filepath = ROOT + "/work/p2/atlas.png"
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"]); return m
lit, flat = mat("body"), mat("face_flat")
for o in obs:
    me = o.data; me.polygons.foreach_set("material_index", [0] * len(me.polygons)); me.materials.clear(); me.materials.append(flat if o.name.startswith(FLAT) else lit)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/work/p2/model_uv.blend", compress=True)
