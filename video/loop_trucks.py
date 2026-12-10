# Seamless 12-second loop with real "arrive / leave" traffic:
#  * the white reefer in the yard (truck D) starts parked, drives off along the exit route and leaves the frame completely;
#  * an identical truck (A) drives in from outside the frame and parks exactly where D stood -> frame 300 == frame 1;
#  * the truck at the dock is parked, road traffic outside the yard is removed, the camera holds still,
#    so the clip loops without any jump. Run once; the file is saved.
TRACTOR, TRAILER = 'tractor_3', 'obj_53_7'     # the white reefer with the gold tractor
DOCKED = ('tractor_4', 'obj_28_8', 'logo_5')                       # the container truck leaving the dock -> parked
L_TRAILER = 8.0          # kingpin -> trailer axles (m)
V_MAX_D = 9.0            # top speed of the leaving truck, m/s (it is raised automatically if needed)
STOP_A = 288             # frame where the arriving truck stops
MARGIN = 0.03            # how far outside the picture counts as "out of frame"
import bpy, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
sc = bpy.context.scene; cam = sc.camera
F0, F1 = 1, 300; sc.frame_start, sc.frame_end = F0, F1; FPS = sc.render.fps or 25
sc.frame_set(F0); bpy.context.view_layer.update()
def find_truck(xy):   # tractor + trailer standing at this spot at frame 1 (names differ between builds)
    c = Vector(xy); best = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.endswith('_arrive') or o.name.startswith('logo'): continue
        if (Vector((o.matrix_world.translation.x, o.matrix_world.translation.y)) - c).length < 0.3: best.append(o)
    trc = [o for o in best if o.data.name.startswith('tractor') or any(m and m.name.startswith('GD_tractor') for m in o.data.materials)]
    tlc = [o for o in best if o not in trc]
    return (trc[0] if trc else None), (max(tlc, key=lambda o: max(o.dimensions)) if tlc else None)
tr, tl = bpy.data.objects.get(TRACTOR), bpy.data.objects.get(TRAILER)
if not (tr and tl): tr, tl = find_truck((280.88, 7.65))
assert tr and tl, 'truck objects not found near (280.9, 7.7)'
print('[grandar] leaving truck:', tr.name, tl.name)
def decal_of(trailer):   # the logo panel that rides on a trailer (same position and turn every frame)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('logo') and not o.name.endswith('_arrive') and \
           (o.matrix_world.translation - trailer.matrix_world.translation).length < 0.02 and \
           abs(o.matrix_world[0][0] - trailer.matrix_world[0][0]) < 1e-3: return o
dc = decal_of(tl)
moving = [o for o in (tr, tl, dc) if o]

# ---- 1. camera holds still (pose of frame 1), so the loop has no jump
sc.frame_set(F0)
mw = cam.matrix_world.copy()
if cam.animation_data: cam.animation_data_clear()
cam.matrix_world = mw

# ---- 2. pose of every object at frame 1
sc.frame_set(F0); bpy.context.view_layer.update()
def pose2d(o):
    m = o.matrix_world; return Vector((m.translation.x, m.translation.y)), math.atan2(m[1][0], m[0][0]), m.translation.z
P0, H0, Z_TR = pose2d(tr); _, HT0, Z_TL = pose2d(tl)

# ---- 3. everything else that moves: the docked truck stays parked, other traffic is removed
def is_moving(o):
    ad = o.animation_data
    if not ad or not ad.action: return False
    for fc in ad.action.fcurves:
        if fc.data_path == 'location' and len(fc.keyframe_points) > 2:
            vals = [k.co[1] for k in fc.keyframe_points]
            if max(vals) - min(vals) > 0.05: return True
    return False
skip = set(moving) | {cam}
yl = bpy.data.collections.get('yard_life')
if yl: skip |= set(yl.all_objects)
t4, t4l = bpy.data.objects.get(DOCKED[0]), bpy.data.objects.get(DOCKED[1])
if not (t4 and t4l): t4, t4l = find_truck((297.54, 20.08))
t4d = decal_of(t4l) if t4l else None
DOCKED_OBJ = [t4, t4l, t4d]
for o in DOCKED_OBJ:
    if not o: continue
    sc.frame_set(F0); m = o.matrix_world.copy()
    o.animation_data_clear(); o.matrix_world = m; o.hide_render = False; o.hide_viewport = False; skip.add(o)
# push the docked truck back against the dock (it had already started to pull out)
if t4:
    fwd = Vector((t4.matrix_world[0][0], t4.matrix_world[1][0], 0)).normalized()
    back = max(0.0, (21.5 - t4.matrix_world.translation.y) / -fwd.y) if abs(fwd.y) > 0.5 else 0.0
    for o in DOCKED_OBJ:
        if o: o.location -= fwd * back
removed = 0
for o in bpy.data.objects:
    if o in skip or o.type not in ('MESH', 'CURVE'): continue
    if is_moving(o):
        o.animation_data_clear(); o.hide_render = True; o.hide_viewport = True; removed += 1
# doors opened earlier on the trucks that now drive: remove them
for o in [o for o in bpy.data.objects if o.get('gd_door') and o.parent in moving]: bpy.data.objects.remove(o)

# ---- 4. the arriving truck A = identical copy of D
def clone(o):
    c = o.copy(); c.animation_data_clear(); c.name = o.name + '_arrive'
    for col in o.users_collection: col.objects.link(c)
    return c
for o in [o for o in bpy.data.objects if o.name.endswith('_arrive')]: bpy.data.objects.remove(o)
A = [clone(o) for o in moving]
for o in moving: o.animation_data_clear()

# ---- geometry helpers
def mat(p, h, z): return Matrix.Translation((p.x, p.y, z)) @ Matrix.Rotation(h, 4, 'Z')
sun = bpy.data.objects.get('sun')
sdir = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized() if sun else Vector((0, 0, 1))
def corners(o, M):
    out = []
    for c in o.bound_box:
        p = M @ Vector(c); out.append(p)
        if p.z > 0.5 and sdir.z > 0.05: out.append(p - sdir * (p.z / sdir.z))      # tip of its shadow on the ground
    return out
def visible(tp, th, lp, lh):
    pts = corners(tr, mat(tp, th, Z_TR)) + corners(tl, mat(lp, lh, Z_TL))
    for p in pts:
        u, v, d = world_to_camera_view(sc, cam, p)
        if d > 0 and -MARGIN < u < 1 + MARGIN and -MARGIN < v < 1 + MARGIN: return True
    return False

# ---- 5. route of the leaving truck: forward from its spot, along the yard exit to the road
def catmull(pts, n=12):
    out = []
    P = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return out
hv = Vector((math.cos(H0), math.sin(H0)))
W = [P0, P0 + hv * 6] + [Vector(p) for p in ((293.0, 8.4), (299.5, 6.6), (304.3, 5.5), (310.3, 5.7), (316.1, 2.6), (319.9, -4.0), (321.9, -12.2),
                                              (322.8, -21.5), (327.5, -30.4), (337.3, -34.9), (349.0, -35.7), (361.6, -36.4), (420.0, -37.0), (520.0, -37.0))]
def resample(pts, step=0.5):
    out = [pts[0]]; acc = 0.0
    for a, b in zip(pts, pts[1:]):
        seg = (b - a).length; t = step - acc
        while t <= seg: out.append(a + (b - a) * (t / seg)); t += step
        acc = seg - (t - step)
    out.append(pts[-1]); return out
raw = resample(catmull(W)); route = [p.copy() for p in raw]
for _ in range(6):     # smooth the curve so the truck never turns sharper than a real truck can (~9 m radius)
    route = [route[0]] + [(route[i - 1] + route[i] * 2 + route[i + 1]) / 4 for i in range(1, len(route) - 1)] + [route[-1]]
    route[:8] = raw[:8]
cum = [0.0]
for a, b in zip(route, route[1:]): cum.append(cum[-1] + (b - a).length)
def at(s):
    s = max(0.0, min(s, cum[-1] - 0.01))
    lo, hi = 0, len(cum) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if cum[mid] <= s: lo = mid
        else: hi = mid
    t = (s - cum[lo]) / max(1e-6, cum[lo + 1] - cum[lo]); d = route[lo + 1] - route[lo]
    return route[lo] + d * t, math.atan2(d.y, d.x)

def simulate_D(vmax, acc=1.8, start=10):
    out = []; s = v = 0.0; kp = P0.copy(); ax = kp - Vector((math.cos(HT0), math.sin(HT0))) * L_TRAILER; th_prev = H0
    for f in range(F0, F1 + 1):
        if f > start:
            for _ in range(8):                      # sub-steps for a smooth trailer
                v = min(vmax, v + acc / FPS / 8); s += v / FPS / 8
                p, h = at(s); kp = p
                dv = kp - ax; ax = kp - dv.normalized() * L_TRAILER
        p, h = at(s) if s > 0 else (P0, H0)
        while h - th_prev > math.pi: h -= 2 * math.pi
        while h - th_prev < -math.pi: h += 2 * math.pi
        th_prev = h
        dv = p - ax; lh = math.atan2(dv.y, dv.x)
        while lh - h > math.pi: lh -= 2 * math.pi
        while lh - h < -math.pi: lh += 2 * math.pi
        out.append((f, p.copy(), h, lh))
    return out
for vmax in (V_MAX_D, 10.5, 12.0, 14.0):
    D = simulate_D(vmax)
    gone = next((f for f, p, h, lh in D if f > 40 and not visible(p, h, p, lh)), None)
    if gone and gone < F1 - 20 and all(not visible(p, h, p, lh) for f, p, h, lh in D if f >= gone): break
print('[grandar] leaving truck: top speed %.1f m/s, out of frame from frame %s' % (vmax, gone))

# ---- 6. the arriving truck: straight in from outside the frame, brakes and stops exactly on D's spot
back = -hv
need = 0.0
while visible(P0 + back * need, H0, P0 + back * need, H0) and need < 400: need += 2.0
need += 8.0
T = (STOP_A - F0) / FPS; dec = 1.8
dist = max(need, 40.0)
if dist > dec * T * T / 2: dec = 2 * dist / (T * T) + 0.01
v_a = dec * (T - math.sqrt(max(0.0, T * T - 2 * dist / dec)))
t_cruise = T - v_a / dec
def s_a(f):   # distance still to go
    t = (f - F0) / FPS
    if t >= T: return 0.0
    if t <= t_cruise: return dist - v_a * t
    r = T - t; return dec * r * r / 2
print('[grandar] arriving truck: starts %.0f m away (out of frame), %.1f m/s, stops at frame %d' % (dist, v_a, STOP_A))

# ---- 7. keyframes
def key(o, p, h, z, f):      # explicit angle (no 360-degree flips between frames)
    o.rotation_mode = 'XYZ'; o.location = (p.x, p.y, z); o.rotation_euler = (0.0, 0.0, h)
    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
def hide_key(o, f, h):
    o.hide_render = h; o.hide_viewport = h
    o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
Dtr, Dtl, Ddc = tr, tl, dc
Atr, Atl = A[0], A[1]; Adc = A[2] if len(A) > 2 else None
for f, p, h, lh in D:
    key(Dtr, p, h, Z_TR, f); key(Dtl, p, lh, Z_TL, f)
    if Ddc: key(Ddc, p, lh, Z_TL, f)
    pa = P0 + back * s_a(f)
    key(Atr, pa, H0, Z_TR, f); key(Atl, pa, HT0, Z_TL, f)
    if Adc: key(Adc, pa, HT0, Z_TL, f)
for o in [Dtr, Dtl, Ddc]:
    if not o: continue
    hide_key(o, F0, False)
    if gone: hide_key(o, min(F1, gone + 2), True)
for o in [Atr, Atl, Adc]:
    if o: hide_key(o, F0, False)
for o in moving + A:
    if o and o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR' if not fc.data_path.startswith('hide') else 'CONSTANT'
sc.frame_set(F0)
bpy.ops.wm.save_mainfile()
print('[grandar] loop ready: other traffic removed: %d objects; camera still; saved' % removed)
