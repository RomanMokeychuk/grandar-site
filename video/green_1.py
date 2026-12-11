# STEP 1 of the yard upgrade: a lawn strip with a concrete curb along the office's side wall (right of the front)
# with a row of 4 "shaped" low-poly trees (trunk, side branches, faceted ball crowns). Clear of the truck route and of the
# planned car parking. New objects: "gd_lawn_1", "gd_trees_1" (delete them to remove). Run again = rebuilt.
TREES = 7
SEED = 3
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
sc = bpy.context.scene
assert sc.get('gd_xmap'), 'expects the reshaped layout (reshape.py)'
LAWNS = [                                    # convex outlines, counter-clockwise, current layout (metres)
    [(307.3, 29.0), (315.4, 29.0), (315.4, 51.8), (307.3, 51.8)],          # lawn along the office's side wall
]
TREE_AT = [(309.0, 30.8, 'branchy'), (313.5, 33.6, 'ball'), (309.4, 37.4, 'cone'), (313.2, 40.9, 'twin'),
           (308.9, 44.2, 'column'), (313.6, 47.6, 'branchy'), (309.3, 50.3, 'ball')]   # thinned, every tree different
def inset(poly, d):                          # convex CCW polygon moved inwards by d
    P = [Vector(p) for p in poly]; n = len(P); L = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; t = (b - a).normalized(); nn = Vector((-t.y, t.x))
        L.append((a + nn * d, t))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = L[i - 1], L[i]
        den = d1.x * d2.y - d1.y * d2.x
        u = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den if abs(den) > 1e-9 else 0
        out.append(p1 + d1 * u)
    return out
def coll():
    g = next((o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.split('.')[0] == 'mesh_0'), None)
    return g.users_collection[0] if g and g.users_collection else sc.collection
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m
for nm in ('gd_lawn_1', 'gd_trees_1'):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o)
# ---------------- lawn: curb ring (slot 1) + grass top (slot 0)
CURB, ZC, ZG = 0.22, 0.16, 0.12
bm = bmesh.new()
def prism(poly, za, zb, slot):            # flat-topped block over a convex polygon
    bot = [bm.verts.new((p.x, p.y, za)) for p in poly]; top = [bm.verts.new((p.x, p.y, zb)) for p in poly]
    bm.faces.new(top).material_index = slot
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        bm.faces.new((bot[i], bot[j], top[j], top[i])).material_index = slot
for poly in LAWNS:
    prism([Vector(p) for p in poly], 0.0, ZC, 1)          # concrete curb (the block's rim shows around the grass)
    prism(inset(poly, CURB), 0.0, ZC + 0.005, 0)          # grass, a hair above the curb inside it
me = bpy.data.meshes.new('gd_lawn_1'); bm.to_mesh(me); bm.free()
me.materials.append(mat('GD_lawn', (0.075, 0.2, 0.035), 0.85))
me.materials.append(mat('GD_curb', (0.42, 0.42, 0.41), 0.7))
lawn = bpy.data.objects.new('gd_lawn_1', me); coll().objects.link(lawn)
# ---------------- low-poly round trees (like the reference: faceted ball crowns on a tapered trunk)
rnd = random.Random(SEED)
bm = bmesh.new()
def crown(c, r, slot):
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
    for v in res['verts']:
        d = v.co - c
        v.co = c + d * (1 + rnd.uniform(-0.09, 0.09)); v.co.z = c.z + (v.co.z - c.z) * 0.92
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = slot
def limb(p0, p1, r0, r1):                    # tapered 6-sided branch from p0 to p1
    d = p1 - p0
    m = Matrix.Translation((p0 + p1) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r0, radius2=r1, depth=d.length, matrix=m)
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = 2
def tree(p):                                 # "shaped" tree like the reference: trunk, 2-3 side branches, big top crown
    base = Vector((p.x, p.y, ZG)); s = rnd.uniform(0.9, 1.1)
    lean = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.35, 0.35), 0))
    top = base + (Vector((0, 0, 3.7)) + lean) * s
    limb(base, top, 0.30 * s, 0.17 * s)
    g = rnd.choice((0, 1))
    crown(top + Vector((0, 0, 1.25 * s)), 1.75 * s, g)                         # big top crown
    side = rnd.choice((1, -1)); n = rnd.choice((2, 3))
    for k in range(n):
        h = rnd.uniform(0.45, 0.7); a0 = base.lerp(top, h)
        ang = math.radians(0 if (k % 2 == 0) == (side > 0) else 180) + rnd.uniform(-0.6, 0.6)
        L = rnd.uniform(1.4, 2.0) * s
        d = Vector((math.cos(ang), math.sin(ang) * 0.45, rnd.uniform(0.55, 0.9))).normalized()
        a1 = a0 + d * L
        limb(a0, a1, 0.13 * s, 0.07 * s)
        crown(a1 + Vector((0, 0, 0.45 * s)), rnd.uniform(0.75, 1.05) * s, 1 - g)   # crown at the branch end
        if rnd.random() < 0.5:
            crown(a1 + d * 0.5 + Vector((0, 0, -0.1)), rnd.uniform(0.5, 0.7) * s, g)
    if rnd.random() < 0.7:                   # little lobe low on the trunk, like the reference
        q = base.lerp(top, 0.38); ang = rnd.uniform(0, 2 * math.pi)
        crown(q + Vector((math.cos(ang) * 0.35, math.sin(ang) * 0.5, 0)), 0.62 * s, 1 - g)
def cone_layer(c, r, h, slot):                # one low-poly cone tier of a fir
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=r, radius2=0.02, depth=h,
                                matrix=Matrix.Translation(c + Vector((0, 0, h / 2))) @ Matrix.Rotation(rnd.uniform(0, 1), 4, 'Z'))
    for v in res['verts']: v.co += Vector((rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), 0))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = slot
def ball(p):                                 # round maple: short trunk, one big faceted ball + two small ones
    b = Vector((p.x, p.y, ZG)); t = b + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 2.4))
    limb(b, t, 0.28, 0.18); g = rnd.choice((0, 1))
    crown(t + Vector((0, 0, 1.5)), 2.0, g)
    for k in range(2):
        a = rnd.uniform(0, 2 * math.pi); crown(t + Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, 0.5)), 0.9, 1 - g)
def column(p):                               # columnar tree: stacked balls getting smaller upwards
    b = Vector((p.x, p.y, ZG)); t = b + Vector((0, 0, 1.6)); limb(b, t, 0.24, 0.16); g = rnd.choice((0, 1))
    z = 1.6
    for r in (1.35, 1.2, 1.0, 0.7):
        crown(b + Vector((rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), z + r)), r, g); z += r * 1.35; g = 1 - g
def cone(p):                                 # low-poly fir: 3 tiers
    b = Vector((p.x, p.y, ZG)); limb(b, b + Vector((0, 0, 1.3)), 0.22, 0.15)
    z = 1.0
    for r, h in ((2.0, 2.4), (1.55, 2.1), (1.05, 1.9)):
        cone_layer(b + Vector((0, 0, z)), r, h, 0); z += h * 0.55
def twin(p):                                 # two trunks splitting in a V, a crown on each
    b = Vector((p.x, p.y, ZG)); fork = b + Vector((0, 0, 1.3)); limb(b, fork, 0.3, 0.22); g = rnd.choice((0, 1))
    a = rnd.uniform(0, math.pi)
    for sgn, hh, r in ((1, 3.3, 1.5), (-1, 2.7, 1.25)):
        e = fork + Vector((math.cos(a) * 1.1 * sgn, math.sin(a) * 0.6 * sgn, hh))
        limb(fork, e, 0.18, 0.1); crown(e + Vector((0, 0, r * 0.7)), r, g); g = 1 - g
KINDS = {'branchy': lambda p: tree(p), 'ball': ball, 'column': column, 'cone': cone, 'twin': twin}
for x, y, kind in TREE_AT[:TREES]: KINDS[kind](Vector((x, y)))
me = bpy.data.meshes.new('gd_trees_1'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
me.materials.append(mat('GD_tree_green', (0.06, 0.26, 0.04), 0.8))
me.materials.append(mat('GD_tree_green2', (0.09, 0.32, 0.05), 0.8))
me.materials.append(mat('GD_tree_trunk', (0.2, 0.08, 0.03), 0.9))
tr = bpy.data.objects.new('gd_trees_1', me); coll().objects.link(tr)
bpy.ops.wm.save_mainfile()
print('[grandar] step 1: %d lawns with a curb + %d trees of 5 kinds; saved' % (len(LAWNS), min(TREES, len(TREE_AT))))
