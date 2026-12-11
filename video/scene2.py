# SCENE 2 (like the Emons "logistics" scene): the same GRANDAR warehouse with the roof taken off and the dock-side
# wall cut down, so you look inside: racks with boxes (already in the model), a conveyor with boxes running on it
# and a GRANDAR-yellow forklift that brings a pallet to the rack, lifts it, lowers it and drives back. Seamless loop,
# same length as scene 1. Lives in its own Blender scene "GRANDAR 2" with its own camera "cam2"; scene 1 is untouched
# (its roof/warehouse objects are only moved into a collection that scene 2 does not show). Run again = rebuilt.
# The office is opened like a doll's house (roof and the two facades facing the camera removed) and gets 4 floors
# with open-plan desk islands, computers with lit screens and people at work.
S2 = 'GRANDAR 2'
CUT_Z = 1.2                    # the dock-side wall is cut down to this height (m) in scene 2
CAM_TARGET = (272.0, 51.0, 4.0)
CAM_DIST = 115.0               # move the camera closer / further (m)
CAM_HFOV = 48.0                # horizontal field of view of cam2, degrees
FLOORS = 4                     # office floors (ground + upper)
CAM_MORE_DOWN = 15.0           # degrees: scene-2 camera looks this much more downwards than the scene-1 camera
CONV = (226.0, 250.0, 43.0)    # conveyor x from, x to, y
N_BOXES = 12
BOX_SPEED = 0.7                # m/s in real life (adjusted a little so the loop is seamless)
SPEED = 2.0                    # same speed-up as scene 1 (dock_anim SPEED)
LANE_Y = 45.0                  # forklift home (y) on the open floor in front of the racks
GAPS = (236.0, 258.0)          # cross-aisles through the rack rows (x centres), the forklift uses the 2nd one
ROWS = ((52.5, 2), (59.5, 2), (66.9, 1))   # rack rows near the back wall: centre y, 2 = back-to-back, 1 = single
LEVELS_R = (0.0, 2.0, 3.9)     # pallet levels (floor + 2 beam levels)
FILL = 0.75                    # share of pallet places that are filled
GAP_W = 3.6
AISLE_Y = 56.0                 # aisle between rack rows 1 and 2
SLOT = (GAPS[1] + 1.8 + 1.35, 58.9, 2.01)   # where forklift 1 puts its pallet: x, y, pallet bottom (row 2, level 2)
LOOPS = 1                      # scene 2 length = LOOPS x scene 1 (1 = same length, forklifts do short trips to rack row 1)
FORKLIFTS = [  # home x, home y, route ('aisle' = through a cross-aisle to row 2, 'front' = straight into row 1), slot, phase
    (GAPS[1], 45.0, 'aisle', SLOT, 0.0),
    (GAPS[0], 47.6, 'aisle', (GAPS[0] + 1.8 + 1.35, 58.9, 2.01), 0.37),
    (272.7, 46.4, 'front', (272.7, 51.87, 2.01), 0.68),
]
if LOOPS == 1:                 # three short shuttles straight into the first rack row: fits one scene-1 loop at the same speed
    FORKLIFTS = [(229.4, 47.0, 'front', (229.4, 51.87, 2.01), 0.0),
                 (247.6, 47.0, 'front', (247.6, 51.87, 2.01), 0.36),
                 (272.7, 46.4, 'front', (272.7, 51.87, 2.01), 0.7)]
SEED = 11
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
rnd = random.Random(SEED)
win = bpy.context.window
s1 = bpy.data.scenes.get('Scene') or next(s for s in bpy.data.scenes if s.name != S2)
P1 = s1.frame_end; FPS = s1.render.fps
assert P1 < 1000, 'scene 1 is %d frames: run the faster dock animation (dock_anim) first' % P1
P = LOOPS * P1; T = P / FPS        # scene 2 = LOOPS scene-1 loops; trucks repeat seamlessly
def base(o): return o.data.name.split('.')[0] if o.type == 'MESH' and o.data else ''
# ---------------- clean a previous run
old = bpy.data.scenes.get(S2)
c2 = bpy.data.collections.get('GD_only_s2')
if c2:
    for o in list(c2.objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(c2)
if old:
    if win.scene == old: win.scene = s1
    bpy.data.scenes.remove(old)
# ---------------- scene-1-only collection: roof, rooftop units, closed warehouse
wh = next(o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'mesh_2' and not o.get('gd_scene2') and max(o.dimensions) > 50)
hide_in_2 = [wh] + [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'mesh_47'] + \
            [bpy.data.objects[n] for n in ('roof_hvac',) if n in bpy.data.objects]
c1 = bpy.data.collections.get('GD_only_s1') or bpy.data.collections.new('GD_only_s1')
if c1.name not in s1.collection.children: s1.collection.children.link(c1)
for o in hide_in_2:
    for c in list(o.users_collection):
        if c != c1: c.objects.unlink(o)
    if o.name not in c1.objects: c1.objects.link(o)
# ---------------- scene 2 = linked copy of scene 1 (same objects, same render settings, same length)
win.scene = s1
bpy.ops.scene.new(type='LINK_COPY')
s2 = win.scene; s2.name = S2
if c1.name in s2.collection.children: s2.collection.children.unlink(c1)
c2 = bpy.data.collections.new('GD_only_s2'); s2.collection.children.link(c2)
s2.frame_start, s2.frame_end = 1, P
for o in bpy.data.objects:          # scene-1 animations (the docking truck) repeat in scene 2: close the loop + cycle
    ad = o.animation_data
    if not ad or not ad.action or o.get('gd_scene2'): continue
    for fc in ad.action.fcurves:
        kp = fc.keyframe_points
        if len(kp) < 2 or abs(kp[-1].co[0] - P1) > 0.5: continue
        kp.add(1); kp[-1].co = (P1 + 1, kp[0].co[1]); kp[-1].interpolation = 'LINEAR'
        if not any(m.type == 'CYCLES' for m in fc.modifiers): fc.modifiers.new('CYCLES')
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m
# ---------------- open warehouse (own copy of the building mesh, scene 2 only)
wo = wh.copy(); wo.data = wh.data.copy(); wo.name = 'warehouse_open'; wo['gd_scene2'] = True; c2.objects.link(wo)
mw = wo.matrix_world; imw = mw.inverted(); n3 = mw.to_3x3()
Pw = [mw @ v.co for v in wo.data.vertices]; top = max(p.z for p in Pw)
OX0 = min(p.x for p in Pw if p.z > top - 1.5)          # office starts here
bm = bmesh.new(); bm.from_mesh(wo.data)
def wc(f): return mw @ f.calc_center_median()
slab = [f for f in bm.faces if abs((n3 @ f.normal).normalized().z) > 0.9 and 11.8 < wc(f).z < 12.75 and f.calc_area() > 4.0]
bmesh.ops.delete(bm, geom=slab, context='FACES')        # the ceiling slab under the roof
def in_band(c): return 211.0 < c.x < OX0 - 0.2 and 30.0 < c.y < 36.6
band = [f for f in bm.faces if in_band(wc(f))]
geom = band + list({e for f in band for e in f.edges}) + list({v for f in band for v in f.verts})
pn = (n3.transposed() @ Vector((0, 0, 1))).normalized()
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=imw @ Vector((0, 0, CUT_Z)), plane_no=pn)
up = [f for f in bm.faces if in_band(wc(f)) and wc(f).z > CUT_Z + 0.01]
bmesh.ops.delete(bm, geom=up, context='FACES')          # dock-side wall + canopy above CUT_Z
def in_racks(c): return 214.0 < c.x < OX0 - 0.3 and 40.2 < c.y < 66.8 and c.z > 0.06
oldr = [f for f in bm.faces if in_racks(wc(f))]
bmesh.ops.delete(bm, geom=oldr, context='FACES')        # the original dense racks go; new ones are built below
dropped = len(oldr)
bm.faces.ensure_lookup_table()
OX1 = max(p.x for p in Pw if p.z > top - 1.5)           # office right side
def in_office(c): return OX0 + 0.1 < c.x < OX1 + 1.0
off = [f for f in bm.faces if in_office(wc(f)) and (
        (wc(f).z > 0.3 and 36.2 < wc(f).y < 68.0 and wc(f).x < OX1 - 0.6) or    # inside: racks, slabs
        (wc(f).z > top - 0.6 and abs((n3 @ f.normal).normalized().z) > 0.9 and f.calc_area() > 4.0) or  # roof
        (wc(f).z > 0.4 and wc(f).y < 36.9) or                                   # front facade
        (wc(f).z > 0.4 and wc(f).x > OX1 - 0.9))]                                # side facade
bmesh.ops.delete(bm, geom=off, context='FACES')
ztop = 0.04 + (top - 0.1) / FLOORS * (FLOORS - 1)         # level of the top office floor
layc = bm.faces.layers.float_color.get('Col') or bm.faces.layers.color.get('Col')
if layc:
    gold = [f for f in bm.faces if OX0 - 0.6 < wc(f).x < OX1 + 1.0 and wc(f).z > ztop + 0.3 and
            f[layc][0] > 0.3 and f[layc][0] - f[layc][2] > 0.3]
    bmesh.ops.delete(bm, geom=gold, context='FACES')    # yellow strips around the top floor
bm.to_mesh(wo.data); bm.free()
nslab, ncut = len(slab), len(up) + len(off)
# objects on the office front (logo sign, board, door canopy, their lights) would float in the air: scene 1 only
for o in list(bpy.data.objects):
    if o in hide_in_2 or o == wo or o.type not in ('MESH', 'CURVE', 'FONT', 'LIGHT', 'EMPTY'): continue
    if not any(c.name in s2.collection.children or c == s2.collection for c in o.users_collection) and \
       not any(c in s1.collection.children_recursive for c in o.users_collection): continue
    bb = [o.matrix_world @ Vector(b) for b in o.bound_box] if o.type != 'LIGHT' and o.type != 'EMPTY' else [o.matrix_world.translation]
    if OX0 - 1.5 < min(p.x for p in bb) and max(p.x for p in bb) < OX1 + 1.5 and 32.5 < min(p.y for p in bb) and \
       max(p.y for p in bb) < 38.0 and max(p.z for p in bb) > 3.0:
        for c in list(o.users_collection):
            if c != c1: c.objects.unlink(o)
        if o.name not in c1.objects: c1.objects.link(o)
# ---------------- static props: wall cap, conveyor with machines, floor lines
bm = bmesh.new()
def box(x0, x1, y0, y1, z0, z1, slot):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = slot
WALL, METAL, BELT, MACH, GOLD, DARK, LINE = range(7)
box(211.8, OX0 - 0.2, 36.0, 36.4, CUT_Z - 0.02, CUT_Z + 0.02, WALL)                       # cap on the cut wall
X0, X1, CY = CONV
box(X0, X1, CY - 0.45, CY + 0.45, 0.78, 0.84, BELT)                                       # belt
for s in (-1, 1): box(X0, X1, CY + s * 0.45 - 0.04, CY + s * 0.45 + 0.04, 0.7, 0.92, METAL)   # side rails
x = X0 + 0.5
while x < X1:
    for s in (-1, 1): box(x - 0.04, x + 0.04, CY + s * 0.38 - 0.04, CY + s * 0.38 + 0.04, 0.0, 0.72, METAL)  # legs
    x += 2.0
box(X0 - 1.2, X0 + 0.9, CY - 0.8, CY + 0.8, 0.0, 1.9, MACH)                               # feeder machine
box(X0 + 0.9, X0 + 0.92, CY - 0.5, CY + 0.5, 0.84, 1.5, DARK)                             # its opening
box(X0 - 1.2, X0 + 0.9, CY - 0.8, CY + 0.8, 1.9, 2.0, GOLD)
xs = (X0 + X1) / 2                                                                         # scanner arch
for s in (-1, 1): box(xs - 0.25, xs + 0.25, CY + s * 0.62 - 0.1, CY + s * 0.62 + 0.1, 0.0, 1.8, MACH)
box(xs - 0.3, xs + 0.3, CY - 0.75, CY + 0.75, 1.8, 2.05, GOLD)
box(X1 - 0.9, X1 + 1.3, CY - 0.8, CY + 0.8, 0.0, 1.7, MACH)                               # end machine
box(X1 - 0.92, X1 - 0.9, CY - 0.5, CY + 0.5, 0.84, 1.45, DARK)
box(X1 - 0.9, X1 + 1.3, CY - 0.8, CY + 0.8, 1.7, 1.8, GOLD)
for y in (ROWS[0][0] - 1.5,): box(214.0, OX0 - 1.0, y - 0.06, y + 0.06, 0.04, 0.06, LINE)   # rack safety line
for hx, hy, _, _, _ in FORKLIFTS:
  zy0, zy1 = hy - 2.2, hy + 2.2
  for (a, b, c, d) in ((hx - 2.6, hx + 2.6, zy0, zy0 + 0.12), (hx - 2.6, hx + 2.6, zy1 - 0.12, zy1),
                       (hx - 2.6, hx - 2.48, zy0, zy1), (hx + 2.48, hx + 2.6, zy0, zy1)):
    box(a, b, c, d, 0.04, 0.06, LINE)                                                   # forklift parking zones
me = bpy.data.meshes.new('gd_s2_props'); bm.to_mesh(me); bm.free()
for m in (mat('GD_s2_wall', (0.82, 0.8, 0.74), 0.8), mat('GD_s2_metal', (0.55, 0.57, 0.6), 0.35, 0.8),
          mat('GD_s2_belt', (0.03, 0.03, 0.035), 0.7), mat('GD_s2_machine', (0.78, 0.79, 0.8), 0.4, 0.2),
          mat('GD_s2_gold', (0.78, 0.55, 0.12), 0.35, 0.6), mat('GD_s2_dark', (0.01, 0.01, 0.012), 0.6),
          mat('GD_s2_line', (0.85, 0.65, 0.05), 0.6)):
    me.materials.append(m)
ob = bpy.data.objects.new('gd_s2_props', me); c2.objects.link(ob)
# ---------------- new pallet racks near the back wall, every box on a pallet
bm = bmesh.new()
UPR, BEAM, PAL, C1, C2, C3, WRAP = range(7)
BAY = 2.7; DEP = 1.1
def segs():                                     # x ranges of rack runs between the cross-aisles
    edges = [214.5] + [v for g in GAPS for v in (g - GAP_W / 2, g + GAP_W / 2)] + [OX0 - 0.8]
    return [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
def pallet_load(cx, cy, z):
    box(cx - 0.4, cx + 0.4, cy - 0.55, cy + 0.55, z, z + 0.14, PAL)
    if rnd.random() < 0.3:                      # stretch-wrapped block
        h = rnd.uniform(0.8, 1.4); box(cx - 0.38, cx + 0.38, cy - 0.53, cy + 0.53, z + 0.14, z + 0.14 + h, WRAP); return
    layers = rnd.choice((1, 2, 2, 3)); bh = rnd.uniform(0.32, 0.45)
    for lz in range(layers):
        for ix in range(2):
            for iy in range(3):
                if lz == layers - 1 and rnd.random() < 0.15: continue
                x0_ = cx - 0.38 + ix * 0.38; y0_ = cy - 0.53 + iy * 0.353
                box(x0_ + 0.01, x0_ + 0.37, y0_ + 0.01, y0_ + 0.343, z + 0.14 + lz * bh, z + 0.14 + (lz + 1) * bh - 0.01,
                    rnd.choice((C1, C2, C3)))
npal = 0
for ry, kind in ROWS:
    sides = (-1, 1) if kind == 2 else (-1,)
    for xa, xb in segs():
        nb = max(1, int((xb - xa) // BAY)); bw = (xb - xa) / nb
        for i in range(nb + 1):                 # upright frames
            ux = xa + i * bw
            for sd in sides:
                for yy in (ry + sd * 0.08, ry + sd * (DEP + 0.08)):
                    box(ux - 0.05, ux + 0.05, yy - 0.05, yy + 0.05, 0.0, LEVELS_R[-1] + 2.0, UPR)
        for lv in LEVELS_R[1:]:                 # beams
            for sd in sides:
                for yy in (ry + sd * 0.08, ry + sd * (DEP + 0.08)):
                    box(xa, xb, yy - 0.04, yy + 0.04, lv - 0.12, lv, BEAM)
        for i in range(nb):                     # pallets: 3 per bay and level
            for sd in sides:
                cy_ = ry + sd * (0.08 + DEP / 2)
                for lv in LEVELS_R:
                    for k in range(3):
                        cx_ = xa + i * bw + bw * (k + 0.5) / 3
                        if any(abs(cx_ - q[3][0]) < 1.3 and abs(cy_ - q[3][1]) < 1.0 and abs(lv - q[3][2]) < 0.5 for q in FORKLIFTS): continue
                        if rnd.random() > FILL: continue
                        pallet_load(cx_, cy_, lv); npal += 1
me = bpy.data.meshes.new('gd_racks'); bm.to_mesh(me); bm.free()
for m in (mat('GD_rack_upright', (0.12, 0.13, 0.15), 0.5, 0.6), mat('GD_rack_beam', (0.78, 0.5, 0.08), 0.45, 0.4),
          mat('GD_pallet', (0.42, 0.28, 0.14), 0.85), mat('GD_carton_1', (0.62, 0.42, 0.22), 0.8),
          mat('GD_carton_2', (0.7, 0.5, 0.28), 0.8), mat('GD_carton_3', (0.55, 0.37, 0.19), 0.8),
          mat('GD_wrap', (0.8, 0.82, 0.84), 0.25)):
    me.materials.append(m)
ob = bpy.data.objects.new('gd_racks', me); c2.objects.link(ob)
# ---------------- office: floors, columns, desk islands, computers, people
bm = bmesh.new()
def boxr(cx, cy, z0, sx, sy, sz, ang, slot):
    r = bmesh.ops.create_cube(bm, size=1.0)
    ca, sa = math.cos(ang), math.sin(ang)
    for vv in r['verts']:
        lx, ly, lz = vv.co.x * sx, vv.co.y * sy, vv.co.z * sz + sz / 2
        vv.co = Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, z0 + lz))
    for f in {f for vv in r['verts'] for f in vv.link_faces}: f.material_index = slot
SLAB, COL, DESK, LEGS, SCREEN, CHAIR, SKIN, HAIR, PLANT, POT = range(10)
SHIRT0 = 10
GLASS, RUG1, RUG2, SOFA, WOOD, TV = range(15, 21)
FH = (top - 0.1) / FLOORS
LEVELS = [0.04 + FH * i for i in range(FLOORS)]
ox0, ox1, oy0, oy1 = OX0 + 0.25, OX1 - 0.05, 36.0, 68.3
for z in LEVELS[1:]:
    boxr((ox0 + ox1) / 2, (oy0 + oy1) / 2, z - 0.25, ox1 - ox0, oy1 - oy0, 0.25, 0, SLAB)    # floor slab
for cx in [ox0 + 0.3 + k * (ox1 - ox0 - 0.6) / 3 for k in range(4)]:
    for cy in [oy0 + 0.4 + k * (oy1 - oy0 - 0.8) / 4 for k in range(5)]:
        boxr(cx, cy, 0.04, 0.35, 0.35, LEVELS[-1] - 0.29, 0, COL)                           # columns (none on the top floor)
def person(px, py, z, ang):                     # seated office worker facing direction ang
    ca, sa = math.cos(ang), math.sin(ang)
    def at(f, s_=0.0): return px + ca * f - sa * s_, py + sa * f + ca * s_
    sh = SHIRT0 + rnd.randrange(5); sk = SKIN
    x_, y_ = at(-0.05); boxr(x_, y_, z + 0.47, 0.34, 0.24, 0.05, ang, LEGS)             # hips on the seat
    x_, y_ = at(0.2); boxr(x_, y_, z + 0.45, 0.4, 0.3, 0.12, ang, LEGS)                 # thighs
    x_, y_ = at(0.38); boxr(x_, y_, z + 0.02, 0.12, 0.3, 0.45, ang, LEGS)               # shins
    x_, y_ = at(-0.06); boxr(x_, y_, z + 0.52, 0.22, 0.38, 0.55, ang + rnd.uniform(-0.05, 0.05), sh)   # torso
    for s_ in (-0.21, 0.21):
        x_, y_ = at(0.12, s_); boxr(x_, y_, z + 0.78, 0.36, 0.08, 0.08, ang, sh)       # arms to the keyboard
    x_, y_ = at(-0.04 + rnd.uniform(-0.02, 0.03))
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.11, matrix=Matrix.Translation((x_, y_, z + 1.2)))
    for f in {f for vv in res['verts'] for f in vv.link_faces}: f.material_index = sk
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.115, matrix=Matrix.Translation((x_ - ca * 0.02, y_ - sa * 0.02, z + 1.25)))
    for f in {f for vv in res['verts'] for f in vv.link_faces}: f.material_index = HAIR
def seat(px, py, z, ang, busy):                 # chair (+ person) in front of a desk, facing ang
    ca, sa = math.cos(ang), math.sin(ang)
    boxr(px, py, z + 0.42, 0.48, 0.48, 0.06, ang, CHAIR)
    boxr(px - ca * 0.26, py - sa * 0.26, z + 0.48, 0.06, 0.46, 0.5, ang, CHAIR)
    boxr(px, py, z, 0.06, 0.06, 0.42, 0, CHAIR)
    if busy: person(px, py, z, ang)
def island(cx, cy, z):                          # 2 x 2 desks, monitors back to back, 4 seats
    for dx in (-0.72, 0.72):
        for side in (-1, 1):
            dcx, dcy = cx + dx, cy + side * 0.4
            boxr(dcx, dcy, z + 0.72, 1.4, 0.78, 0.04, 0, DESK)
            for lx in (-0.65, 0.65): boxr(dcx + lx, dcy, z, 0.04, 0.7, 0.72, 0, LEGS)
            boxr(dcx, cy + side * 0.12, z + 0.76, 0.04, 0.04, 0.2, 0, LEGS)                 # monitor stand
            boxr(dcx, cy + side * 0.12, z + 0.88, 0.58, 0.03, 0.34, 0, LEGS)                # monitor back
            boxr(dcx, cy + side * 0.135, z + 0.9, 0.54, 0.005, 0.3, 0, SCREEN)              # lit screen
            boxr(dcx, dcy + side * 0.1, z + 0.76, 0.42, 0.14, 0.02, 0, LEGS)                # keyboard
            seat(dcx, cy + side * 1.15, z, -side * math.pi / 2, rnd.random() < 0.8)
def plant(px, py, z, r=0.45):
    boxr(px, py, z, 0.4, 0.4, 0.45, 0, POT)
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation((px, py, z + 0.5 + r)))
    for f in {f for vv in res['verts'] for f in vv.link_faces}: f.material_index = PLANT
def meeting(x0, x1, y0, y1, z):                 # glass meeting room: table, 8 chairs, TV
    for (a, b, c, d) in ((x0, x1, y0, y0 + 0.05), (x0, x0 + 0.05, y0, y1), (x1 - 0.05, x1, y0, y1)):
        boxr((a + b) / 2, (c + d) / 2, z, b - a, d - c, 2.7, 0, GLASS)
    for (a, b) in ((x0, x0 + 0.08), (x1 - 0.08, x1)):
        boxr((a + b) / 2, y0 + 0.04, z, b - a, 0.08, 2.7, 0, LEGS)                       # frame posts
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    boxr(cx, cy, z + 0.72, 3.4, 1.3, 0.05, 0, WOOD)
    boxr(cx, cy, z, 0.5, 0.3, 0.72, 0, LEGS)
    for k in range(4):
        for side in (-1, 1):
            seat(cx - 1.2 + k * 0.8, cy + side * 1.05, z, -side * math.pi / 2, rnd.random() < 0.5)
    boxr(cx, y1 - 0.08, z + 1.0, 2.2, 0.06, 1.25, 0, TV)
    plant(x1 - 0.5, y0 + 0.5, z)
def lounge(cx, cy, z):                          # rug, L-sofa, coffee table, 2 armchairs
    boxr(cx, cy, z, 4.6, 3.6, 0.012, 0, RUG1)
    boxr(cx, cy + 1.2, z, 3.2, 0.9, 0.42, 0, SOFA); boxr(cx, cy + 1.55, z + 0.42, 3.2, 0.2, 0.42, 0, SOFA)
    boxr(cx - 1.45, cy + 0.2, z, 0.9, 1.7, 0.42, 0, SOFA); boxr(cx - 1.8, cy + 0.2, z + 0.42, 0.2, 1.7, 0.42, 0, SOFA)
    boxr(cx + 0.2, cy + 0.1, z, 1.3, 0.7, 0.38, 0, WOOD)
    for dx in (1.6, 0.4):
        boxr(cx + dx, cy - 1.15, z, 0.8, 0.8, 0.42, 0, SOFA); boxr(cx + dx, cy - 1.5, z + 0.42, 0.8, 0.15, 0.4, 0, SOFA)
    plant(cx + 2.0, cy + 1.4, z, 0.55)
def kitchen(x0, y0, y1, z, side):               # counter along the wall + island with stools
    xw = x0 if side > 0 else x0
    boxr(xw + side * 0.35, (y0 + y1) / 2, z, 0.7, y1 - y0, 0.9, 0, DESK)
    boxr(xw + side * 0.35, (y0 + y1) / 2, z + 0.9, 0.72, y1 - y0, 0.04, 0, WOOD)
    boxr(xw + side * 0.2, (y0 + y1) / 2, z + 1.6, 0.4, y1 - y0, 0.7, 0, DESK)               # upper cabinets
    ix = xw + side * 2.3
    boxr(ix, (y0 + y1) / 2, z, 1.0, 2.6, 0.92, 0, DESK); boxr(ix, (y0 + y1) / 2, z + 0.92, 1.1, 2.7, 0.04, 0, WOOD)
    for k in range(3): boxr(ix + side * 0.85, (y0 + y1) / 2 - 0.8 + k * 0.8, z, 0.38, 0.38, 0.7, 0, CHAIR)
def shelves(x0, x1, y, z):                      # bookcases along the back wall
    boxr((x0 + x1) / 2, y - 0.2, z, x1 - x0, 0.4, 2.0, 0, WOOD)
    xx = x0 + 0.1
    while xx < x1 - 0.15:
        w = rnd.uniform(0.15, 0.45)
        for lv in (0.35, 0.95, 1.55): boxr(xx + w / 2, y - 0.43, z + lv, w * 0.9, 0.05, 0.32, 0, SHIRT0 + rnd.randrange(5))
        xx += w
nseat = 0
for li, z in enumerate(LEVELS):
    mir = li % 2 == 1                           # every other floor mirrored for variety
    def X(xl): return (ox0 + ox1 - xl) if mir else xl
    xs_ = [ox0 + 3.2 + k * 6.5 for k in range(int((ox1 - ox0 - 5.0) // 6.5) + 1)]
    ys_ = [y for y in (oy0 + 4.0 + k * 6.0 for k in range(5)) if y < 56.0]
    for i, cx in enumerate(xs_):
        for j, cy in enumerate(ys_):
            if li == 0 and j < 1: continue      # ground floor: entrance hall in front
            if rnd.random() < 0.25: continue    # free space between the desk groups
            boxr(cx, cy, z, 4.4, 3.6, 0.01, 0, RUG2)
            island(cx, cy, z); nseat += 4
    mx0, mx1 = (ox1 - 7.2, ox1 - 0.5) if not mir else (ox0 + 0.5, ox0 + 7.2)
    meeting(mx0, mx1, 60.0, oy1 - 0.3, z)
    lounge(X(ox0 + 9.5), 63.6, z)
    kitchen(ox0 + 0.1 if not mir else ox1 - 0.1, 58.5, 63.0, z, 1 if not mir else -1)
    shelves(X(ox0 + 5.5) - 1.6, X(ox0 + 5.5) + 1.6, oy1 - 0.1, z)
    for (px, py) in ((ox0 + 0.8, 57.0), (ox1 - 0.8, 57.0), (ox0 + 0.8, oy0 + 1.2), (ox1 - 0.8, oy0 + 1.2)):
        plant(px, py, z)
lounge((ox0 + ox1) / 2 + 5.0, oy0 + 3.2, LEVELS[0])          # waiting area at the entrance
boxr((ox0 + ox1) / 2, oy0 + 3.0, LEVELS[0], 3.6, 0.8, 1.1, 0, DESK)                     # reception desk
boxr((ox0 + ox1) / 2, oy0 + 3.0, LEVELS[0] + 1.1, 3.7, 0.9, 0.05, 0, POT)
me = bpy.data.meshes.new('gd_office'); bm.to_mesh(me); bm.free()
def glass_mat():
    m = mat('GD_off_glass', (0.85, 0.93, 0.95), 0.03)
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    for k_ in ('Transmission', 'Transmission Weight'):
        if k_ in b.inputs: b.inputs[k_].default_value = 1.0
    if 'Alpha' in b.inputs: b.inputs['Alpha'].default_value = 0.35
    m.blend_method = 'BLEND'
    return m
def emit_mat(name, rgb, strength):
    m = mat(name, rgb, 0.2)
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    for k_ in ('Emission', 'Emission Color'):
        if k_ in b.inputs: b.inputs[k_].default_value = (*rgb, 1)
    if 'Emission Strength' in b.inputs: b.inputs['Emission Strength'].default_value = strength
    return m
for m in (mat('GD_off_slab', (0.86, 0.86, 0.84), 0.7), mat('GD_off_column', (0.8, 0.8, 0.79), 0.6),
          mat('GD_off_desk', (0.92, 0.91, 0.88), 0.4), mat('GD_off_dark', (0.05, 0.05, 0.055), 0.5, 0.2),
          emit_mat('GD_off_screen', (0.45, 0.65, 1.0), 2.0), mat('GD_off_chair', (0.08, 0.085, 0.1), 0.6),
          mat('GD_off_skin', (0.75, 0.55, 0.42), 0.6), mat('GD_off_hair', (0.08, 0.05, 0.03), 0.7),
          mat('GD_off_plant', (0.08, 0.25, 0.05), 0.8), mat('GD_off_pot', (0.78, 0.55, 0.12), 0.4, 0.5),
          mat('GD_shirt_1', (0.9, 0.9, 0.9), 0.7), mat('GD_shirt_2', (0.15, 0.25, 0.45), 0.7),
          mat('GD_shirt_3', (0.55, 0.57, 0.6), 0.7), mat('GD_shirt_4', (0.78, 0.55, 0.12), 0.7),
          mat('GD_shirt_5', (0.1, 0.1, 0.12), 0.7), glass_mat(), mat('GD_rug_gold', (0.55, 0.4, 0.15), 0.95),
          mat('GD_rug_grey', (0.3, 0.33, 0.37), 0.95), mat('GD_sofa', (0.17, 0.18, 0.2), 0.9),
          mat('GD_wood', (0.45, 0.3, 0.17), 0.5), emit_mat('GD_tv', (0.15, 0.3, 0.55), 1.2)):
    me.materials.append(m)
ob = bpy.data.objects.new('gd_office', me); c2.objects.link(ob)
# ---------------- boxes running on the conveyor (seamless: they wrap inside the machines)
CART = [mat('GD_carton_1', (0.62, 0.42, 0.22), 0.8), mat('GD_carton_2', (0.7, 0.5, 0.28), 0.8),
        mat('GD_carton_3', (0.55, 0.37, 0.19), 0.8), mat('GD_carton_white', (0.85, 0.85, 0.83), 0.7)]
L = X1 - X0; gap = L / N_BOXES
m_ = max(1, round(BOX_SPEED * SPEED * T / gap)); v = m_ * gap / T
def anim(ob, path, idx, vals):
    if not ob.animation_data: ob.animation_data_create()
    act = ob.animation_data.action or bpy.data.actions.new(ob.name + '_act'); ob.animation_data.action = act
    fc = act.fcurves.find(path, index=idx) or act.fcurves.new(path, index=idx)
    fc.keyframe_points.add(len(vals))
    for i, val in enumerate(vals):
        k = fc.keyframe_points[i]; k.co = (i + 1, val); k.interpolation = 'LINEAR'
for k in range(N_BOXES):
    sx, sy, sz = rnd.uniform(0.4, 0.7), rnd.uniform(0.35, 0.6), rnd.uniform(0.28, 0.5)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for vv in bm.verts: vv.co = Vector((vv.co.x * sx, vv.co.y * sy, vv.co.z * sz + sz / 2))
    me = bpy.data.meshes.new('gd_cbox'); bm.to_mesh(me); bm.free(); me.materials.append(rnd.choice(CART))
    ob = bpy.data.objects.new('gd_cbox_%02d' % k, me); c2.objects.link(ob)
    ob.location = (X0, CY + rnd.uniform(-0.12, 0.12), 0.84); ob.rotation_euler.z = rnd.uniform(-0.15, 0.15)
    anim(ob, 'location', 0, [X0 + ((k * gap + v * f / FPS) % L) for f in range(P)])
# ---------------- forklift (GRANDAR yellow) with a pallet of boxes
YEL, DRK, GRY, TYR = 0, 1, 2, 3
bm = bmesh.new()
box(-1.15, 0.55, -0.55, 0.55, 0.25, 1.05, YEL)            # body
box(-1.38, -0.95, -0.56, 0.56, 0.22, 1.25, DRK)           # counterweight
box(-0.65, -0.2, -0.28, 0.28, 1.05, 1.18, DRK)            # seat
box(-0.65, -0.55, -0.28, 0.28, 1.18, 1.65, DRK)           # backrest
for x_ in (-0.78, 0.42):                                    # overhead guard posts
    for s in (-1, 1): box(x_ - 0.04, x_ + 0.04, s * 0.5 - 0.04, s * 0.5 + 0.04, 1.05, 2.18, DRK)
box(-0.82, 0.46, -0.54, 0.54, 2.16, 2.22, DRK)             # guard roof
box(0.1, 0.18, -0.06, 0.06, 1.05, 1.45, DRK)               # steering column
for s in (-1, 1): box(0.6, 0.7, s * 0.38 - 0.05, s * 0.38 + 0.05, 0.15, 2.35, GRY)   # mast rails
box(0.6, 0.7, -0.43, 0.43, 2.25, 2.35, GRY)
for wx, r_ in ((0.32, 0.3), (-0.95, 0.24)):                 # wheels
    for s in (-1, 1):
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=r_, radius2=r_, depth=0.22,
                                    matrix=Matrix.Translation((wx, s * 0.5, r_)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        for f in {f for vv in res['verts'] for f in vv.link_faces}: f.material_index = TYR
me = bpy.data.meshes.new('gd_forklift'); bm.to_mesh(me); bm.free()
for m in (mat('GD_fork_yellow', (0.8, 0.56, 0.08), 0.35, 0.2), mat('GD_fork_dark', (0.03, 0.032, 0.036), 0.5),
          mat('GD_fork_grey', (0.25, 0.26, 0.28), 0.4, 0.7), mat('GD_fork_tyre', (0.015, 0.015, 0.015), 0.85)):
    me.materials.append(m)
fk_me = me

bm = bmesh.new()                                            # carriage + forks + pallet + load (moves up/down)
box(0.72, 0.8, -0.42, 0.42, 0.0, 0.75, DRK)
for s in (-1, 1):
    box(0.8, 1.95, s * 0.28 - 0.06, s * 0.28 + 0.06, 0.0, 0.05, DRK)
me = bpy.data.meshes.new('gd_forks'); bm.to_mesh(me); bm.free()
for m in (mat('GD_fork_yellow', (0.8, 0.56, 0.08), 0.35, 0.2), mat('GD_fork_dark', (0.03, 0.032, 0.036), 0.5),
          mat('GD_fork_grey', (0.25, 0.26, 0.28), 0.4, 0.7), mat('GD_fork_tyre', (0.015, 0.015, 0.015), 0.85),
          mat('GD_pallet', (0.42, 0.28, 0.14), 0.85), CART[1]):
    me.materials.append(m)
fo_me = me
bm = bmesh.new()                                            # pallet with a load of boxes, origin = pallet bottom centre
box(-0.6, 0.6, -0.4, 0.4, 0.0, 0.14, 4)
for ix in range(2):
    for iy in range(2):
        for iz in range(2):
            box(-0.55 + ix * 0.56, -0.55 + ix * 0.56 + 0.52, -0.38 + iy * 0.38, -0.38 + iy * 0.38 + 0.36,
                0.14 + iz * 0.4, 0.14 + iz * 0.4 + 0.38, 5)
pm = bpy.data.meshes.new('gd_pallet'); bm.to_mesh(pm); bm.free()
for m in me.materials: pm.materials.append(m)
def half(pick, home, mode, slot):
    GX, HY = home; SX, SY, SZ = slot; fy = SY - 1.45
    car, rest = ('R', 'C') if pick else ('C', 'R')
    if mode == 'aisle':
        go = [('move', (GX, AISLE_Y), car), ('turnby', -90, car), ('move', (SX, AISLE_Y), car), ('turnby', 90, car)]
        ax, ay = SX, AISLE_Y
        back = [('turnby', 90, rest), ('move', (GX, AISLE_Y), rest), ('turnby', 90, rest), ('move', (GX, HY), rest),
                ('turnby', 180, rest)]
    else:
        ax, ay = SX, fy - 1.2
        go = [('move', (ax, ay), car)]
        back = [('move', (GX, HY), rest)]
    if not pick:
        mid = [('lift', SZ + 0.17, 'C'), ('move', (SX, fy), 'C'), ('lift', SZ - 0.05, 'T'), ('move', (ax, ay), 'R'),
               ('lift', 0.12, 'R')]
    else:
        mid = [('lift', SZ - 0.13, 'R'), ('move', (SX, fy), 'R'), ('lift', SZ + 0.17, 'T'), ('move', (ax, ay), 'C'),
               ('lift', 0.12, 'C')]
    return go + mid + back + [('wait', 0.0, rest)]
def dur(op, st):                                # real-life seconds, played SPEED times faster like scene 1
    if op[0] == 'move': return (0.7 + math.hypot(op[1][0] - st['x'], op[1][1] - st['y']) / 1.4) / SPEED
    if op[0] == 'turnby': return (1.0 + abs(op[1]) / 90.0) / SPEED
    if op[0] == 'lift': return (0.4 + abs(op[1] - st['z']) / 0.6) / SPEED
    return 0.0
def ease(u): return u * u * (3 - 2 * u)
for n_, (hx, hy, mode, slot, phase) in enumerate(FORKLIFTS):
    fk = bpy.data.objects.new('gd_forklift_%d' % (n_ + 1), fk_me); c2.objects.link(fk)
    fo = bpy.data.objects.new('gd_forks_%d' % (n_ + 1), fo_me); c2.objects.link(fo); fo.parent = fk
    pl = bpy.data.objects.new('gd_pallet_%d' % (n_ + 1), pm); c2.objects.link(pl)
    SX, SY, SZ = slot
    SEQ = half(False, (hx, hy), mode, slot) + half(True, (hx, hy), mode, slot)
    st_ = {'x': hx, 'y': hy, 'h': 90.0, 'z': 0.12}; plan = []
    for op in SEQ:
        d = dur(op, st_); s0 = dict(st_)
        if op[0] == 'move': st_['x'], st_['y'] = op[1]
        elif op[0] == 'turnby': st_['h'] += op[1]
        elif op[0] == 'lift': st_['z'] = op[1]
        plan.append([d, s0, dict(st_), op[-1], op[0]])
    busy = sum(p[0] for p in plan); k_ = min(1.0, (T * 0.92) / busy)
    for p in plan: p[0] *= k_
    spare = T - sum(p[0] for p in plan)
    for p in plan:
        if p[4] == 'wait': p[0] = spare / 2
    keys = []; t = 0.0
    for d, a, b, flag, kind in plan: keys.append((t, t + d, a, b, flag)); t += d
    def pose(tt):
        for t0, t1, a, b, flag in keys:
            if tt < t1 or (t0, t1) == keys[-1][:2]:
                u = ease(min(1.0, max(0.0, (tt - t0) / max(1e-6, t1 - t0))))
                return {k: a[k] + (b[k] - a[k]) * u for k in a}, flag
    PS = [pose((f / FPS + phase * T) % T) for f in range(P)]
    anim(fk, 'location', 0, [p['x'] for p, _ in PS]); anim(fk, 'location', 1, [p['y'] for p, _ in PS])
    anim(fk, 'rotation_euler', 2, [math.radians(p['h']) for p, _ in PS]); anim(fo, 'location', 2, [p['z'] for p, _ in PS])
    pal = []
    for p, flag in PS:
        hr = math.radians(p['h'])
        if flag == 'C': pal.append((p['x'] + math.cos(hr) * 1.45, p['y'] + math.sin(hr) * 1.45, p['z'] + 0.05, hr))
        elif flag == 'T': pal.append((SX, SY, max(SZ, p['z'] + 0.05), hr))
        else: pal.append((SX, SY, SZ, math.radians(90.0)))
    for i in range(3): anim(pl, 'location', i, [q[i] for q in pal])
    anim(pl, 'rotation_euler', 2, [q[3] for q in pal])
# ---------------- camera 2
cam1 = s1.camera
cam2 = bpy.data.objects.new('cam2', cam1.data.copy()); c2.objects.link(cam2)
cam2.data.sensor_fit = 'HORIZONTAL'; cam2.data.angle = math.radians(CAM_HFOV); cam2.data.shift_x = 0.0; cam2.data.shift_y = 0.0
e = cam1.matrix_world.to_euler('XYZ'); e.x -= math.radians(CAM_MORE_DOWN)
cam2.rotation_euler = e
fwd = e.to_matrix() @ Vector((0, 0, -1))
cam2.location = Vector(CAM_TARGET) - fwd * CAM_DIST
s2.camera = cam2
s2.frame_set(1)
bpy.ops.wm.save_mainfile()
print('[grandar] scene 2 "%s": ceiling faces removed %d, wall/canopy faces cut %d, %d boxes on the conveyor at %.2f m/s, '
      '%d forklifts, %d old rack faces replaced by new racks with %d pallets, office %d floors / %d workplaces, %d frames (%d x scene 1); saved. Look through cam2: mouse over the 3D view, Numpad 0'
      % (S2, nslab, ncut, N_BOXES, v, len(FORKLIFTS), dropped, npal, FLOORS, nseat, P, LOOPS))
