"""P4: join the parts of work/p3/rig.blend into one mesh and export work/p4/avatar.{blend,fbx,vrm}."""
import json, os, shutil, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_common as rc
OUT = rc.ROOT + "/work/p4"; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=rc.ROOT + "/work/p3/rig.blend"); rc.enable_vrm()
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); chains = {k: list(v) for k, v in arm["chains"].items()}; del arm["chains"]
humanoid = {b.name: None for b in arm.data.bones if not b.name.endswith("Root") and b.name not in {x for c in chains.values() for x in c}}; rc.bone_table = lambda: humanoid
import p4_veil
veil = p4_veil.build(arm, chains)
bpy.ops.object.select_all(action="DESELECT"); parts = [o for o in bpy.data.objects if o.type == "MESH" and o != veil]
for o in parts: o.select_set(True)
body = bpy.data.objects["Head"]; bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); body.name = body.data.name = "Body"
for a in ("su", "sv"):
    if a in body.data.attributes: body.data.attributes.remove(body.data.attributes[a])
keys = [k.name for k in body.data.shape_keys.key_blocks]; assert len(keys) == 29 and len(body.data.uv_layers) == 1 and len(body.data.materials) == 3, (keys, [m.name for m in body.data.materials])
tris = sum(len(p.vertices) - 2 for o in (body, veil) for p in o.data.polygons); assert tris <= 70000

bpy.ops.wm.save_as_mainfile(filepath=OUT + "/avatar.blend", compress=True)
assert [m.type for m in body.modifiers] == ["ARMATURE"]
rc.export_fbx(OUT + "/avatar.fbx"); [shutil.copy(f"{rc.ROOT}/work/p2/{f}.png", f"{OUT}/{f}.png") for f in ("atlas", "fx")]; json.dump(chains, open(OUT + "/chains.json", "w"))
# After the FBX: MToon adds an outline modifier, and the FBX exporter drops shape keys from meshes with modifiers.
for m in body.data.materials:                                   # MToon for the VRM; Unity builds its own materials
    g = m.vrm_addon_extension.mtoon1; g.enabled = True; sheer = m.name == "fx"; img = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE"); t = g.extensions.vrmc_materials_mtoon; flat = m.name != "body"
    if sheer: g.alpha_mode = "BLEND"
    g.pbr_metallic_roughness.base_color_texture.index.source = img; t.shade_multiply_texture.index.source = img; g.double_sided = not flat
    t.shade_color_factor = (1, 1, 1) if flat else (.62, .50, .58); t.shading_shift_factor = 0 if flat else -.05; t.shading_toony_factor = .95; t.gi_equalization_factor = .9
    if not flat: t.outline_width_mode = t.OUTLINE_WIDTH_MODE_WORLD_COORDINATES.identifier; t.outline_width_factor = .0011; t.outline_color_factor = (.02, .015, .02); t.outline_lighting_mix_factor = 0

spring = lambda n: (1.2, .5, .05, .04) if n == "Tail" else (1.6, .4, .05, .02) if n.startswith("Ear") else (.9, .45, .12, .02) if n.startswith("Skirt") else (.8, .4, .10, .05 if n.startswith("Back") else .02)
E = {**{p: {f"vrc.v_{k}": 1} for p, k in dict(aa="aa", ih="ih", ou="ou", ee="e", oh="oh").items()}, "blink": {"blink": 1}, "blink_left": {"blink_L": 1}, "blink_right": {"blink_R": 1}, "happy": {"happy": 1},
     **{k[4:]: {k: 1} for k in keys if k.startswith("exp_")}, "ears": {"ears_up": 1}, **{k[4:]: {k: 1} for k in keys if k.startswith("trk_") and k != "trk_smile"}}
# VRM has no object toggles, so the veil and the face cover are VRChat only
bpy.data.objects.remove(veil); chains = {k: v for k, v in chains.items() if not k.startswith("Veil")}
rc.export_vrm(OUT + "/avatar.vrm", arm, body, chains, E, "Drunken Goddess fan test model", ["limit test (non-commercial fan work)"], spring,
              [(s + "UpperLeg", .058, .05, .95) for s in ("Left", "Right")] + [("Chest", .075, .0, .85), ("Head", .085, .25, .60)])
print("EXPORT tris", tris, "bones", len(arm.data.bones), "keys", len(keys) - 1)
