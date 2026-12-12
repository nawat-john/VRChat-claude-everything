"""Small mesh toolkit for P1: every part is either a loft (stack of rings) or a sweep (section along a curve)."""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PALETTE = {  # sampled from character-sheet.png, sRGB
    "skin": "#FDE6E0", "hair": "#FDE7EC", "hair_in": "#E48DA2", "black": "#333236", "dress": "#4A494C", "dress2": "#5A595D",
    "shirt": "#BFBFC1", "shirt_sh": "#8B8592", "sock": "#656467", "sock2": "#CBCBCB", "horn_D": "#3F3E42", "horn_L": "#B5B5B7",
    "tail": "#37353A", "glove": "#F1EFF4", "white": "#FFFFFF", "iris_D": "#17161A", "iris_P": "#F0356F", "lash": "#231C22",
    "mouth": "#8E3A48", "steel": "#D8D8DA"}


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def material(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True
        rgba = (*lin(PALETTE[name]), 1)
        m.diffuse_color = rgba
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba
    return m


def curve(ctrl, n):
    """Catmull-Rom through control rows of any width (x, y, z, radius, ...), spaced evenly by xyz length."""
    c = np.asarray(ctrl, float)
    p = np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]])
    out = []
    for i in range(len(c) - 1):
        a, b, d, e = p[i:i + 4]
        for t in np.linspace(0, 1, 24, endpoint=False):
            out.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3))
    out = np.array(out + [c[-1]])
    k = min(3, c.shape[1])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out[:, :k], axis=0), axis=1))]
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, out[:, j]) for j in range(c.shape[1])], 1)


def table(rows, zs):
    """Interpolate a (key, values...) table smoothly at the given keys. Keys may run either way."""
    r = np.asarray(sorted(map(tuple, rows)), float); z = np.asarray(zs, float); x = r[:, 0]
    out = []
    for j in range(1, r.shape[1]):            # monotone cubic (Fritsch-Carlson), so outlines never overshoot
        y = r[:, j]; h = np.diff(x); d = np.diff(y) / h
        m = np.r_[d[0], [0 if d[i] * d[i + 1] <= 0 else 2 * d[i] * d[i + 1] / (d[i] + d[i + 1]) for i in range(len(d) - 1)], d[-1]]
        i = np.clip(np.searchsorted(x, z) - 1, 0, len(h) - 1); t = np.clip((z - x[i]) / h[i], 0, 1)
        out.append((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return np.stack(out, 1)


def add(name, verts, faces, mats, face_mat=None, smooth=True):
    """Create an object with outward normals. mats: material name or list; face_mat: index per face."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    for m in ([mats] if isinstance(mats, str) else mats): me.materials.append(material(m))
    if face_mat is not None: me.polygons.foreach_set("material_index", np.asarray(face_mat, "i"))
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def loft(name, rings, mats, caps=(True, True), closed=True, face_mat=None):
    """rings: (m, n, 3). face_mat(i, j) -> material index for the quad between ring i and i+1, column j."""
    r = np.asarray(rings, float); m, n, _ = r.shape
    v = list(r.reshape(-1, 3)); f, fm = [], []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            f.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)); fm.append(face_mat(i, j) if face_mat else 0)
    if closed:
        for end, i in ((0, 0), (1, m - 1)):
            if caps[end]:
                c = len(v); v.append(r[i].mean(0))
                for j in range(n):
                    k = (j + 1) % n
                    f.append((c, i * n + k, i * n + j) if end == 0 else (c, i * n + j, i * n + k)); fm.append(face_mat(min(i, m - 2), j) if face_mat else 0)
    o = add(name, v, f, mats, fm); g = np.full((len(v), 2), .5); g[:m * n, 0] = np.repeat(np.linspace(0, 1, m), n); g[:m * n, 1] = np.tile(np.arange(n) / n, m); g[m * n:, 0] = np.linspace(0, 1, max(1, len(v) - m * n)) if len(v) > m * n else 0
    for k, q in (("su", g[:, 0]), ("sv", g[:, 1])): o.data.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", q.astype("f"))      # su along the part, sv around it: used by the P2 painter
    return outward(o, closed)


def outward(o, closed=True):
    """Flip the whole shell if it is inside out (signed volume < 0). Open sheets are left as built."""
    me = o.data
    if closed and sum(Vector(me.vertices[p.vertices[0]].co).dot(p.normal) * p.area for p in me.polygons) < 0:
        me.flip_normals()
    return o


def sweep(name, ctrl, mats, n=12, sec=8, out=(0, 0, 0), pinch=1.0, caps=(True, True), face_mat=None, twist=0, cup=0):
    """Section along a curve. ctrl rows: x, y, z, half_width, half_thickness.
    out: a point the flat side faces away from, or a function position -> outward vector. pinch > 1 sharpens the edges (hair).
    cup: radius the flat section is wrapped around, so wide locks hug the head."""
    c = curve(ctrl, n); p = c[:, :3]
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    rings = []
    for i in range(n):
        o = np.asarray(out(p[i]) if callable(out) else p[i] - np.asarray(out), float)
        o = o - t[i] * o.dot(t[i]); o /= np.linalg.norm(o) + 1e-9
        s = np.cross(t[i], o); a = np.linspace(0, 2 * math.pi, sec, endpoint=False) + twist
        cs, sn = np.cos(a), np.sin(a)
        dip = np.outer((cs * c[i, 3]) ** 2 / (2 * cup), o) if cup else 0
        rings.append(p[i] - dip + np.outer(cs, s) * max(c[i, 3], 2e-4) + np.outer(np.sign(sn) * np.abs(sn) ** pinch, o) * max(c[i, 4], 2e-4))
    return loft(name, rings, mats, caps, face_mat=face_mat)


def oval(zc, cx, w, yf, yb, n, p=2.2, pb=None):
    """Horizontal ring at height zc: half-width w, front at yf, back at yb, widest point between them. p: squareness."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) - math.pi / 2      # starts at the front centre, runs to +X
    cs, sn = np.cos(a), np.sin(a); q = np.where(sn < 0, 2 / p, 2 / (pb or p))
    mid = (yf + yb) / 2; x = np.sign(cs) * np.abs(cs) ** q * w; d = np.abs(sn) ** q
    y = np.where(sn < 0, mid - d * (mid - yf), mid + d * (yb - mid))
    return np.stack([cx + x, y, np.broadcast_to(np.asarray(zc, float), x.shape)], 1)


def mirror(o):
    """Copy to the other side (x -> -x). Returns both, renamed _L and _R."""
    m = o.copy(); m.data = o.data.copy(); bpy.context.scene.collection.objects.link(m)
    for v in m.data.vertices: v.co.x *= -1
    m.data.flip_normals(); base = o.name
    o.name, m.name = base + "_L", base + "_R"; m.data.update()
    return o, m


def decal(name, target, pts, faces, mats, lift, face_mat=None):
    """Flat drawing (x, z points) projected from the front onto target and lifted off its surface along the normal."""
    bvh = BVHTree.FromObject(target, bpy.context.evaluated_depsgraph_get()); v = []
    for x, z in pts:
        loc, nor, *_ = bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        assert loc, f"{name}: ({x:.3f}, {z:.3f}) misses {target.name}"
        v.append(loc + nor * lift * (1 if nor.y < 0 else -1))
    o = add(name, v, faces, mats, face_mat)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0: o.data.flip_normals()
    return o


def disc(cx, cz, rx, rz, n=24, rows=4, p=2.0):
    """Points and faces of a filled ellipse made of concentric rings (x, z)."""
    pts = [(cx, cz)]; f = []
    for r in range(1, rows + 1):
        for j in range(n):
            a = 2 * math.pi * j / n; c, s = math.cos(a), math.sin(a)
            pts.append((cx + rx * r / rows * math.copysign(abs(c) ** (2 / p), c), cz + rz * r / rows * math.copysign(abs(s) ** (2 / p), s)))
    for j in range(n):
        k = (j + 1) % n; f.append((0, 1 + j, 1 + k))
        for r in range(rows - 1): f.append((1 + r * n + j, 1 + (r + 1) * n + j, 1 + (r + 1) * n + k, 1 + r * n + k))
    return pts, f


def ribbon(top, bottom):
    """Points and faces between two polylines of equal length (x, z)."""
    n = len(top)
    return list(top) + list(bottom), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]


def patch(name, grid, nor, lift, thick, mat):
    """Cloth panel: grid (rows, cols, 3) of surface points, pushed out along nor by lift, closed with a rim of the given thickness."""
    g, n = np.asarray(grid, float), np.asarray(nor, float)
    return loft(name, np.concatenate([g + n * lift, (g + n * (lift - thick))[:, ::-1]], 1), mat)


def sheet(name, edge_a, edge_b, centre, mat, n=24, m=9, bulge=.0, thick=.004):
    """Broad lock or panel between two edge curves, bulging away from centre (a point, or a function of the surface point)."""
    A, B = curve(edge_a, n), curve(edge_b, n); G, N = [], []
    thick = thick * np.clip(np.linalg.norm(A - B, axis=1) / .016, .12, 1)[:, None, None]     # thins out toward a pointed tip
    for a, b in zip(A, B):
        row = []
        for u in np.linspace(0, 1, m):
            p = a + (b - a) * u; c = np.asarray(centre(p) if callable(centre) else centre, float)
            r = (1 - u) * np.linalg.norm(a - c) + u * np.linalg.norm(b - c) + bulge * min(1, np.linalg.norm(b - a) / .04) * 4 * u * (1 - u)
            d = (p - c) / np.linalg.norm(p - c); row.append((c + d * r, d))
        G.append([q[0] for q in row]); N.append([q[1] for q in row])
    return patch(name, G, N, 0, thick, mat)


def plate(name, outline, normal, thick, mat):
    """Flat extruded polygon."""
    o = np.asarray(outline, float); d = np.asarray(normal, float) / np.linalg.norm(normal) * thick; n = len(o)
    return outward(add(name, np.vstack([o, o + d]), [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, smooth=False))
