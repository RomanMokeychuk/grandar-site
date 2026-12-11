# STEP 2 of the yard upgrade: parking for the office staff (where Roma drew the lines) + delivery vans
# (compact Caddy-like and high-roof Sprinter-like; generic shapes, no brand marks).
#  - left of the entrance stairs: 4 bays, cars nose to the building
#  - right of the stairs, between the landing and the curved walkway: 2 wide bays
# Clear of the truck route. New objects: "gd_parking_lines", "gd_cars" (delete them to remove). Run again = rebuilt.
VANS = [  # (bay centre x, nose y, heading deg: 90 = nose to the building, type, colour)
    (284.05, 25.3, 90, 'caddy', 'white'),
    (286.55, 25.3, 90, 'caddy', 'graphite'),
    (291.55, 25.3, 90, 'sprinter', 'white'),
    (302.15, 32.4, 90, 'sprinter', 'silver'),
]
STRIPE_ON_WHITE = True   # thin gold company stripe along the sides of the white vans (no logos)
import bpy, bmesh, math
from mathutils import Vector, Matrix
sc = bpy.context.scene
assert sc.get('gd_xmap'), 'expects the reshaped layout (reshape.py)'
for nm in ('gd_parking_lines', 'gd_cars'):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o)
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m
def coll():
    g = next((o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.split('.')[0] == 'mesh_0'), None)
    return g.users_collection[0] if g and g.users_collection else sc.collection
# ---------------- painted lines
bm = bmesh.new()
def box(x0, x1, y0, y1, z0, z1, slot=0, M=None):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
        if M is not None: v.co = M @ v.co
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = slot
W, Z0, Z1 = 0.07, 0.02, 0.05                     # half line width, paint height
def line_y(x, y0, y1): box(x - W, x + W, y0, y1, Z0, Z1)
def line_x(y, x0, x1): box(x0 - W, x1 + W, y - W, y + W, Z0, Z1)
for k in range(5): line_y(282.8 + 2.5 * k, 20.5, 25.5)          # left of the stairs: 4 bays
line_x(25.5, 282.8, 292.8)
for x in (300.6, 303.7, 306.8): line_y(x, 27.2, 32.6)            # right of the stairs: 2 wide bays
line_x(32.6, 300.6, 306.8)
me = bpy.data.meshes.new('gd_parking_lines'); bm.to_mesh(me); bm.free()
me.materials.append(mat('GD_line_paint', (0.85, 0.85, 0.82), 0.6))
ob = bpy.data.objects.new('gd_parking_lines', me); coll().objects.link(ob)
# ---------------- vans: compact "Caddy-like" and big high-roof "Sprinter-like" (generic, no brand marks)
bm = bmesh.new()
SLOT = {'white': 0, 'silver': 1, 'graphite': 2}; GLASS, TYRE, HEAD, TAIL, GRILLE, GOLD = 3, 4, 5, 6, 7, 8
def prism(profile, half_w, slot, M):
    """side profile [(along, up)] extruded across the width (+-half_w)"""
    L = [bm.verts.new(M @ Vector((a, -half_w, z))) for a, z in profile]
    R = [bm.verts.new(M @ Vector((a, half_w, z))) for a, z in profile]
    bm.faces.new(L[::-1]).material_index = slot; bm.faces.new(R).material_index = slot
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((L[i], L[j], R[j], R[i])).material_index = slot
SPEC = {
    # length, half width, wheel radius, wheel x (front, rear), body profile, cab glass profile, stripe z
    'caddy': (4.5, 0.92, 0.32, (1.45, -1.4),
              [(-2.25, 0.3), (2.25, 0.3), (2.28, 0.64), (2.16, 0.86), (1.3, 1.0), (0.55, 1.8), (0.35, 1.86), (-2.2, 1.86), (-2.27, 1.7)],
              [(1.36, 0.98), (0.58, 1.79), (-0.25, 1.79), (-0.25, 1.05)], 0.95),
    'sprinter': (5.9, 1.0, 0.37, (2.0, -1.65),
              [(-2.95, 0.36), (2.95, 0.36), (2.98, 0.76), (2.9, 1.05), (2.15, 1.3), (1.6, 2.45), (1.35, 2.62), (-2.92, 2.62), (-2.96, 2.5)],
              [(2.2, 1.29), (1.64, 2.43), (0.85, 2.43), (0.85, 1.35)], 1.1),
}
def van(x, nose_y, heading, kind, colour):
    Ln, hw, rw, (wf, wr), body, glass, zs = SPEC[kind]
    hd = math.radians(heading)
    cx, cy = x - math.cos(hd) * Ln / 2, nose_y - math.sin(hd) * Ln / 2     # centre from the nose position
    M = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(hd, 4, 'Z')
    s = SLOT[colour]
    prism(body, hw, s, M)
    prism(glass, hw + 0.012, GLASS, M)                  # windscreen + cab side windows (pokes out slightly)
    for a in (wf, wr):                                  # wheels
        for side in (-1, 1):
            res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=rw, radius2=rw, depth=0.26,
                                        matrix=M @ Matrix.Translation((a, side * (hw - 0.1), rw)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = TYRE
    fx = body[2][0]                                     # front face
    box(fx - 0.03, fx + 0.03, -hw * 0.55, hw * 0.55, body[2][1] - 0.05, body[3][1] - 0.04, GRILLE, M)
    for side in (-1, 1):                                # head / tail lights
        box(fx - 0.02, fx + 0.04, side * (hw - 0.22) - 0.16, side * (hw - 0.22) + 0.16, body[2][1] + 0.08, body[3][1] - 0.02, HEAD, M)
        rx = body[-1][0]
        box(rx - 0.05, rx + 0.01, side * (hw - 0.08) - 0.06, side * (hw - 0.08) + 0.06, 0.8, 1.35 if kind == 'sprinter' else 1.15, TAIL, M)
    if STRIPE_ON_WHITE and colour == 'white':           # thin gold stripe along both sides
        for side in (-1, 1):
            box(body[0][0] + 0.25, fx - 0.5, side * hw - 0.01, side * hw + 0.01, zs, zs + 0.09, GOLD, M)
    box(body[0][0] - 0.06, body[1][0] + 0.06, -hw + 0.04, hw - 0.04, 0.3, 0.42, GRILLE, M)   # dark bumpers/sills
for x, ny, h, k, c in VANS: van(x, ny, h, k, c)
me = bpy.data.meshes.new('gd_cars'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
me.materials.append(mat('GD_car_white', (0.85, 0.86, 0.87), 0.25, 0.1))
me.materials.append(mat('GD_car_silver', (0.55, 0.57, 0.6), 0.25, 0.6))
me.materials.append(mat('GD_car_graphite', (0.06, 0.065, 0.075), 0.3, 0.4))
me.materials.append(mat('GD_car_glass', (0.015, 0.02, 0.03), 0.05))
me.materials.append(mat('GD_car_tyre', (0.02, 0.02, 0.02), 0.8))
me.materials.append(mat('GD_car_head', (0.9, 0.9, 0.85), 0.2))
me.materials.append(mat('GD_car_tail', (0.5, 0.02, 0.02), 0.3))
me.materials.append(mat('GD_car_grille', (0.025, 0.027, 0.03), 0.5))
me.materials.append(mat('GD_van_gold', (0.75, 0.52, 0.12), 0.35, 0.6))
ob = bpy.data.objects.new('gd_cars', me); coll().objects.link(ob)
bpy.ops.wm.save_mainfile()
print('[grandar] step 2: parking lines (4 + 2 bays) and %d vans; saved' % len(VANS))
