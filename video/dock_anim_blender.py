
# ===================================================================== Blender part: one truck docks, loops seamlessly
# TRUCK comes in by the left driveway, drives along the docks past its dock, stops, backs in (the semi-trailer swings
# like a real one, the front wheels steer), stays, pulls out and leaves by the right driveway. Then the next one comes.
# Every other truck stays where fleet_place.py put it. Run once; the file is saved.
TRUCK = 'F4'          # truck name from shema.png
DOCK_N = 12           # dock R12
CFG['L_TR'] = 9.0     # tent trailer: kingpin -> middle of the (moved back) axle group, metres
CFG['DOCK'] = (217.0 + 6.2 * (DOCK_N - 1), 21.5)
SPEED = 1.6           # whole animation this many times faster than real life (1.0 = real speed)
PARK_S = 2.0          # seconds the truck stands at the dock before pulling out
RENDER_FPS = 25
import bpy, math, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sc = bpy.context.scene; cam = sc.camera
def xmap(x):    # layout change made by reshape.py (shorter warehouse, wider office)
    m = sc.get('gd_xmap')
    if not m: return x - float(sc.get('gd_squeeze', 0.0)) if x > 300.7 else x
    X1, X2, O1, O2, P_ = list(m); D_ = X2 - X1; S_ = (O2 - O1 + P_) / (O2 - O1)
    x = x if x <= X1 else (X1 if x < X2 else x - D_)
    return x if x <= O1 else (O1 + (x - O1) * S_ if x <= O2 else x + P_)
CFG['DOWN_X'] = xmap(322.0)                           # exit driveway
CFG['DOCK'] = (xmap(CFG['DOCK'][0]), CFG['DOCK'][1])  # the dock moved with the warehouse
sc.render.fps = RENDER_FPS
FPS = RENDER_FPS / SPEED                               # planner steps: faster playback

sc.frame_set(1); mw = cam.matrix_world.copy()          # camera holds still
if cam.animation_data: cam.animation_data_clear()
cam.matrix_world = mw

parts = [o for o in bpy.data.objects if o.get('gd_fleet') == TRUCK]
assert parts, 'truck %s not found - run fleet_hide.py and fleet_place.py first' % TRUCK
TR = next(o for o in parts if o.name.endswith('_tractor'))
TL = max((o for o in parts if o is not TR and '_logo' not in o.name and not o.get('gd_wheel')), key=lambda o: max(o.dimensions))
LOGOS = [o for o in parts if '_logo' in o.name]
for o in [o for o in bpy.data.objects if o.get('gd_wheel')]: bpy.data.objects.remove(o)
print('[grandar] moving truck:', TR.name, TL.name, len(LOGOS), 'logos, dock R%d' % DOCK_N)

sun = bpy.data.objects.get('sun')
sdir = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized() if sun else Vector((0, 0, 1))
def visible(p, margin=0.0):      # the truck body itself is in the picture
    for r in rects(p):
        for x, y in r:
            for z in (0.0, 4.0):
                q = Vector((x, y, z))
                for pt in [q]:
                    u, v, d = world_to_camera_view(sc, cam, pt)
                    if d > 0 and -margin < u < 1 + margin and -margin < v < 1 + margin: return True
    return False

A, S, Rv, D = dock_cycle(visible, 1.0); k = SPEED
moving = len(A) + len(S) + len(Rv) + len(D)
park = int(PARK_S * RENDER_FPS)
P = moving + park                                      # loop length follows the (faster) motion
sc.frame_start, sc.frame_end = 1, P
track = (A + S + Rv + hold(Rv[-1], park) + D)[:P]
print('[grandar] arrive %.1fs, back in %.1fs, at the dock %.1fs, leave %.1fs (speed x%.2f)' % (len(A) / RENDER_FPS, len(Rv) / RENDER_FPS, park / RENDER_FPS, len(D) / RENDER_FPS, k))

# collision check against the parked trucks
others = {}
for o in bpy.data.objects:
    f = o.get('gd_fleet')
    if f and f != TRUCK and o.name.endswith('_tractor') and not o.hide_render:
        m = o.matrix_world; h = math.atan2(m[1][0], m[0][0])
        others[f] = {'x': m.translation.x, 'y': m.translation.y, 'h': h, 't': h}
worst = min(((min(gap(p, q) for p in track[::3]), f) for f, q in others.items()), default=(99, '-'))
print('[grandar] closest approach to a parked truck: %.1f m (%s)' % worst)

# steerable front wheels: cut from a COPY of the full tractor model; the shared model stays untouched
full = bpy.data.meshes.get('tractor') or TR.data
TR['gd_mesh0'] = full.name
TR.data = full.copy()
bm = bmesh.new(); bm.from_mesh(TR.data); bm.faces.ensure_lookup_table()
seen = set(); islands = []
for f in bm.faces:
    if f.index in seen: continue
    stack = [f]; isl = []; seen.add(f.index)
    while stack:
        g = stack.pop(); isl.append(g)
        for e in g.edges:
            for h2 in e.link_faces:
                if h2.index not in seen: seen.add(h2.index); stack.append(h2)
    islands.append(isl)
WHEELS = []; dead = set()
for side in (1, -1):
    sel = []
    for isl in islands:
        vs = {v for f in isl for v in f.verts}
        xs = [v.co.x for v in vs]; ys = [v.co.y * side for v in vs]; zs = [v.co.z for v in vs]
        if 1.9 < min(xs) and max(xs) < 3.35 and 0.75 < min(ys) and max(ys) < 1.45 and min(zs) > -0.05 and max(zs) < 1.2: sel.append(isl)
    if not sel: continue
    big = max(sel, key=len); bv = {v for f in big for v in f.verts}
    ax_x = (min(v.co.x for v in bv) + max(v.co.x for v in bv)) / 2; ax_z = (min(v.co.z for v in bv) + max(v.co.z for v in bv)) / 2
    rad = (max(v.co.z for v in bv) - min(v.co.z for v in bv)) / 2 + 0.04
    sel = [isl for isl in sel if all(math.hypot(v.co.x - ax_x, v.co.z - ax_z) <= rad for f in isl for v in f.verts)]
    vs = {v for isl in sel for f in isl for v in f.verts}
    c = Vector((ax_x, (min(v.co.y for v in vs) + max(v.co.y for v in vs)) / 2, ax_z))
    keep = {f.index for isl in sel for f in isl}; dead |= keep
    wme = TR.data.copy(); wbm = bmesh.new(); wbm.from_mesh(wme); wbm.faces.ensure_lookup_table()
    bmesh.ops.delete(wbm, geom=[f for f in wbm.faces if f.index not in keep], context='FACES')
    bmesh.ops.delete(wbm, geom=[v for v in wbm.verts if not v.link_faces], context='VERTS')
    for v in wbm.verts: v.co -= c
    wbm.to_mesh(wme); wbm.free()
    w = bpy.data.objects.new('%s_wheel%s' % (TRUCK, 'L' if side > 0 else 'R'), wme); w['gd_wheel'] = 1; w['gd_fleet'] = TRUCK
    for col in TR.users_collection: col.objects.link(w)
    w.parent = TR; w.matrix_parent_inverse.identity(); w.location = c; w.rotation_mode = 'XYZ'; w.color = TR.color
    for key in TR.keys():
        if key not in ('gd_fleet', 'gd_part', 'gd_mesh0', 'gd_role'): w[key] = TR[key]
    WHEELS.append(w)
if dead:
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(TR.data); bm.free()
print('[grandar] steerable front wheels:', len(WHEELS))

# keyframes
Z_TR, Z_TL = TR.location.z, TL.location.z
for o in [TR, TL] + LOGOS:
    if o.animation_data: o.animation_data_clear()
    o.rotation_mode = 'XYZ'; o.hide_render = False; o.hide_viewport = False
for f in range(1, P + 1):
    p = track[f - 1]
    TR.location = (p['x'], p['y'], Z_TR); TR.rotation_euler = (0, 0, p['h'])
    TR.keyframe_insert('location', frame=f); TR.keyframe_insert('rotation_euler', frame=f)
    for o in [TL] + LOGOS:
        o.location = (p['x'], p['y'], Z_TL); o.rotation_euler = (0, 0, p['t'])
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    for w in WHEELS:
        w.rotation_euler = (0, -p['sp'], p['st']); w.keyframe_insert('rotation_euler', frame=f)
for o in [TR, TL] + LOGOS + WHEELS:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
print('[grandar] %s docking loop ready: %d frames (%.0f s) - in Colab set FRAMES = \'1-%d\'; saved' % (TRUCK, P, P / RENDER_FPS, P))
