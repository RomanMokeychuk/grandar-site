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
CONV = (226.0, 250.0, 38.7)    # conveyor x from, x to, y
N_BOXES = 12
BOX_SPEED = 0.7                # m/s (adjusted a little so the loop is seamless)
LANE_Y = 38.9                  # forklift lane between the wall and the first rack row
FORK_A, FORK_B = 270.0, 257.0  # forklift drives between these x
SEED = 11
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
rnd = random.Random(SEED)
win = bpy.context.window
s1 = bpy.data.scenes.get('Scene') or next(s for s in bpy.data.scenes if s.name != S2)
P = s1.frame_end; FPS = s1.render.fps; T = P / FPS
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
OX1 = max(p.x for p in Pw if p.z > top - 1.5)           # office right side
def in_office(c): return OX0 + 0.1 < c.x < OX1 + 1.0
off = [f for f in bm.faces if in_office(wc(f)) and (
        (wc(f).z > 0.3 and 36.2 < wc(f).y < 68.0 and wc(f).x < OX1 - 0.6) or    # inside: racks, slabs
        (wc(f).z > top - 0.6 and abs((n3 @ f.normal).normalized().z) > 0.9 and f.calc_area() > 4.0) or  # roof
        (wc(f).z > 0.4 and wc(f).y < 36.9) or                                   # front facade
        (wc(f).z > 0.4 and wc(f).x > OX1 - 0.9))]                                # side facade
bmesh.ops.delete(bm, geom=off, context='FACES')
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
for y in (40.55,): box(214.0, OX0 - 1.0, y - 0.06, y + 0.06, 0.04, 0.06, LINE)             # rack safety line
for (a, b, c, d) in ((FORK_B - 2.6, FORK_A + 2.6, 37.05, 37.17), (FORK_B - 2.6, FORK_A + 2.6, 40.25, 40.37),
                     (FORK_B - 2.6, FORK_B - 2.48, 37.05, 40.37), (FORK_A + 2.48, FORK_A + 2.6, 37.05, 40.37)):
    box(a, b, c, d, 0.04, 0.06, LINE)                                                     # forklift working zone
me = bpy.data.meshes.new('gd_s2_props'); bm.to_mesh(me); bm.free()
for m in (mat('GD_s2_wall', (0.82, 0.8, 0.74), 0.8), mat('GD_s2_metal', (0.55, 0.57, 0.6), 0.35, 0.8),
          mat('GD_s2_belt', (0.03, 0.03, 0.035), 0.7), mat('GD_s2_machine', (0.78, 0.79, 0.8), 0.4, 0.2),
          mat('GD_s2_gold', (0.78, 0.55, 0.12), 0.35, 0.6), mat('GD_s2_dark', (0.01, 0.01, 0.012), 0.6),
          mat('GD_s2_line', (0.85, 0.65, 0.05), 0.6)):
    me.materials.append(m)
ob = bpy.data.objects.new('gd_s2_props', me); c2.objects.link(ob)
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
FH = (top - 0.1) / FLOORS
LEVELS = [0.04 + FH * i for i in range(FLOORS)]
ox0, ox1, oy0, oy1 = OX0 + 0.25, OX1 - 0.05, 36.0, 68.3
for z in LEVELS[1:]:
    boxr((ox0 + ox1) / 2, (oy0 + oy1) / 2, z - 0.25, ox1 - ox0, oy1 - oy0, 0.25, 0, SLAB)    # floor slab
for cx in [ox0 + 0.3 + k * (ox1 - ox0 - 0.6) / 3 for k in range(4)]:
    for cy in [oy0 + 0.4 + k * (oy1 - oy0 - 0.8) / 4 for k in range(5)]:
        boxr(cx, cy, 0.04, 0.35, 0.35, top - 0.6, 0, COL)                                   # columns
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
nseat = 0
for li, z in enumerate(LEVELS):
    xs_ = [ox0 + 2.6 + k * 4.3 for k in range(int((ox1 - ox0 - 4.0) // 4.3) + 1)]
    ys_ = [oy0 + 3.2 + k * 4.2 for k in range(int((oy1 - oy0 - 5.0) // 4.2) + 1)]
    for i, cx in enumerate(xs_):
        for j, cy in enumerate(ys_):
            if li == 0 and j < 2: continue      # ground floor: entrance hall in front
            if rnd.random() < 0.12: continue
            island(cx, cy, z); nseat += 4
    for k in range(3):                          # a few plants
        px, py = rnd.uniform(ox0 + 1, ox1 - 1), rnd.uniform(oy0 + 1.5, oy1 - 1)
        boxr(px, py, z, 0.4, 0.4, 0.45, 0, POT)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.45, matrix=Matrix.Translation((px, py, z + 0.95)))
        for f in {f for vv in res['verts'] for f in vv.link_faces}: f.material_index = PLANT
boxr((ox0 + ox1) / 2, oy0 + 3.0, LEVELS[0], 3.6, 0.8, 1.1, 0, DESK)                     # reception desk
boxr((ox0 + ox1) / 2, oy0 + 3.0, LEVELS[0] + 1.1, 3.7, 0.9, 0.05, 0, POT)
me = bpy.data.meshes.new('gd_office'); bm.to_mesh(me); bm.free()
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
          mat('GD_shirt_5', (0.1, 0.1, 0.12), 0.7)):
    me.materials.append(m)
ob = bpy.data.objects.new('gd_office', me); c2.objects.link(ob)
# ---------------- boxes running on the conveyor (seamless: they wrap inside the machines)
CART = [mat('GD_carton_1', (0.62, 0.42, 0.22), 0.8), mat('GD_carton_2', (0.7, 0.5, 0.28), 0.8),
        mat('GD_carton_3', (0.55, 0.37, 0.19), 0.8), mat('GD_carton_white', (0.85, 0.85, 0.83), 0.7)]
L = X1 - X0; gap = L / N_BOXES
m_ = max(1, round(BOX_SPEED * T / gap)); v = m_ * gap / T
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
fk = bpy.data.objects.new('gd_forklift', me); c2.objects.link(fk)
bm = bmesh.new()                                            # carriage + forks + pallet + load (moves up/down)
box(0.72, 0.8, -0.42, 0.42, 0.0, 0.75, DRK)
for s in (-1, 1):
    box(0.8, 1.95, s * 0.28 - 0.06, s * 0.28 + 0.06, 0.0, 0.05, DRK)
box(0.85, 2.05, -0.4, 0.4, 0.05, 0.19, 4)                   # pallet
for ix in range(2):
    for iy in range(2):
        for iz in range(2):
            box(0.9 + ix * 0.56, 0.9 + ix * 0.56 + 0.52, -0.38 + iy * 0.38, -0.38 + iy * 0.38 + 0.36,
                0.19 + iz * 0.4, 0.19 + iz * 0.4 + 0.38, 5)
me = bpy.data.meshes.new('gd_forks'); bm.to_mesh(me); bm.free()
for m in (mat('GD_fork_yellow', (0.8, 0.56, 0.08), 0.35, 0.2), mat('GD_fork_dark', (0.03, 0.032, 0.036), 0.5),
          mat('GD_fork_grey', (0.25, 0.26, 0.28), 0.4, 0.7), mat('GD_fork_tyre', (0.015, 0.015, 0.015), 0.85),
          mat('GD_pallet', (0.42, 0.28, 0.14), 0.85), CART[1]):
    me.materials.append(m)
fo = bpy.data.objects.new('gd_forks', me); c2.objects.link(fo); fo.parent = fk
# timeline: drive to the rack, turn to it, creep in, lift, lower, back out, turn, drive back, turn around
SEQ = [('move', (FORK_B, LANE_Y), 4.0), ('turn', 90.0, 2.0), ('move', (FORK_B, LANE_Y + 0.5), 1.0),
       ('lift', 2.1, 3.0), ('wait', 1.0), ('lift', 0.12, 3.0), ('move', (FORK_B, LANE_Y), 1.0),
       ('turn', 0.0, 2.0), ('move', (FORK_A, LANE_Y), 4.0), ('turn', 180.0, 2.5)]
tot = sum(s[-1] for s in SEQ); sc_ = min(1.0, T / tot)
if T > tot * sc_: SEQ.append(('wait', T - tot * sc_ - 1e-6))
def ease(u): return u * u * (3 - 2 * u)
state = {'x': FORK_A, 'y': LANE_Y, 'h': 180.0, 'z': 0.12}
keys = []                                                   # (t_end, start_state, op)
t = 0.0
for op in SEQ:
    d = op[-1] * (sc_ if op[0] != 'wait' else 1.0); s0 = dict(state)
    if op[0] == 'move': state['x'], state['y'] = op[1]
    elif op[0] == 'turn': state['h'] = op[1]
    elif op[0] == 'lift': state['z'] = op[1]
    keys.append((t, t + d, s0, dict(state))); t += d
def pose(tt):
    for t0, t1, a, b in keys:
        if tt <= t1 or (t0, t1) == keys[-1][:2]:
            u = ease(min(1.0, max(0.0, (tt - t0) / max(1e-6, t1 - t0))))
            return {k_: a[k_] + (b[k_] - a[k_]) * u for k_ in a}
PS = [pose(f / FPS) for f in range(P)]
anim(fk, 'location', 0, [p['x'] for p in PS]); anim(fk, 'location', 1, [p['y'] for p in PS])
anim(fk, 'rotation_euler', 2, [math.radians(p['h']) for p in PS]); anim(fo, 'location', 2, [p['z'] for p in PS])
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
      'forklift loop, office %d floors / %d workplaces, %d frames like scene 1; saved. Look through cam2: mouse over the 3D view, Numpad 0'
      % (S2, nslab, ncut, N_BOXES, v, FLOORS, nseat, P))
