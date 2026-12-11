# STEP 2 of the yard upgrade: car parking for the office staff (where Roma drew the lines) + 3 low-poly cars.
#  - left of the entrance stairs: 4 bays, cars nose to the building
#  - right of the stairs, between the landing and the curved walkway: 2 wide bays
# Clear of the truck route. New objects: "gd_parking_lines", "gd_cars" (delete them to remove). Run again = rebuilt.
CARS = [  # (bay centre x, y, heading deg: 90 = nose to the building, colour)
    (284.05, 23.0, 90, 'white'),
    (289.05, 23.0, 90, 'graphite'),
    (302.15, 29.9, 90, 'silver'),
]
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
# ---------------- cars (low-poly, ~4.6 x 1.85 m)
bm = bmesh.new()
SLOT = {'white': 0, 'silver': 1, 'graphite': 2}; GLASS, TYRE, HEAD, TAIL = 3, 4, 5, 6
def prism(profile, half_w, slot, M):
    """side profile [(along, up)] extruded across the car width (+-half_w)"""
    L = [bm.verts.new(M @ Vector((a, -half_w, z))) for a, z in profile]
    R = [bm.verts.new(M @ Vector((a, half_w, z))) for a, z in profile]
    bm.faces.new(L[::-1]).material_index = slot; bm.faces.new(R).material_index = slot
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((L[i], L[j], R[j], R[i])).material_index = slot
def car(x, y, heading, colour):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(heading), 4, 'Z')
    s = SLOT[colour]
    prism([(-2.3, 0.3), (2.3, 0.3), (2.32, 0.62), (2.1, 0.84), (-2.2, 0.92), (-2.32, 0.7)], 0.92, s, M)   # body
    prism([(1.2, 0.9), (0.45, 1.36), (-1.05, 1.4), (-1.9, 0.94)], 0.8, GLASS, M)                          # windows
    prism([(0.42, 1.36), (-1.02, 1.4), (-1.04, 1.44), (0.4, 1.4)], 0.74, s, M)                            # roof
    for a in (1.42, -1.42):                                                                               # wheels
        for side in (-1, 1):
            res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.33, radius2=0.33,
                                        depth=0.24, matrix=M @ Matrix.Translation((a, side * 0.83, 0.33)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = TYRE
    for side in (-1, 1):                                                                                  # lights
        box(2.28, 2.34, side * 0.78 - 0.17, side * 0.78 + 0.17, 0.62, 0.74, HEAD, M)
        box(-2.36, -2.3, side * 0.76 - 0.17, side * 0.76 + 0.17, 0.72, 0.82, TAIL, M)
for x, y, h, c in CARS: car(x, y, h, c)
me = bpy.data.meshes.new('gd_cars'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
me.materials.append(mat('GD_car_white', (0.85, 0.86, 0.87), 0.25, 0.1))
me.materials.append(mat('GD_car_silver', (0.55, 0.57, 0.6), 0.25, 0.6))
me.materials.append(mat('GD_car_graphite', (0.06, 0.065, 0.075), 0.3, 0.4))
me.materials.append(mat('GD_car_glass', (0.015, 0.02, 0.03), 0.05))
me.materials.append(mat('GD_car_tyre', (0.02, 0.02, 0.02), 0.8))
me.materials.append(mat('GD_car_head', (0.9, 0.9, 0.85), 0.2))
me.materials.append(mat('GD_car_tail', (0.5, 0.02, 0.02), 0.3))
ob = bpy.data.objects.new('gd_cars', me); coll().objects.link(ob)
bpy.ops.wm.save_mainfile()
print('[grandar] step 2: parking lines (4 + 2 bays) and %d cars; saved' % len(CARS))
