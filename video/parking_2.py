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
# ---------------- vans: compact "Caddy-like" and big high-roof "Sprinter-like" (generic shapes, no brand marks)
# rounded body (bevelled + slight tumblehome), inset glass, wheel arches, rims, mirrors, lights, door seams, plates
bm = bmesh.new()
SLOT = {'white': 0, 'silver': 1, 'graphite': 2}
GLASS, TYRE, HEAD, TAIL, TRIM, GOLD, RIM, PLATE = 3, 4, 5, 6, 7, 8, 9, 10
SPEC = {
  'caddy': dict(hw=0.92, H=1.84, belt=1.05, r=0.32, wheels=(1.45, -1.4), taper=0.10,
    body=[(-2.25, 0.36), (2.02, 0.36), (2.2, 0.44), (2.27, 0.62), (2.24, 0.84), (2.05, 0.94), (1.6, 1.0), (1.25, 1.05),
          (0.55, 1.72), (0.3, 1.83), (-2.05, 1.85), (-2.2, 1.8), (-2.27, 1.6), (-2.27, 0.5)],
    shield=((1.25, 1.05), (0.55, 1.72)),
    side_windows=[[(1.08, 1.11), (0.55, 1.62), (-0.3, 1.62), (-0.3, 1.11)]],
    seams=[1.22, -0.42, -0.58, -1.75], slide=(-0.58, -1.95, 1.5), head_z=(0.66, 0.84), tail_z=(0.8, 1.35),
    rear_window=(1.25, 1.7), stripe_z=0.97, rear_split=False),
  'sprinter': dict(hw=1.0, H=2.62, belt=1.35, r=0.37, wheels=(2.0, -1.68), taper=0.08,
    body=[(-2.96, 0.42), (2.7, 0.42), (2.92, 0.5), (2.98, 0.74), (2.95, 0.98), (2.82, 1.14), (2.55, 1.25), (2.3, 1.32),
          (1.75, 2.25), (1.55, 2.45), (1.2, 2.6), (-2.82, 2.62), (-2.95, 2.55), (-2.97, 0.55)],
    shield=((2.3, 1.32), (1.75, 2.25)),
    side_windows=[[(2.03, 1.42), (1.6, 2.15), (0.92, 2.15), (0.92, 1.42)]],
    seams=[2.12, 0.8, 0.62, -0.95], slide=(0.62, -2.6, 1.72), head_z=(0.86, 1.1), tail_z=(0.75, 1.55),
    rear_window=(1.7, 2.35), stripe_z=1.12, rear_split=True),
}
def hwf(sp, z):                               # half width at height z (sides lean in above the belt line)
    t = max(0.0, (z - sp['belt']) / (sp['H'] - sp['belt']))
    return sp['hw'] * (1 - sp['taper'] * t)
def x_at(sp, z, front=True):                  # body outline x at height z, on the front or the rear
    P = sp['body']; xs = []
    for (a0, z0), (a1, z1) in zip(P, P[1:] + P[:1]):
        if (z0 - z) * (z1 - z) <= 0 and z0 != z1:
            xs.append(a0 + (a1 - a0) * (z - z0) / (z1 - z0))
    return (max(xs) if front else min(xs)) if xs else 0.0
def add_tmp(tb):                              # append a temporary bmesh to the main one
    tmp = bpy.data.meshes.new('gd_tmp'); tb.to_mesh(tmp); tb.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
def face(pts, slot, M):
    bm.faces.new([bm.verts.new(M @ Vector(p)) for p in pts]).material_index = slot
def side_poly(sp, poly, s, slot, M, off=0.014):
    pts = [(a, s * (hwf(sp, z) + off), z) for a, z in poly]
    face(pts if s > 0 else pts[::-1], slot, M)
def side_strip(sp, a0, a1, z0, z1, s, slot, M, off=0.012):
    side_poly(sp, [(a0, z0), (a1, z0), (a1, z1), (a0, z1)], s, slot, M, off)
def van(x, nose_y, heading, kind, colour):
    sp = SPEC[kind]; P = sp['body']; hw = sp['hw']; r = sp['r']
    L = max(a for a, z in P) - min(a for a, z in P)
    hd = math.radians(heading)
    front = max(a for a, z in P)
    M = Matrix.Translation((x - math.cos(hd) * front, nose_y - math.sin(hd) * front, 0)) @ Matrix.Rotation(hd, 4, 'Z')
    body = SLOT[colour]
    # body: profile extruded across the width, sides leaning in, all sharp edges rounded off
    tb = bmesh.new()
    Lv = [tb.verts.new(M @ Vector((a, -hwf(sp, z), z))) for a, z in P]
    Rv = [tb.verts.new(M @ Vector((a, hwf(sp, z), z))) for a, z in P]
    tb.faces.new(Lv[::-1]); tb.faces.new(Rv)
    for i in range(len(P)):
        j = (i + 1) % len(P); tb.faces.new((Lv[i], Lv[j], Rv[j], Rv[i]))
    tb.normal_update()
    sharp = [e for e in tb.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.3]
    bmesh.ops.bevel(tb, geom=sharp, offset=0.07, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    for f in tb.faces: f.material_index = body; f.smooth = True
    add_tmp(tb)
    # windscreen (inset on the sloping front), cab side windows, rear windows
    (b0, z0), (b1, z1) = sp['shield']; t = Vector((b1 - b0, z1 - z0)); n = Vector((t.y, -t.x)).normalized() * 0.014
    pa = Vector((b0, z0)) + t * 0.06; pb = Vector((b0, z0)) + t * 0.93
    face([(pa.x + n.x, -(hwf(sp, pa.y) - 0.12), pa.y + n.y), (pa.x + n.x, hwf(sp, pa.y) - 0.12, pa.y + n.y),
          (pb.x + n.x, hwf(sp, pb.y) - 0.16, pb.y + n.y), (pb.x + n.x, -(hwf(sp, pb.y) - 0.16), pb.y + n.y)], GLASS, M)
    for s in (-1, 1):
        for poly in sp['side_windows']: side_poly(sp, poly, s, GLASS, M)
    rz0, rz1 = sp['rear_window']; rx = x_at(sp, (rz0 + rz1) / 2, False) - 0.014
    if sp['rear_split']:
        for s in (-1, 1): face([(rx, s * 0.06, rz0), (rx, s * (hw - 0.2), rz0), (rx, s * (hw - 0.22), rz1), (rx, s * 0.06, rz1)][::s], GLASS, M)
        face([(rx - 0.001, -0.008, 0.55), (rx - 0.001, 0.008, 0.55), (rx - 0.001, 0.008, sp['H'] - 0.12), (rx - 0.001, -0.008, sp['H'] - 0.12)][::-1], TRIM, M)
    else:
        face([(rx, -(hw - 0.2), rz0), (rx, hw - 0.2, rz0), (rx, hw - 0.24, rz1), (rx, -(hw - 0.24), rz1)][::-1], GLASS, M)
    # door seams, sliding-door rail, side rubbing strip, gold company stripe on white vans
    for s in (-1, 1):
        for a in sp['seams']:
            zt = sp['H'] - 0.18 if a < sp['shield'][1][0] else sp['belt'] + 0.6
            side_strip(sp, a - 0.008, a + 0.008, 0.5, min(zt, sp['H'] - 0.15), s, TRIM, M)
        a0, a1, zr = sp['slide']; side_strip(sp, a1, a0, zr, zr + 0.025, s, TRIM, M)
        side_strip(sp, min(a for a, z in P) + 0.15, front - 0.35, 0.55, 0.66, s, TRIM, M, off=0.02)
        if STRIPE_ON_WHITE and colour == 'white':
            side_strip(sp, min(a for a, z in P) + 0.3, sp['seams'][0] - 0.1, sp['stripe_z'], sp['stripe_z'] + 0.07, s, GOLD, M)
        # mirror on a short arm next to the windscreen
        ma = sp['shield'][0][0] - 0.12; mz = sp['belt'] + 0.32; wy = s * hwf(sp, mz)
        box(ma - 0.05, ma + 0.05, min(wy, wy + s * 0.2), max(wy, wy + s * 0.2), mz - 0.02, mz + 0.02, TRIM, M)
        box(ma - 0.06, ma + 0.04, min(wy + s * 0.14, wy + s * 0.3), max(wy + s * 0.14, wy + s * 0.3), mz - 0.08, mz + 0.22, TRIM, M)
    # front: bumper, grille, headlights, blank plate;  rear: bumper, tall tail lights, blank plate
    fz = 0.55; fx = x_at(sp, fz)
    box(fx - 0.12, fx + 0.05, -hw + 0.03, hw - 0.03, P[0][1], P[0][1] + 0.3, TRIM, M)
    h0, h1 = sp['head_z']; hx = x_at(sp, (h0 + h1) / 2) + 0.012
    face([(hx, -(hw - 0.42), h0), (hx, hw - 0.42, h0), (hx, hw - 0.42, h1), (hx, -(hw - 0.42), h1)][::-1], TRIM, M)
    for s in (-1, 1):
        face([(hx, s * (hw - 0.4), h0 + 0.02), (hx, s * (hw - 0.1), h0 + 0.02), (hx, s * (hw - 0.12), h1), (hx, s * (hw - 0.4), h1)][::s], HEAD, M)
    face([(fx + 0.06, -0.26, P[0][1] + 0.08), (fx + 0.06, 0.26, P[0][1] + 0.08), (fx + 0.06, 0.26, P[0][1] + 0.2), (fx + 0.06, -0.26, P[0][1] + 0.2)][::-1], PLATE, M)
    bx = x_at(sp, 0.6, False)
    box(bx - 0.06, bx + 0.1, -hw + 0.03, hw - 0.03, P[0][1] - 0.02, P[0][1] + 0.24, TRIM, M)
    t0, t1 = sp['tail_z']; tx = x_at(sp, (t0 + t1) / 2, False) - 0.012
    for s in (-1, 1):
        face([(tx, s * (hw - 0.05), t0), (tx, s * (hw - 0.2), t0), (tx, s * (hw - 0.2), t1), (tx, s * (hw - 0.05), t1)][::s], TAIL, M)
    face([(bx - 0.07, -0.26, P[0][1] + 0.3), (bx - 0.07, 0.26, P[0][1] + 0.3), (bx - 0.07, 0.26, P[0][1] + 0.42), (bx - 0.07, -0.26, P[0][1] + 0.42)], PLATE, M)
    # wheels: tyre + rim + dark arch trim around each
    for a in sp['wheels']:
        for s in (-1, 1):
            yc = s * (hw - 0.14)
            res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=r, radius2=r, depth=0.26,
                                        matrix=M @ Matrix.Translation((a, yc, r)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = TYRE; f.smooth = True
            res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=r * 0.62, radius2=r * 0.62, depth=0.02,
                                        matrix=M @ Matrix.Translation((a, yc + s * 0.135, r)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = RIM
            N = 10; ri, ro = r + 0.04, r + 0.13
            for k in range(N):
                th0, th1 = math.pi * k / N, math.pi * (k + 1) / N
                quad = [(a + ri * math.cos(th0), r + ri * math.sin(th0)), (a + ro * math.cos(th0), r + ro * math.sin(th0)),
                        (a + ro * math.cos(th1), r + ro * math.sin(th1)), (a + ri * math.cos(th1), r + ri * math.sin(th1))]
                side_poly(sp, quad, s, TRIM, M, off=0.018)
for x, ny, h, k, c in VANS: van(x, ny, h, k, c)
me = bpy.data.meshes.new('gd_cars'); bm.to_mesh(me); bm.free()
me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(35)
def paint(name, rgb, rough, metal, coat):
    m = mat(name, rgb, rough, metal)
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    if 'Clearcoat' in b.inputs: b.inputs['Clearcoat'].default_value = coat
    return m
me.materials.append(paint('GD_van_white', (0.86, 0.87, 0.88), 0.22, 0.0, 0.6))
me.materials.append(paint('GD_van_silver', (0.5, 0.52, 0.55), 0.25, 0.75, 0.6))
me.materials.append(paint('GD_van_graphite', (0.045, 0.05, 0.058), 0.25, 0.5, 0.6))
me.materials.append(mat('GD_van_glass', (0.01, 0.014, 0.02), 0.04, 0.2))
me.materials.append(mat('GD_van_tyre', (0.018, 0.018, 0.02), 0.85))
me.materials.append(mat('GD_van_head', (0.85, 0.87, 0.9), 0.08, 0.6))
me.materials.append(mat('GD_van_tail', (0.45, 0.015, 0.01), 0.2))
me.materials.append(mat('GD_van_trim', (0.02, 0.022, 0.025), 0.55))
me.materials.append(mat('GD_van_gold', (0.75, 0.52, 0.12), 0.35, 0.6))
me.materials.append(mat('GD_van_rim', (0.6, 0.62, 0.64), 0.3, 0.9))
me.materials.append(mat('GD_van_plate', (0.85, 0.85, 0.85), 0.5))
ob = bpy.data.objects.new('gd_cars', me); coll().objects.link(ob)
bpy.ops.wm.save_mainfile()
print('[grandar] step 2: parking lines (4 + 2 bays) and %d vans; saved' % len(VANS))
