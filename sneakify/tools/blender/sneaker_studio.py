import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FOOT = "RIGHT"          # "RIGHT" or "LEFT"
# pick the style shown (all others are built too, just hidden)
CHOICE = {
    "Collar": "Padded",    # Slim, Padded, Double, Sock
    "Sole":   "Classic",   # Classic, Chunky, Gum
    "Side":   "Wedge",     # Wedge, Stripes, Wave, Plain
    "Lace":   "Flat",      # Flat, Round
    "Heel":   "Tab",       # Tab, Loop
    "Toe":    "Stitched",  # Stitched, Perforated, Bumper
    "Guard":  "None",      # None, Band
}
SIDE = 1 if FOOT == "RIGHT" else -1      # inner (arch) side is +Y on a right shoe

# side curves (half widths, metres) from heel (0) to toe (1)
US    = [0.10,  0.25,  0.40,  0.57,  0.74,  0.86]
INNER = [0.034, 0.031, 0.031, 0.041, 0.049, 0.045]   # clear arch
OUTER = [0.036, 0.041, 0.044, 0.048, 0.050, 0.045]   # light curve

if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
for o in list(bpy.data.objects):
    if o.name.startswith("Sn_"):
        bpy.data.objects.remove(o, do_unlink=True)

coll = bpy.data.collections.get("01_SNEAKER_V2")
if coll is None:
    coll = bpy.data.collections.new("01_SNEAKER_V2")
    bpy.context.scene.collection.children.link(coll)

ORIGIN = Vector((0, 0, 0))
base = bpy.data.objects.get("Common_Sole_Base")
if base:
    top = max((base.matrix_world @ Vector(c)).z for c in base.bound_box)
    ORIGIN = Vector((base.location.x, base.location.y, top - 0.04))

def material(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m

MAIN = material("Sn_Main", (0.075, 0.032, 0.018))
ACC = material("Sn_Accent", (0.72, 0.70, 0.66))
SOLE = material("Sn_Sole", (0.80, 0.78, 0.73), 0.7)
LACE = material("Sn_Lace", (0.85, 0.83, 0.79), 0.8)
THREAD = material("Sn_Thread", (0.20, 0.12, 0.07), 0.8)
EYE = material("Sn_Eyelet", (0.45, 0.43, 0.40), 0.35, 0.8)
LINING = material("Sn_Lining_Cream", (0.55, 0.47, 0.34), 0.9)

FACING = material("Sn_Facing", (0.055, 0.022, 0.012))
COLLAR = material("Sn_CollarColor", (0.075, 0.032, 0.018), 0.75)
TONGUE = material("Sn_TongueColor", (0.72, 0.70, 0.66), 0.75)
HEEL = material("Sn_HeelColor", (0.72, 0.70, 0.66))
STRIPE = material("Sn_SideColor", (0.72, 0.70, 0.66))
GUARD = material("Sn_GuardColor", (0.45, 0.28, 0.14))
GUM = material("Sn_Outsole", (0.33, 0.17, 0.06), 0.8)

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def spline(x, xs, ys):
    x = max(xs[0], min(xs[-1], x))
    n = len(xs)
    i = max(k for k in range(n - 1) if xs[k] <= x)
    def slope(k):
        a, b = max(0, k - 1), min(n - 1, k + 1)
        return (ys[b] - ys[a]) / (xs[b] - xs[a])
    h = xs[i+1] - xs[i]
    t = (x - xs[i]) / h
    return ((2*t**3 - 3*t*t + 1) * ys[i] + (t**3 - 2*t*t + t) * h * slope(i)
            + (-2*t**3 + 3*t*t) * ys[i+1] + (t**3 - t*t) * h * slope(i+1))

def width(u, table):
    if u < US[0]:
        return table[0] * math.sqrt(max(0, 1 - ((US[0] - u) / US[0]) ** 2))
    if u > US[-1]:
        return table[-1] * max(0, 1 - ((u - US[-1]) / (1 - US[-1])) ** 2.2) ** 0.5
    return spline(u, US, table)

def X(u):
    return -0.145 + 0.29 * u

def spring(x):
    return 0.007 * smooth(((x + 0.145) / 0.29 - 0.70) / 0.30)

def outline(phi, inset=0.0):
    """plan point of the sole edge; phi 0 = toe, pi = heel, 0..pi = inner side"""
    u = (1 + math.cos(phi)) / 2
    s = math.sin(phi)
    w = width(u, INNER if s >= 0 else OUTER)
    w = max(0.0, w - inset)
    x = X(u) * (1 - inset / 0.145)
    return x, SIDE * (w if s >= 0 else -w) if abs(s) > 1e-6 else 0.0

SOLE_H = 0.022
H_U = [0.0,   0.10,  0.25,  0.40,  0.48,  0.62,  0.76,  0.88,  1.0]
H_Z = [0.062, 0.058, 0.047, 0.054, 0.058, 0.047, 0.035, 0.029, 0.024]
HC, HA, HB = -0.070, 0.056, 0.024       # ankle opening: centre, half length, half width

def surf(phi, e, lift=0.0):
    """upper surface; e 0 = bottom edge, 1 = ankle opening"""
    bx, by = outline(phi, 0.004)
    tx, ty = HC + HA * math.cos(phi), SIDE * HB * math.sin(phi)
    x, y = bx + (tx - bx) * e, by + (ty - by) * e
    rise = max(0.0, 1 - (1 - e) ** 3) ** 0.5
    z = SOLE_H - 0.001 + spring(x) + spline((x + 0.145) / 0.29, H_U, H_Z) * rise
    if lift:
        out = Vector((bx - tx, by - ty, 0)).normalized()
        return Vector((x, y, z)) + out * lift * (1 - 0.6 * e) + Vector((0, 0, lift * e))
    return Vector((x, y, z))

def E(h):
    """e value at which the wall reaches height fraction h"""
    return 1 - (1 - h * h) ** (1 / 3)

def add(name, data, mats):
    for m in mats:
        data.materials.append(m)
    o = bpy.data.objects.new(name, data)
    o.location = ORIGIN
    coll.objects.link(o)
    return o

def mesh(name, verts, faces, mats, thick=0.0, subsurf=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = add(name, me, mats)
    if thick:
        m = o.modifiers.new("Solidify", 'SOLIDIFY')
        m.thickness, m.offset = thick, 0
    if subsurf:
        m = o.modifiers.new("Subsurf", 'SUBSURF')
        m.levels = m.render_levels = subsurf
    return o

def grid(rows, closed=False):
    n = len(rows[0])
    verts = [p for r in rows for p in r]
    faces = []
    for j in range(len(rows) - 1):
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            faces.append((j*n+i, j*n+k, (j+1)*n+k, (j+1)*n+i))
    return verts, faces

def tube(name, paths, r, mat, cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = '3D', r, 3
    cu.use_fill_caps = True
    for path in paths:
        s = cu.splines.new('POLY')
        s.points.add(len(path) - 1)
        for i, p in enumerate(path):
            s.points[i].co = (*p, 1)
        s.use_cyclic_u = cyclic
    return add(name, cu, [mat])

def stitches(name, paths):
    dashes = []
    for path in paths:
        run, travelled = [], 0.0
        for a, b in zip(path, path[1:]):
            steps = max(1, int((b - a).length / 0.0005))
            for k in range(steps):
                travelled += (b - a).length / steps
                if travelled % 0.0065 < 0.004:
                    run.append(a.lerp(b, k / steps))
                else:
                    if len(run) > 1:
                        dashes.append(run)
                    run = []
    tube(name, dashes, 0.0005, THREAD)

# ---------- sole, stripe, insole ----------
N = 96
phis = [2 * math.pi * i / N for i in range(N)]

def ring(z, inset):
    pts = []
    for p in phis:
        x, y = outline(p, inset)
        pts.append(Vector((x, y, z + spring(x))))
    return pts

rows = [ring(0.0, 0.004), ring(0.002, 0.001), ring(0.005, 0),
        ring(SOLE_H - 0.005, 0), ring(SOLE_H - 0.002, 0.001), ring(SOLE_H, 0.004)]
v, f = grid(rows, True)
f += [tuple(range(N)), tuple(range(5 * N, 6 * N))]
mesh("Sn_Sole_Classic", v, f, [SOLE])
tube("Sn_Sole_Classic_Line", [ring(0.009, -0.0002)], 0.0008, MAIN, True)
v = ring(SOLE_H + 0.001, 0.006)
mesh("Sn_Base_Insole", v, [tuple(range(N))], [LINING])

# ---------- upper with exact toe seam ----------
M = 20
rows = [[surf(p, 1 - (1 - j / M) ** 0.5 if j < M else 1) for p in phis] for j in range(M + 1)]
v, f = grid(rows, True)
up = mesh("Sn_Base_Upper", v, f, [MAIN, ACC, LINING])
TOE = 0.072
bm = bmesh.new()
bm.from_mesh(up.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                       plane_co=(TOE, 0, 0), plane_no=(1, 0, 0))
bm.normal_update()
if sum(fc.normal.z * fc.calc_area() for fc in bm.faces) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
for fc in bm.faces:
    fc.material_index = 1 if fc.calc_center_median().x > TOE else 0
    fc.smooth = True
bm.to_mesh(up.data)
bm.free()
tree = BVHTree.FromPolygons([p.co.copy() for p in up.data.vertices],
                            [list(p.vertices) for p in up.data.polygons])
m = up.modifiers.new("Solidify", 'SOLIDIFY')
m.thickness, m.offset, m.material_offset = 0.0022, -1, 2

def on(x, y, lift):
    loc = tree.ray_cast(Vector((x, y, 0.3)), Vector((0, 0, -1)))[0]
    z = loc.z if loc else SOLE_H
    return Vector((x, y, z + lift))

for s in (-1, 1):
    rows = [[on(-0.012 + 0.080 * i / 30, s * (0.0105 + 0.0125 * j / 4), 0.0009)
             for i in range(31)] for j in range(5)]
    v, f = grid(rows)
    mesh(f"Sn_Base_Facing{s}", v, f, [FACING], thick=0.0012)
    base_n = len(up.data.vertices)
parts = [up.data] + [bpy.data.meshes[n] for n in
                     [o.data.name for o in coll.objects if o.name.startswith("Sn_Base_Facing")]]
verts, faces = [], []
for me in parts:
    k = len(verts)
    verts += [p.co.copy() for p in me.vertices]
    faces += [[k + i for i in p.vertices] for p in me.polygons]
tree = BVHTree.FromPolygons(verts, faces)

def line(a, b, lift, n=30, arch=0.0):
    return [on(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
               lift + arch * math.sin(math.pi * i / n)) for i in range(n + 1)]

rim = [surf(p, 1) for p in phis]
up_v = lambda z: Vector((0, 0, z))
tube("Sn_Collar_Slim", [rim], 0.0036, COLLAR, True)
tube("Sn_Collar_Padded", [[p + up_v(0.0008) for p in rim]], 0.0060, COLLAR, True)
stitches("Sn_Collar_Padded_Stitch", [[surf(p, 0.90, 0.0012) for p in phis + phis[:1]]])
tube("Sn_Collar_Double", [rim], 0.0042, COLLAR, True)
tube("Sn_Collar_Double_Top", [[p + up_v(0.0065) for p in rim]], 0.0032, ACC, True)
ribs = [phis[i // 2] + (i % 2) * math.pi / N for i in range(2 * N)]
rows = []
for j in range(7):
    row = []
    for i, p in enumerate(ribs):
        q = surf(p, 1)
        out = Vector((q.x - HC, q.y, 0)).normalized()
        row.append(q + out * (0.0012 * (i % 2) - 0.001 * j / 6) + up_v(0.019 * j / 6))
    rows.append(row)
v, f = grid(rows, True)
mesh("Sn_Collar_Sock", v, f, [COLLAR], thick=0.0022)
tube("Sn_Collar_Sock_Edge", [rows[-1][::2]], 0.0024, COLLAR, True)
stitches("Sn_Base_CollarStitch", [[surf(p, 0.80, 0.0006) for p in phis[N//5: 4*N//5 + 1]]])
stitches("Sn_Toe_Stitched", [line((TOE + d, -0.043), (TOE + d, 0.043), 0.0005, 60)
                          for d in (-0.004, 0.004)])

# ---------- side and heel panels (built on the same surface) ----------
def panel(name, a0, a1, low, high, lift, mat, na=30, nh=8):
    rows = []
    for j in range(nh + 1):
        row = []
        for i in range(na + 1):
            t = i / na
            a = a0 + (a1 - a0) * t
            h = low(t) + (high(t) - low(t)) * j / nh
            row.append(surf(a, E(h), lift))
        rows.append(row)
    v, f = grid(rows)
    mesh(name, v, f, [mat], thick=0.0012)

def counter_top(t):
    return 0.16 + 0.40 * (1 - abs(2 * t - 1) ** 4) ** 0.5

panel("Sn_Base_HeelCounter", math.pi - 1.05, math.pi + 1.05,
      lambda t: 0.05, counter_top, 0.0013, MAIN)
stitches("Sn_Base_CounterStitch", [[surf(math.pi - 1.0 + 2.0 * i / 60,
         E(counter_top(0.024 + 0.952 * i / 60) - 0.05), 0.0026) for i in range(61)]])

def tab_top(t):
    return 0.88 + 0.06 * (1 - abs(2 * t - 1) ** 4) ** 0.5

panel("Sn_Heel_Tab", math.pi - 0.22, math.pi + 0.22, lambda t: 0.60, tab_top,
      0.0020, HEEL, 14, 10)
a, b = math.pi - 0.16, math.pi + 0.16
box = [surf(a, E(0.64 + 0.24 * i / 12), 0.0032) for i in range(13)]
box += [surf(a + (b - a) * i / 12, E(0.88), 0.0032) for i in range(13)]
box += [surf(b, E(0.88 - 0.24 * i / 12), 0.0032) for i in range(13)]
box += [surf(b - (b - a) * i / 12, E(0.64), 0.0032) for i in range(13)]
stitches("Sn_Heel_Tab_Stitch", [box])

# white wedge on the inner side only
panel("Sn_Side_Wedge", 1.20, 2.10, lambda t: 0.05,
      lambda t: 0.12 + 0.30 * smooth(t), 0.0013, STRIPE)
for s in (1, -1):
    for k in range(2):
        a = 1.40 + 0.24 * k
        rows = [[surf(s * (a + 0.10 * i / 4 + 0.22 * j / 10), E(0.06 + 0.66 * j / 10), 0.0015)
                 for i in range(5)] for j in range(11)]
        v, f = grid(rows)
        mesh(f"Sn_Side_Stripes_{k}_{s}", v, f, [STRIPE], thick=0.001)
    rows = []
    for j in range(5):
        row = []
        for i in range(41):
            t = i / 40
            h = 0.10 + 0.50 * t ** 2.2 + (0.20 * (1 - t) ** 0.6 * math.sin(math.pi * t) ** 0.5 + 0.004) * j / 4
            row.append(surf(s * (1.15 + 1.35 * t), E(h), 0.0015))
        rows.append(row)
    v, f = grid(rows)
    mesh(f"Sn_Side_Wave_{s}", v, f, [STRIPE], thick=0.001)

# heel pull loop
top = surf(math.pi, E(0.88), 0.002)
loop = [top + Vector((-0.004 - 0.007 * math.sin(a), 0, 0.013 * (1 - math.cos(a)) - 0.012 * (a / 6.29)))
        for a in [6.29 * i / 30 for i in range(31)]]
tube("Sn_Heel_Loop", [loop], 0.0022, HEEL)

# toe options
dots = []
for i in range(5):
    for j in range(-3 + i // 2, 4 - i // 2):
        c = on(0.088 + 0.008 * i, 0.0065 * j + 0.0032 * (i % 2), 0.0002)
        dots.append([c + Vector((0.0009 * math.cos(a), 0.0009 * math.sin(a), 0))
                     for a in [6.2832 * k / 8 for k in range(9)]])
tube("Sn_Toe_Perforated", dots, 0.00055, FACING)
panel("Sn_Toe_Bumper", -0.85, 0.85, lambda t: 0.02,
      lambda t: 0.20 + 0.34 * math.sin(math.pi * t), 0.0018, SOLE, 40)

# mudguard band
panel("Sn_Guard_Band", 0, 2 * math.pi, lambda t: 0.02, lambda t: 0.22, 0.0021, GUARD, 120, 3)

# sole options
def slab(name, levels, mat):
    v, f = grid([ring(z, i) for z, i in levels], True)
    f += [tuple(range(N)), tuple(range((len(levels) - 1) * N, len(levels) * N))]
    mesh(name, v, f, [mat])

slab("Sn_Sole_Chunky", [(-0.012, 0.002), (-0.009, -0.003), (0.004, -0.0035), (0.008, -0.001),
                        (0.012, -0.003), (SOLE_H - 0.003, -0.002), (SOLE_H, 0.003)], SOLE)
slab("Sn_Sole_Chunky_Tread", [(-0.016, 0.004), (-0.014, -0.002), (-0.010, -0.002), (-0.009, 0.004)], GUM)
slab("Sn_Sole_Gum", [(-0.004, 0.004), (-0.002, -0.0012), (0.006, -0.0012), (0.007, 0.001)], GUM)
slab("Sn_Sole_Gum_Upper", [(0.0065, 0.001), (0.008, -0.0002), (SOLE_H - 0.002, 0), (SOLE_H, 0.004)], SOLE)

# ---------- tongue ----------
front_z = on(-0.008, 0, 0).z
rows = []
for i in range(17):
    t = i / 16                      # 0 = front (hidden under the vamp), 1 = rear tip
    x = -0.002 - 0.044 * t
    z = front_z - 0.005 + 0.009 * smooth(t * 1.4)
    w = 0.020 * (1 if t < 0.75 else math.sqrt(max(0.08, 1 - ((t - 0.75) / 0.25) ** 2)))
    loop = [Vector((x, w * s, z - 0.006 * s * s)) for s in [-1 + k / 4 for k in range(9)]]
    loop += [Vector((x, w * s, z - 0.006 * s * s - 0.004)) for s in [1 - k / 4 for k in range(9)]]
    rows.append(loop)
v, f = grid(rows, True)
f += [tuple(range(18)), tuple(range(16 * 18, 17 * 18))]
mesh("Sn_Base_Tongue", v, f, [TONGUE], subsurf=1)
zl = front_z + 0.0045
tube("Sn_Base_Logo", [[Vector((-0.031 + 0.007 * math.cos(a), 0.007 * math.sin(a), zl))
                  for a in [2 * math.pi * i / 32 for i in range(32)]]], 0.0007, THREAD, True)

# ---------- eyelets, flat laces, bow ----------
ex = [-0.006 + 0.0125 * i for i in range(6)]
EY = 0.015
for s in (-1, 1):
    tube(f"Sn_Base_Eyelet_{s}", [[on(x + 0.0024 * math.cos(a), s * EY + 0.0024 * math.sin(a), 0.0008)
          for a in [2 * math.pi * i / 16 for i in range(16)]] for x in ex], 0.0009, EYE, True)
stitches("Sn_Base_EyestayStitch", [line((-0.014, s * 0.022), (0.066, s * 0.020), 0.0005)
                              for s in (-1, 1)])

def ribbon(name, path, w=0.0042):
    rows = [[], []]
    for i, p in enumerate(path):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        side = d.cross(Vector((0, 0, 1))).normalized() * w / 2
        rows[0].append(p - side)
        rows[1].append(p + side)
    v, f = grid(rows)
    mesh(name, v, f, [LACE], thick=0.0012)
    tube(name.replace("Flat", "Round"), [path], 0.0017, LACE)

for i in range(5):
    ribbon(f"Sn_Lace_Flat_A{i}", line((ex[i], -EY), (ex[i+1], EY), 0.0017, 20, 0.0018))
    ribbon(f"Sn_Lace_Flat_B{i}", line((ex[i], EY), (ex[i+1], -EY), 0.0017, 20, 0.0032))
ribbon("Sn_Lace_Flat_Toe", line((ex[5], -EY), (ex[5], EY), 0.0017, 20, 0.0012))

knot = on(ex[0], 0, 0.0065)
bow = []
for s in (-1, 1):
    bow.append([knot + Vector((0.008 * math.sin(a) * s * 0.5 - 0.004 * math.sin(a / 2),
                               s * 0.016 * math.sin(a / 2),
                               -0.002 * math.sin(a / 2) + 0.003 * math.sin(a)))
                for a in [2 * math.pi * i / 30 for i in range(31)]])
    bow.append([knot, on(ex[0] + 0.008, s * 0.012, 0.006), on(ex[0] + 0.020, s * 0.022, 0.003)])
tube("Sn_Base_Bow", bow, 0.0018, LACE)
tube("Sn_Base_Knot", [[knot + Vector((0, -0.003, 0)), knot + Vector((0, 0.003, 0))]], 0.0035, LACE)

# ---------- group, UVs for texturing, show chosen style ----------
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in coll.objects if o.name.startswith("Sn_") and o.type == 'CURVE']:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    name = o.name
    bpy.data.objects.remove(o)
    n = bpy.data.objects.new(name, me)
    n.location = ORIGIN
    coll.objects.link(n)

shoe = bpy.data.objects.new("Sn_Shoe", None)
shoe.location = ORIGIN
coll.objects.link(shoe)
meshes = [o for o in coll.objects if o.name.startswith("Sn_") and o.type == 'MESH']
for o in meshes:
    o.parent, o.location = shoe, (0, 0, 0)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
for o in meshes:
    bits = o.name.split("_")
    if bits[1] in CHOICE:
        hidden = CHOICE[bits[1]] != bits[2]
        o.hide_set(hidden)
        o.hide_render = hidden
bpy.ops.object.select_all(action='DESELECT')

print("Sneaker built:", FOOT)
