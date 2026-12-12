"""Body shapes for the physics test (scripts/unity/PhysTest.cs): head, torso and legs of work/p3/rig.blend as triangles in Unity axes -> work/p5/solids.json."""
import json, os, sys
import bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); os.makedirs(ROOT + "/work/p5", exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=ROOT + "/work/p3/rig.blend"); out = []
# name, mesh, bone it rides on, axis the body part is star-shaped around (two points, Blender axes), tested part of that axis
for name, mesh, bone, a, b, z0, z1 in (("head", "Head", "Head", (0, -.005, 1.36), (0, -.005, 1.36), -9, 9), ("torso", "Torso", "Chest", (0, -.034, .985), (0, -.010, 1.20), .02, .98),
                                       ("legL", "Leg_L", "LeftUpperLeg", (.052, -.016, .800), (.062, -.016, .475), 0, .92), ("legR", "Leg_R", "RightUpperLeg", (-.052, -.016, .800), (-.062, -.016, .475), 0, .92),
                                       *((f"{n}{s[0]}", f"{m}_{s[0]}", s + b, *[(k * x, y, z) for x, y, z in ax], *r) for s, k in (("Left", 1), ("Right", -1)) for n, m, b, ax, r in (
                                           ("shin", "Leg", "LowerLeg", ((.066, -.005, .46), (.068, .012, .12)), (0, 1)), ("arm", "Arm", "UpperArm", ((.10, .006, 1.175), (.22, .006, 1.175)), (.15, 1))))):
    o = bpy.data.objects[mesh]; me = o.data; me.calc_loop_triangles(); P = me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices
    f = lambda p: (-p[0], p[2], -p[1]); out.append({"name": name, "bone": bone, "a": f(a), "b": f(b), "lo": z0, "hi": z1, "v": [round(c, 5) for v in P for c in f(o.matrix_world @ v.co)], "t": [i for t in me.loop_triangles for i in t.vertices]})
json.dump({"solids": out}, open(ROOT + "/work/p5/solids.json", "w")); print("SOLIDS", [(s["name"], len(s["t"]) // 3) for s in out])
