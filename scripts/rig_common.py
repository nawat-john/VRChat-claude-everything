"""Humanoid skeleton + exporters shared by the placeholder (P0.5) and the real model (P3)."""
import glob, os, re
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VISEMES = "sil pp ff th dd kk ch ss nn rr aa e ih oh ou".split()

# name: (parent, head, tail). Metres, Z up, facing -Y, character's left = +X, T-pose.
# Child order matters: VRChat IK expects the next limb bone to be the FIRST child.
_CENTER = {
    "Hips":  (None,    (0, 0, .80), (0, 0, .88)),
    "Spine": ("Hips",  (0, 0, .88), (0, 0, .98)),
    "Chest": ("Spine", (0, 0, .98), (0, 0, 1.14)),
    "Neck":  ("Chest", (0, 0, 1.14), (0, 0, 1.21)),
    "Head":  ("Neck",  (0, 0, 1.21), (0, 0, 1.45)),
}
_SIDE = {
    "Eye":      ("Head",     (.035, -.075, 1.30), (.035, -.075, 1.33)),
    "Shoulder": ("Chest",    (.02, 0, 1.11), (.08, 0, 1.11)),
    "UpperArm": ("Shoulder", (.08, 0, 1.11), (.29, 0, 1.11)),
    "LowerArm": ("UpperArm", (.29, 0, 1.11), (.48, 0, 1.11)),
    "Hand":     ("LowerArm", (.48, 0, 1.11), (.54, 0, 1.11)),
    "UpperLeg": ("Hips",     (.065, 0, .78), (.065, -.005, .43)),
    "LowerLeg": ("UpperLeg", (.065, -.005, .43), (.065, 0, .08)),
    "Foot":     ("LowerLeg", (.065, 0, .08), (.065, -.09, .02)),
    "Toes":     ("Foot",     (.065, -.09, .02), (.065, -.13, .02)),
}
_FINGERS = {"Thumb": -.022, "Index": -.018, "Middle": -.006, "Ring": .006, "Little": .018}


def bone_table():
    t = dict(_CENTER)
    for s, k in (("Left", 1), ("Right", -1)):
        flip = lambda p: (p[0] * k, p[1], p[2])
        for n, (par, h, tl) in _SIDE.items():
            t[s + n] = (par if par in _CENTER else s + par, flip(h), flip(tl))
        for f, y in _FINGERS.items():
            x, dx = (.50, .016) if f == "Thumb" else (.54, .020)
            par = s + "Hand"
            for i, seg in enumerate(("Proximal", "Intermediate", "Distal")):
                dy = -.008 if f == "Thumb" else 0
                h = (x + dx * i, y + dy * i, 1.11)
                n = s + f + seg
                t[n] = (par, flip(h), flip((h[0] + dx, h[1] + dy, 1.11)))
                par = n
    return t


def make_armature(extra=None):
    """extra: {name: (parent, head, tail)} for spring-bone chains."""
    table = {**bone_table(), **(extra or {})}
    arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature"))
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (par, h, t) in table.items():
        b = arm.data.edit_bones.new(n)
        b.head, b.tail = Vector(h), Vector(t)
        if par:
            b.parent = arm.data.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm, table


# Test poses: {bone: (x, y, z) degrees about the world axes, relative to the parent}. Left side given, right side mirrored unless the pose names it.
_LEGS = lambda hip, knee, foot=0, out=0: {"LeftUpperLeg": (-hip, -out, 0), "LeftLowerLeg": (knee, 0, 0), "LeftFoot": (foot, 0, 0)}
POSES = {
    "tpose": {}, "relax": {"LeftUpperArm": (0, 62, 0), "LeftLowerArm": (0, 8, 0)}, "arms_up": {"LeftShoulder": (0, -12, 0), "LeftUpperArm": (0, -62, 0)},
    "sit": {**_LEGS(85, 85), "LeftUpperArm": (0, 55, 0), "LeftLowerArm": (0, 0, -40)}, "squat": {**_LEGS(105, 125, -20, 18), "Spine": (22, 0, 0), "LeftUpperArm": (0, 10, -70)},
    "walk": {"LeftUpperLeg": (-32, 0, 0), "LeftLowerLeg": (12, 0, 0), "RightUpperLeg": (22, 0, 0), "RightLowerLeg": (38, 0, 0), "LeftUpperArm": (24, 62, 0), "RightUpperArm": (-24, -62, 0), "RightLowerArm": (0, 0, 35)},
    "twist": {"Spine": (0, 0, 22), "Chest": (0, 0, 22), "Neck": (0, 0, 15), "Head": (8, 0, 30), "LeftUpperArm": (0, 50, 0), "LeftLowerArm": (0, 0, -95)},
    "tilt": {"Neck": (10, 8, 0), "Head": (18, 14, 0), "LeftUpperArm": (0, 60, 0), "LeftHand": (0, 35, 0), **{f"Left{f}{s}": (0, 45, 0) for f in ("Index", "Middle", "Ring", "Little") for s in ("Proximal", "Intermediate", "Distal")}},
}


def set_pose(arm, name):
    import math
    from mathutils import Euler
    P = POSES[name]
    for pb in arm.pose.bones:
        n, k = pb.name, 1
        if n not in P and n.startswith("Right"): n, k = "Left" + n[5:], -1
        x, y, z = P.get(n, (0, 0, 0)); R = pb.bone.matrix_local.to_3x3(); q = Euler((math.radians(x), math.radians(y * k), math.radians(z * k))).to_matrix()
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (R.inverted() @ q @ R).to_quaternion()
    bpy.context.view_layer.update()


def export_fbx(path):
    bpy.ops.export_scene.fbx(
        filepath=path, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
        apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_armature_deform_only=False)


def enable_vrm():
    import addon_utils
    name = "bl_ext.user_default.vrm"
    if name in {m.__name__ for m in addon_utils.modules()}:
        addon_utils.enable(name, default_set=True)   # default_set: without it the add-on has no preferences and its exporter stops
    else:
        z = glob.glob(os.path.join(ROOT, "work/ext/vrm/*Extension*.zip"))[0]
        bpy.ops.extensions.package_install_files(filepath=z, repo="user_default", enable_on_install=True)


def _vrm_bone(n):
    """LeftUpperArm -> left_upper_arm. VRM names the thumb segments metacarpal / proximal / distal."""
    s = re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()
    if "thumb" in s:
        s = s.replace("proximal", "metacarpal").replace("intermediate", "proximal")
    return s


def export_vrm(path, arm, mesh, chains, expressions, title, authors, spring=lambda chain: (.6, .4, .1, .02), colliders=()):
    """chains: {name: [bones]}; expressions: {preset or own name: {shape_key: weight}}; spring: chain -> stiffness, drag, gravity, radius;
    colliders: (bone, radius, start, end) capsules along the bone, as shares of its length."""
    ext = arm.data.vrm_addon_extension
    ext.spec_version = "1.0"
    v = ext.vrm1
    v.meta.vrm_name = title
    for a in authors:
        v.meta.authors.add().value = a
    for n in bone_table():
        getattr(v.humanoid.human_bones, _vrm_bone(n)).node.bone_name = n
    for preset, binds in expressions.items():
        e = getattr(v.expressions.preset, preset, None)
        if e is None: e = v.expressions.custom.add(); e.custom_name = preset
        for key, w in binds.items():
            b = e.morph_target_binds.add()
            b.node.mesh_object_name = mesh.name
            b.index = key
            b.weight = w
    sb = ext.spring_bone1
    if colliders:
        g = sb.collider_groups.add(); g.vrm_name = "Body"; g.uuid = "body"
        for i, (bone, radius, a, b) in enumerate(colliders):
            c = sb.colliders.add(); c.uuid = f"c{i}"; c.node.bone_name = bone; c.shape_type = c.SHAPE_TYPE_CAPSULE.identifier; L = arm.data.bones[bone].length
            c.shape.capsule.offset, c.shape.capsule.tail, c.shape.capsule.radius = (0, a * L, 0), (0, b * L, 0), radius; g.colliders.add().collider_uuid = c.uuid
    for name, bones in chains.items():
        s = ext.spring_bone1.springs.add()
        s.vrm_name = name
        if colliders: s.collider_groups.add().collider_group_uuid = "body"
        for bn in bones:
            j = s.joints.add()
            j.node.bone_name = bn
            j.stiffness, j.drag_force, j.gravity_power, j.hit_radius = spring(name)
    r = bpy.ops.export_scene.vrm(filepath=path, armature_object_name=arm.name)
    assert r == {"FINISHED"}, r
