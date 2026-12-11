# STEP 1 of the yard upgrade: two lawns with a concrete curb - the empty corner right of the office front and an
# island inside the curved walkway - with 4 neat low-poly round trees (3 + 1). Clear of the truck route and of the
# planned car parking. New objects: "gd_lawn_1", "gd_trees_1" (delete them to remove). Run again = rebuilt.
TREES = 4
SEED = 3
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
sc = bpy.context.scene
assert sc.get('gd_xmap'), 'expects the reshaped layout (reshape.py)'
LAWNS = [                                    # convex outlines, counter-clockwise, current layout (metres)
    [(308.5, 29.0), (318.0, 29.0), (318.0, 40.0), (308.5, 40.0)],          # corner right of the office front
    [(296.0, 14.5), (306.0, 14.5), (306.0, 19.3), (296.0, 19.3)],          # island inside the curved walkway
]
TREE_AT = [(311.0, 31.5), (315.5, 33.2), (312.2, 37.5), (301.0, 16.9)]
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
def tree(p):
    h = rnd.uniform(2.3, 2.8); r = rnd.uniform(1.9, 2.3); lean = rnd.uniform(-0.08, 0.08)
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=0.26, radius2=0.15, depth=h,
                                matrix=Matrix.Translation((p.x, p.y, ZG + h / 2)) @ Matrix.Rotation(lean, 4, 'X'))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = 2
    top = Vector((p.x, p.y + math.sin(lean) * h, ZG + h + r * 0.75))
    g = rnd.choice((0, 1))
    crown(top, r, g)
    for k in range(rnd.choice((1, 2))):      # 1-2 smaller lobes for a natural outline
        a = rnd.uniform(0, 2 * math.pi)
        crown(top + Vector((math.cos(a) * r * 0.6, math.sin(a) * r * 0.6, rnd.uniform(-0.5, 0.2))), r * rnd.uniform(0.55, 0.7), 1 - g)
for p in TREE_AT[:TREES]: tree(Vector(p))
me = bpy.data.meshes.new('gd_trees_1'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
me.materials.append(mat('GD_tree_green', (0.06, 0.26, 0.04), 0.8))
me.materials.append(mat('GD_tree_green2', (0.09, 0.32, 0.05), 0.8))
me.materials.append(mat('GD_tree_trunk', (0.2, 0.08, 0.03), 0.9))
tr = bpy.data.objects.new('gd_trees_1', me); coll().objects.link(tr)
bpy.ops.wm.save_mainfile()
print('[grandar] step 1: %d lawns with a curb + %d round trees; saved' % (len(LAWNS), min(TREES, len(TREE_AT))))
