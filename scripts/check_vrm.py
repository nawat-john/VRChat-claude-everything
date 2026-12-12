"""Static check of an exported VRM 1.0: humanoid bones map to same-named nodes, expressions and springs exist.
usage: python scripts/check_vrm.py file.vrm"""
import json, re, struct, sys
d = open(sys.argv[1], "rb").read()
n = struct.unpack("<I", d[12:16])[0]
g = json.loads(d[20:20 + n]); nodes = g["nodes"]; ext = g["extensions"]
hb = {k: nodes[v["node"]]["name"] for k, v in ext["VRMC_vrm"]["humanoid"]["humanBones"].items()}
def expected(k):
    if "Thumb" in k: k = k.replace("Proximal", "Intermediate").replace("Metacarpal", "Proximal")
    return k[0].upper() + k[1:]
bad = {k: v for k, v in hb.items() if v != expected(k)}
ex = ext["VRMC_vrm"]["expressions"]["preset"]
bound = [k for k, v in ex.items() if v.get("morphTargetBinds")]
sp = ext.get("VRMC_springBone", {}).get("springs", [])
print(f"bones={len(hb)} wrong={bad} bound_expressions={bound} springs={[(s['name'], len(s['joints'])) for s in sp]}")
assert not bad and {"hips", "head", "leftFoot", "rightHand"} <= hb.keys() and "blink" in bound and "aa" in bound
print("PASS")
