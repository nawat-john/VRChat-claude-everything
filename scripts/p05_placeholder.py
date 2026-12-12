"""P0.5: primitive humanoid -> work/p05/placeholder.{blend,fbx,vrm}. Proves the pipeline before modelling."""
import os, sys
import bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_common as rc

OUT = os.path.join(rc.ROOT, "work/p05")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rc.enable_vrm()

tail = {f"Tail{i+1}": (f"Tail{i}" if i else "Hips", (0, .08 + .12 * i, .80 - .06 * i), (0, .20 + .12 * i, .74 - .06 * i))
        for i in range(5)}
arm, table = rc.make_armature(tail)


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    return m


me = bpy.data.meshes.new("Body")
obj = bpy.data.objects.new("Body", me)
bpy.context.collection.objects.link(obj)
for m in (mat("Skin", (.9, .7, .65)), mat("Dress", (.08, .08, .09)), mat("Face", (.8, .1, .25))):
    me.materials.append(m)

bm = bmesh.new()
bone_of, parts = {}, {}


def add(name, bone, geom, mi):
    parts[name] = geom["verts"]
    for v in geom["verts"]:
        bone_of[v] = bone
        for f in v.link_faces:
            f.material_index = mi


R = {"Hips": .10, "Spine": .075, "Chest": .095, "Neck": .03, "Shoulder": .035, "UpperArm": .032, "LowerArm": .027,
     "Hand": .03, "UpperLeg": .055, "LowerLeg": .04, "Foot": .035, "Toes": .03}
DRESS = {"Hips", "Spine", "Chest", "Shoulder", "UpperArm", "LowerArm", "Foot", "Toes"}
for n, (_, h, t) in table.items():
    h, t = Vector(h), Vector(t)
    base = n.replace("Left", "").replace("Right", "")
    is_tail = n.startswith("Tail")
    if n == "Head":
        add(n, n, bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=.115,
                                            matrix=Matrix.Translation((0, 0, 1.31))), 0)
    elif base != "Eye":
        r = .05 - .008 * int(n[-1]) if is_tail else R.get(base, .007)
        rot = (t - h).to_track_quat("Z", "Y").to_matrix().to_4x4()
        add(n, n, bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r, radius2=r * .9,
                                        depth=(t - h).length * 1.05, matrix=Matrix.Translation((h + t) / 2) @ rot),
            1 if base in DRESS or is_tail else 0)


def box(c, s):
    return bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)))


add("eyeL", "LeftEye", box((.04, -.108, 1.32), (.03, .012, .04)), 2)
add("eyeR", "RightEye", box((-.04, -.108, 1.32), (.03, .012, .04)), 2)
add("mouth", "Head", box((0, -.112, 1.255), (.04, .012, .006)), 2)
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x % 1, l.vert.co.z % 1)
bm.verts.index_update()
idx = {k: [v.index for v in vs] for k, vs in parts.items()}
weights = {v.index: b for v, b in bone_of.items()}
bm.to_mesh(me)
bm.free()

for b in table:
    obj.vertex_groups.new(name=b)
for i, b in weights.items():
    obj.vertex_groups[b].add([i], 1.0, "REPLACE")
obj.parent = arm
obj.modifiers.new("Armature", "ARMATURE").object = arm

# --- shape keys: scale a part around its centre (x, z)
obj.shape_key_add(name="Basis")


def key(name, part_scale):
    k = obj.shape_key_add(name=name, from_mix=False)
    for part, (sx, sz) in part_scale.items():
        c = sum((me.vertices[i].co for i in idx[part]), Vector()) / len(idx[part])
        for i in idx[part]:
            co = me.vertices[i].co
            k.data[i].co = (c.x + (co.x - c.x) * sx, co.y, c.z + (co.z - c.z) * sz)


W = dict(sil=(1, 1.02), pp=(.8, .5), ff=(1, 1.5), th=(1, 2), dd=(1, 2.5), kk=(1, 3), ch=(.7, 3), ss=(1.2, 1.5), nn=(1, 2.2),
         rr=(.7, 2.5), aa=(1, 7), e=(1.3, 4), ih=(1.5, 2), oh=(.6, 6), ou=(.4, 4))
assert list(W) == rc.VISEMES
for n, s in W.items():
    key("vrc.v_" + n, {"mouth": s})
key("blink", {"eyeL": (1, .08), "eyeR": (1, .08)})
key("blink_L", {"eyeL": (1, .08)})
key("blink_R", {"eyeR": (1, .08)})
key("happy", {"mouth": (1.6, 3), "eyeL": (1.1, .4), "eyeR": (1.1, .4)})

# --- self-check: gates the real model must pass too
assert all(v.groups for v in me.vertices), "unweighted vertex"
keys = me.shape_keys.key_blocks
for k in keys[1:]:
    assert any((a.co - b.co).length > 1e-6 for a, b in zip(k.data, keys[0].data)), f"empty {k.name}"
tris = sum(len(p.vertices) - 2 for p in me.polygons)
assert tris <= 70000 and len(table) <= 150

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "placeholder.blend"))
rc.export_fbx(os.path.join(OUT, "placeholder.fbx"))
vowels = dict(aa="aa", ih="ih", ou="ou", ee="e", oh="oh")
rc.export_vrm(os.path.join(OUT, "placeholder.vrm"), arm, obj, {"Tail": list(tail)},
              {**{p: {f"vrc.v_{s}": 1} for p, s in vowels.items()},
               "blink": {"blink": 1}, "blink_left": {"blink_L": 1}, "blink_right": {"blink_R": 1}, "happy": {"happy": 1}},
              "P0.5 placeholder", ["limit test"])
print(f"OK tris={tris} bones={len(table)} keys={len(keys)-1}")
