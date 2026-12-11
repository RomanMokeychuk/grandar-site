# GENERATED: traffic_plan.py + traffic_blender.py
# Pure-python traffic planner for the GRANDAR yard (no Blender needed, so it can be tested anywhere).
# Coordinates: Blender world metres. Yard asphalt x 195..352, y -7..37; dock wall y~36; entry driveway x=242, exit driveway x=322.
import math

FPS = 25
P = 800                       # loop length in frames (32 s)
WHEELBASE = 4.0               # fifth wheel -> front axle (m), used for the steering angle
L_TR = 8.0                    # kingpin -> trailer axle group (m)
CFG = {'L_TR': L_TR}
R_WHEEL = 0.53

def fillet(pts, r, step=0.1):
    """Polyline with rounded corners -> dense list of (x, y, heading, curvature)."""
    P_ = [tuple(p) for p in pts]; out = []
    def seg(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); h = math.atan2(dy, dx)
        n = max(1, int(L / step))
        for i in range(n): out.append((a[0] + dx * i / n, a[1] + dy * i / n, h, 0.0))
    cur = P_[0]
    for i in range(1, len(P_) - 1):
        a, b, c = P_[i - 1], P_[i], P_[i + 1]
        h1 = math.atan2(b[1] - a[1], b[0] - a[0]); h2 = math.atan2(c[1] - b[1], c[0] - b[0])
        turn = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
        if abs(turn) < 1e-4: continue
        t = r * math.tan(abs(turn) / 2)
        p1 = (b[0] - t * math.cos(h1), b[1] - t * math.sin(h1))
        seg(cur, p1)
        sgn = 1 if turn > 0 else -1
        cx, cy = p1[0] - sgn * r * math.sin(h1), p1[1] + sgn * r * math.cos(h1)
        arc = abs(turn) * r; n = max(2, int(arc / step))
        for k in range(n):
            hh = h1 + turn * k / n
            out.append((cx + sgn * r * math.sin(hh), cy - sgn * r * math.cos(hh), hh, sgn / r))
        cur = (b[0] + t * math.cos(h2), b[1] + t * math.sin(h2))
    seg(cur, P_[-1]); last = P_[-1]; h = out[-1][2]; out.append((last[0], last[1], h, 0.0))
    out = smooth_path(out, step)
    # unwrap headings
    res = [out[0]]
    for x, y, h, k in out[1:]:
        while h - res[-1][2] > math.pi: h -= 2 * math.pi
        while h - res[-1][2] < -math.pi: h += 2 * math.pi
        res.append((x, y, h, k))
    return res

def smooth_path(pts, step, win=2.5, passes=3):
    """moving average over ~win metres: turns start and end gradually like a real steering wheel.
    The ends are extended straight before smoothing and pulled back exactly onto the original end points
    (spread over 3 m), so start and end poses stay exact and there is no kink anywhere."""
    k = max(1, int(win / step / 2)); n0 = len(pts)
    if n0 < 4: return pts
    P = [(p[0], p[1]) for p in pts]
    def ext(a, b, m):
        dx, dy = a[0] - b[0], a[1] - b[1]; d = math.hypot(dx, dy) or 1e-6
        return [(a[0] + dx / d * step * (i + 1), a[1] + dy / d * step * (i + 1)) for i in range(m)]
    m = k * passes + 2
    P = ext(P[0], P[1], m)[::-1] + P + ext(P[-1], P[-2], m); n = len(P)
    for _ in range(passes):
        Q = P[:]; acc_x = [0.0]; acc_y = [0.0]
        for x, y in P: acc_x.append(acc_x[-1] + x); acc_y.append(acc_y[-1] + y)
        for i in range(k, n - k):
            Q[i] = ((acc_x[i + k + 1] - acc_x[i - k]) / (2 * k + 1), (acc_y[i + k + 1] - acc_y[i - k]) / (2 * k + 1))
        P = Q
    P = P[m:m + n0]
    for end in (0, 1):                                          # pull the ends back onto the exact original points
        idx = range(n0) if end == 0 else range(n0 - 1, -1, -1)
        o = pts[0] if end == 0 else pts[-1]; first = P[0] if end == 0 else P[-1]
        dx, dy = o[0] - first[0], o[1] - first[1]; dist = 0.0; prev = None
        for i in idx:
            if prev is not None: dist += math.hypot(P[i][0] - P[prev][0], P[i][1] - P[prev][1])
            if dist > 3.0: break
            w = 1 - dist / 3.0; P[i] = (P[i][0] + dx * w, P[i][1] + dy * w); prev = i
    out = []
    for i in range(n0):
        a, b = P[max(0, i - 1)], P[min(n0 - 1, i + 1)]
        out.append([P[i][0], P[i][1], math.atan2(b[1] - a[1], b[0] - a[0]), 0.0])
    out[0][2] = pts[0][2]; out[-1][2] = pts[-1][2]
    for i in range(1, n0 - 1):
        dh = (out[i + 1][2] - out[i - 1][2] + math.pi) % (2 * math.pi) - math.pi
        ds = math.hypot(out[i + 1][0] - out[i - 1][0], out[i + 1][1] - out[i - 1][1]) or 1e-6
        out[i][3] = dh / ds
    return [tuple(p) for p in out]

def timing(path, vcap, v0, v1, acc=2.0, dec=2.6, alat=3.0):
    """Speed profile along a dense path -> list of path indices, one per frame (first = 0, last = end)."""
    n = len(path); ds = [0.0] + [math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]) for i in range(1, n)]
    vm = [min(vcap, math.sqrt(alat / abs(p[3])) if p[3] else vcap) for p in path]
    v = vm[:]; v[0] = min(v[0], v0)
    for i in range(1, n): v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * acc * ds[i]))
    v[-1] = min(v[-1], v1)
    for i in range(n - 2, -1, -1): v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * dec * ds[i + 1]))
    t = [0.0]
    for i in range(1, n): t.append(t[-1] + ds[i] / max(0.02, (v[i] + v[i - 1]) / 2))
    idx = []; j = 0; f = 0                    # fractional path positions: smooth even at walking speed
    while True:
        tt = f / FPS
        while j < n - 1 and t[j + 1] <= tt: j += 1
        if j >= n - 1: idx.append(float(n - 1)); break
        dt = max(1e-9, t[j + 1] - t[j]); tau = tt - t[j]                    # constant acceleration inside a step:
        v0 = v[j]; a_ = (v[j + 1] - v0) / dt                                # speed changes smoothly, no creep-and-stop
        sd = v0 * tau + 0.5 * a_ * tau * tau; w = min(1.0, max(0.0, sd / max(1e-9, ds[j + 1])))
        idx.append(j + w)
        f += 1
    return idx

def trailer_follow(poses, th0):
    """poses: list of (x, y) kingpin positions (dense). Returns trailer heading per pose (tractor driving forward)."""
    L = CFG['L_TR']
    ax = (poses[0][0] - L * math.cos(th0), poses[0][1] - L * math.sin(th0)); out = []
    for x, y in poses:
        dx, dy = x - ax[0], y - ax[1]; d = math.hypot(dx, dy) or 1e-6
        ax = (x - dx / d * L, y - dy / d * L)
        a = math.atan2(dy, dx); out.append(unwrap_to(a, out[-1]) if out else a)
    return out

def unwrap_to(a, ref):
    while a - ref > math.pi: a -= 2 * math.pi
    while a - ref < -math.pi: a += 2 * math.pi
    return a

def poses_on(path, idx, th_tr, direction=1, s_off=0.0):
    """frame list of dicts: tractor x,y,h; trailer h; steer; wheel spin."""
    out = []; s_acc = s_off; prev = None; n = len(path)
    for k, fi in enumerate(idx):
        i = int(fi); w = fi - i; j = min(i + 1, n - 1)
        x = path[i][0] + (path[j][0] - path[i][0]) * w; y = path[i][1] + (path[j][1] - path[i][1]) * w
        h = path[i][2] + (path[j][2] - path[i][2]) * w; kap = path[i][3]
        if prev is not None: s_acc += direction * math.hypot(x - prev[0], y - prev[1])
        prev = (x, y)
        st = max(-0.6, min(0.6, math.atan(WHEELBASE * kap)))
        tt_ = th_tr[i] + (th_tr[j] - th_tr[i]) * w
        out.append({'x': x, 'y': y, 'h': h, 't': unwrap_to(tt_, h), 'st': st, 'sp': -s_acc / R_WHEEL})
    return out

def hold(p, n):
    return [dict(p) for _ in range(n)]

# ------------------------------------------------------------------ lanes
UP_X, DOWN_X = 319.0, 322.0   # exit driveway centre line (keeps the trucks off the curved walkway)
LANE_OUT_DOCK = 10.0
DOCK_DEFAULT = (297.5, 21.5)          # tractor (fifth wheel) when parked at the dock, facing the yard (-y)
LANE_IN_DOCK = 10.0            # arrival lane for dock trucks
LANE_REEFER = -1.0            # reefer lane (parks on it)
SPOT = (270.0, -1.0)          # reefer parking spot (heading +x)
R = 8.0

def reverse_into_dock(K0, L, dock, r_a=9.0):
    """Physical backing-in. The trailer axle leads (its path is planned: straight back, one smooth turn, straight into
    the dock); the kingpin sits L in front of it; the tractor's front axle trails the kingpin (follow-the-leader).
    Starts with tractor and trailer straight, heading +x, kingpin at K0. Returns dense list of
    (kx, ky, tractor_h, trailer_h, signed_ds) and the steer per pose."""
    A0 = (K0[0] - L, K0[1]); Aend = (dock[0], dock[1] + L)
    apath = fillet([A0, (dock[0], A0[1]), Aend], r_a, step=0.05)          # axle travel path (moving backwards)
    out = []; F = (K0[0] + WHEELBASE, K0[1]); prevK = None
    for x, y, d, kap in apath:
        th_t = d + math.pi                                                 # trailer faces against its travel
        K = (x + L * math.cos(th_t), y + L * math.sin(th_t))
        dx, dy = F[0] - K[0], F[1] - K[1]; dd = math.hypot(dx, dy) or 1e-6
        F = (K[0] + dx / dd * WHEELBASE, K[1] + dy / dd * WHEELBASE)       # front axle trails while reversing
        th = math.atan2(F[1] - K[1], F[0] - K[0])
        ds = 0.0 if prevK is None else -math.hypot(K[0] - prevK[0], K[1] - prevK[1])
        out.append([K[0], K[1], th, th_t, ds]); prevK = K
    for i in range(1, len(out)):                                           # continuous angles
        out[i][2] = unwrap_to(out[i][2], out[i - 1][2]); out[i][3] = unwrap_to(out[i][3], out[i - 1][3])
    return out

def dock_cycle(visible, k=1.0):
    DOWN_X = CFG.get('DOWN_X', 322.0)
    """comes in by the left driveway, drives along the docks past its dock, stops, backs in (physically), stays,
    pulls out and leaves by the right driveway."""
    DOCK = CFG.get('DOCK', DOCK_DEFAULT); L = CFG['L_TR']
    Qx = DOCK[0] + L + 11.0
    arr_path = fillet([(242, -45), (242, LANE_IN_DOCK), (Qx, LANE_IN_DOCK)], 10.0)
    arr_tr = trailer_follow([(p[0], p[1]) for p in arr_path], math.pi / 2)
    dep_path = fillet([DOCK, (DOCK[0], LANE_OUT_DOCK), (DOWN_X, LANE_OUT_DOCK), (DOWN_X, -60)], 10.0)
    dep_tr = trailer_follow([(p[0], p[1]) for p in dep_path], -math.pi / 2)
    A = poses_on(arr_path, timing(arr_path, 9.0 * k, 9.0 * k, 0.0), arr_tr)
    first = next((n for n, p in enumerate(A) if visible(p)), 0); A = A[max(0, first - 2):]
    # backing in: timing along the kingpin's path, steering from the tractor's own turning
    rv = reverse_into_dock((A[-1]['x'], A[-1]['y']), L, DOCK)
    rpath = [(p[0], p[1], p[2], 0.0) for p in rv]
    idx = timing(rpath, 3.6, 0.0, 0.0, acc=1.2, dec=1.4)
    Rv = []; s_acc = -A[-1]['sp'] * R_WHEEL
    for n, fi in enumerate(idx):
        i = int(fi); w = fi - i; i2 = min(i + 1, len(rv) - 1)
        x, y, th, tt = [rv[i][q] + (rv[i2][q] - rv[i][q]) * w for q in range(4)]
        j = max(1, i)
        dth = rv[j][2] - rv[j - 1][2]; ds = rv[j][4] or -1e-6
        st = max(-0.6, min(0.6, math.atan(WHEELBASE * dth / ds)))
        if n: s_acc -= math.hypot(x - Rv[-1]['x'], y - Rv[-1]['y'])
        Rv.append({'x': x, 'y': y, 'h': th, 't': tt, 'st': st, 'sp': -s_acc / R_WHEEL})
    for n in range(1, len(Rv)): Rv[n]['st'] = 0.7 * Rv[n - 1]['st'] + 0.3 * Rv[n]['st']   # steering wheel can't jump
    res = unwrap_to(A[-1]['t'], Rv[0]['t']) - Rv[0]['t']; d0 = 0.0
    for n in range(len(Rv)):                                   # leftover trailer angle fades over the first 2 m of reversing
        if n: d0 += math.hypot(Rv[n]['x'] - Rv[n - 1]['x'], Rv[n]['y'] - Rv[n - 1]['y'])
        if d0 >= 2.0: break
        Rv[n]['t'] += res * (1 - d0 / 2.0)
    sh = round((A[-1]['h'] - Rv[0]['h']) / (2 * math.pi)) * 2 * math.pi
    st_ = round((A[-1]['t'] - Rv[0]['t']) / (2 * math.pi)) * 2 * math.pi
    for p in Rv: p['h'] += sh; p['t'] += st_
    stop = []
    for n in range(14):     # standstill at Q: only the front wheels turn to the reversing angle
        p = dict(A[-1]); p['st'] = Rv[min(len(Rv) - 1, 6)]['st'] * (n + 1) / 14; stop.append(p)
    D = poses_on(dep_path, timing(dep_path, 9.0 * k, 0.0, 9.0 * k), dep_tr, s_off=-Rv[-1]['sp'] * R_WHEEL)
    sh = round((Rv[-1]['h'] - D[0]['h']) / (2 * math.pi)) * 2 * math.pi
    st_ = round((Rv[-1]['t'] - D[0]['t']) / (2 * math.pi)) * 2 * math.pi
    for p in D: p['h'] += sh; p['t'] += st_
    last = max((n for n, p in enumerate(D) if visible(p)), default=len(D) - 1); D = D[:last + 3]
    # the tractor may stand a few degrees off straight at the dock (like real trucks); it straightens while pulling out
    off = Rv[-1]['h'] - unwrap_to(D[0]['h'], Rv[-1]['h'])
    for n in range(min(30, len(D))):
        D[n]['h'] = unwrap_to(D[n]['h'], Rv[-1]['h']) + off * (1 - n / 30)
    return A, stop, Rv, D

def reefer_cycle(visible, k=1.0):
    arr_path = fillet([(242, -45), (242, LANE_REEFER), SPOT], R)
    arr_tr = trailer_follow([(p[0], p[1]) for p in arr_path], math.pi / 2)
    dep_path = fillet([SPOT, (DOWN_X, LANE_REEFER), (DOWN_X, -60)], R)
    dep_tr = trailer_follow([(p[0], p[1]) for p in dep_path], 0.0)
    A = poses_on(arr_path, timing(arr_path, 9.0 * k, 9.0 * k, 0.0), arr_tr)
    first = next((n for n, p in enumerate(A) if visible(p)), 0); A = A[max(0, first - 8):]
    D = poses_on(dep_path, timing(dep_path, 9.0 * k, 0.0, 9.0 * k), dep_tr, s_off=-A[-1]['sp'] * R_WHEEL)
    last = max((n for n, p in enumerate(D) if visible(p)), default=len(D) - 1); D = D[:last + 8]
    return A, D

def build(visible, log=print):
    """Returns {'dock': [600 poses], 'reefer': [600 poses]} that loop seamlessly."""
    for k in (1.0, 1.1, 1.2, 1.3):
        A, S, Rv, D = dock_cycle(visible, k)
        moving = len(A) + len(S) + len(Rv) + len(D)
        if moving + 40 <= P: break
    park = P - moving
    dock = A + S + Rv + hold(Rv[-1], park) + D
    log('[grandar] dock truck: arrive %.1fs, back in %.1fs, parked %.1fs, leave %.1fs (speed x%.2f)' % (len(A) / FPS, len(Rv) / FPS, park / FPS, len(D) / FPS, k))
    # the white reefer just stands parked in the yard for the whole clip
    reefer = hold({'x': SPOT[0], 'y': SPOT[1], 'h': 0.0, 't': 0.0, 'st': 0.0, 'sp': 0.0}, P)
    log('[grandar] reefer: parked in the yard')
    return dock, reefer

def rects(p, tr_len=14.4, tr_front=1.2):
    """two oriented rectangles (tractor, trailer) as corner lists."""
    def rect(cx, cy, h, x0, x1, w):
        c, s = math.cos(h), math.sin(h)
        return [(cx + c * x - s * y, cy + s * x + c * y) for x, y in ((x0, -w), (x1, -w), (x1, w), (x0, w))]
    return [rect(p['x'], p['y'], p['h'], -2.4, 4.0, 1.3), rect(p['x'], p['y'], p['t'], -(tr_len - tr_front), tr_front, 1.3)]

def overlap(a, b):
    for poly in (a, b):
        for i in range(4):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % 4]; nx, ny = y2 - y1, x1 - x2
            pa = [nx * x + ny * y for x, y in a]; pb = [nx * x + ny * y for x, y in b]
            if max(pa) < min(pb) or max(pb) < min(pa): return False
    return True

def collide(p, q, pad=0.6):
    ra = rects(p); rb = rects(q)
    def grow(r, d):
        cx = sum(x for x, _ in r) / 4; cy = sum(y for _, y in r) / 4
        return [(cx + (x - cx) * (1 + d / max(1e-6, math.hypot(x - cx, y - cy))), cy + (y - cy) * (1 + d / max(1e-6, math.hypot(x - cx, y - cy)))) for x, y in r]
    return any(overlap(grow(a, pad), b) for a in ra for b in rb)

def _pts(p):
    out = []
    for r in rects(p): out += r
    return out

def gap(p, q):
    """smallest distance between the corners/edges of two trucks (approximate, metres; 0 if touching)."""
    if collide(p, q, pad=0.0): return 0.0
    A = _pts(p); B = _pts(q)
    return min(math.hypot(ax - bx, ay - by) for ax, ay in A for bx, by in B)

def schedule(dock, reefer, visible, log=print):
    """shift the reefer's loop so the two trucks keep the biggest distance; returns offset (frames)."""
    best = None
    for off in range(0, P, 5):
        g = 99.0
        for f in range(0, P, 3):
            q = reefer[(f + off) % P]; p = dock[f]
            if abs(p['x'] - q['x']) + abs(p['y'] - q['y']) < 40: g = min(g, gap(p, q))
            if best and g <= best[0]: break
        if best is None or g > best[0]: best = (g, off)
    log('[grandar] reefer time offset %d frames, closest approach between the trucks %.1f m' % (best[1], best[0]))
    return best[1]

# ===================================================================== Blender part
# Yard traffic for a seamless 32-second loop (800 frames):
#  * the container truck comes in by the left driveway, drives along the docks, stops, BACKS INTO ITS DOCK
#    (the trailer swings like a real semi-trailer), stays, pulls out and leaves the frame; then the next one comes;
#  * the white reefer stands parked in the yard;
#  * front wheels of both tractors steer and roll; trailers follow their tractor like real ones;
#  * everything else that used to move is removed, the camera holds still. Run once; the file is saved.
import bpy, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sc = bpy.context.scene; cam = sc.camera
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, P

# ---- the camera holds still (pose of frame 1)
sc.frame_set(1); mw = cam.matrix_world.copy()
if cam.animation_data: cam.animation_data_clear()
cam.matrix_world = mw
sc.frame_set(1); bpy.context.view_layer.update()

for o in [o for o in bpy.data.objects if o.name.endswith('_arrive') or o.get('gd_wheel')]: bpy.data.objects.remove(o)

def is_tractor(o): return o.type == 'MESH' and (o.data.name.startswith('tractor') or any(m and m.name.startswith('GD_tractor') for m in o.data.materials))
def find_truck(xy, role):
    tagged = [o for o in bpy.data.objects if o.get('gd_role') == role]
    if tagged:
        return (next((o for o in tagged if o.get('gd_part') == 'tractor'), None), next((o for o in tagged if o.get('gd_part') == 'trailer'), None),
                [o for o in tagged if o.get('gd_part') == 'decal'])
    c = Vector(xy); near = []
    for tol in (0.3, 1.0, 2.0):     # an earlier script may have pushed the truck back against the dock a little
        near = [o for o in bpy.data.objects if o.type == 'MESH' and not o.get('gd_role') and not o.hide_render and
                (Vector((o.matrix_world.translation.x, o.matrix_world.translation.y)) - c).length < tol]
        if any(is_tractor(o) for o in near): break
    tr0 = next((o for o in near if is_tractor(o)), None)
    if tr0:   # keep only parts standing exactly where that tractor stands
        t0 = tr0.matrix_world.translation
        near = [o for o in near if (o.matrix_world.translation - t0).length < 0.05]
    trc = [o for o in near if is_tractor(o)]
    rest = [o for o in near if o not in trc]
    dec = [o for o in rest if o.name.startswith('logo')]
    tl = [o for o in rest if o not in dec]
    tr = trc[0] if trc else None; tl = max(tl, key=lambda o: max(o.dimensions)) if tl else None
    for o, part in [(tr, 'tractor'), (tl, 'trailer')] + [(d, 'decal') for d in dec]:
        if o: o['gd_role'] = role; o['gd_part'] = part
    return tr, tl, dec
DTR, DTL, DDC = find_truck((297.54, 20.08), 'dock')
RTR, RTL, RDC = find_truck((280.88, 7.65), 'reefer')
assert DTR and DTL, 'container truck at the dock not found'
assert RTR and RTL, 'white reefer in the yard not found'
print('[grandar] container truck:', DTR.name, DTL.name, len(DDC), 'logos | reefer:', RTR.name, RTL.name, len(RDC), 'logos')
OURS = {DTR, DTL, RTR, RTL} | set(DDC) | set(RDC)

# ---- everything else that drove around is removed (it would jump at the loop seam)
def is_moving(o):
    ad = o.animation_data
    if not ad or not ad.action: return False
    for fc in ad.action.fcurves:
        if fc.data_path == 'location' and len(fc.keyframe_points) > 2:
            vals = [k.co[1] for k in fc.keyframe_points]
            if max(vals) - min(vals) > 0.05: return True
    return False
yl = bpy.data.collections.get('yard_life'); skip = set(yl.all_objects) if yl else set()
removed = 0
for o in bpy.data.objects:
    if o in OURS or o in skip or o is cam or o.type not in ('MESH', 'CURVE'): continue
    if is_moving(o): o.animation_data_clear(); o.hide_render = True; o.hide_viewport = True; removed += 1
for o in [o for o in bpy.data.objects if o.get('gd_door') and o.parent in OURS]: bpy.data.objects.remove(o)

# ---- what the camera sees (truck body + its shadow on the ground)
sun = bpy.data.objects.get('sun')
sdir = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized() if sun else Vector((0, 0, 1))
def visible(p, margin=0.03):
    for r in rects(p):
        for x, y in r:
            for z in (0.0, 4.0):
                q = Vector((x, y, z))
                pts = [q] if z == 0 or sdir.z < 0.05 else [q, q - sdir * (z / sdir.z)]
                for pt in pts:
                    u, v, d = world_to_camera_view(sc, cam, pt)
                    if d > 0 and -margin < u < 1 + margin and -margin < v < 1 + margin: return True
    return False
dock, reefer = build(visible)
off = 0

# ---- steerable front wheels: cut them out of each moving tractor (its own copy of the mesh)
import bmesh
def split_front_wheels(tr):
    if tr.get('gd_mesh0') and tr['gd_mesh0'] in bpy.data.meshes: tr.data = bpy.data.meshes[tr['gd_mesh0']]   # re-run: start from the full tractor
    else: tr['gd_mesh0'] = tr.data.name
    tr.data = tr.data.copy()
    bm = bmesh.new(); bm.from_mesh(tr.data); bm.faces.ensure_lookup_table()
    seen = set(); islands = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; isl = []; seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        islands.append(isl)
    out = []; dead_idx = set()
    for side in (1, -1):
        sel = []
        for isl in islands:
            vs = {v for f in isl for v in f.verts}
            xs = [v.co.x for v in vs]; ys = [v.co.y * side for v in vs]; zs = [v.co.z for v in vs]
            if 1.9 < min(xs) and max(xs) < 3.35 and 0.75 < min(ys) and max(ys) < 1.45 and min(zs) > -0.05 and max(zs) < 1.2:
                sel.append(isl)
        if not sel: continue
        big = max(sel, key=len); bv = {v for f in big for v in f.verts}      # the tyre: its centre is the wheel axis
        ax_x = (min(v.co.x for v in bv) + max(v.co.x for v in bv)) / 2; ax_z = (min(v.co.z for v in bv) + max(v.co.z for v in bv)) / 2
        rad = (max(v.co.z for v in bv) - min(v.co.z for v in bv)) / 2 + 0.04
        sel = [isl for isl in sel if all(math.hypot(v.co.x - ax_x, v.co.z - ax_z) <= rad for f in isl for v in f.verts)]
        vs = {v for isl in sel for f in isl for v in f.verts}
        c = Vector((ax_x, (min(v.co.y for v in vs) + max(v.co.y for v in vs)) / 2, ax_z))
        keep = {f.index for isl in sel for f in isl}
        wme = tr.data.copy(); wbm = bmesh.new(); wbm.from_mesh(wme); wbm.faces.ensure_lookup_table()
        bmesh.ops.delete(wbm, geom=[f for f in wbm.faces if f.index not in keep], context='FACES')
        bmesh.ops.delete(wbm, geom=[v for v in wbm.verts if not v.link_faces], context='VERTS')
        for v in wbm.verts: v.co -= c
        wbm.to_mesh(wme); wbm.free()
        w = bpy.data.objects.new(tr.name + ('_wheelL' if side > 0 else '_wheelR'), wme); w['gd_wheel'] = 1
        for col in tr.users_collection: col.objects.link(w)
        w.parent = tr; w.matrix_parent_inverse.identity(); w.location = c; w.rotation_mode = 'XYZ'
        w.color = tr.color
        for k in tr.keys():
            if k not in ('gd_role', 'gd_part'): w[k] = tr[k]
        out.append(w)
        dead_idx |= keep
    dead = [bm.faces[i] for i in dead_idx]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(tr.data); bm.free()
    return out
WD = split_front_wheels(DTR); WR = []
if RTR.get('gd_mesh0') and RTR['gd_mesh0'] in bpy.data.meshes: RTR.data = bpy.data.meshes[RTR['gd_mesh0']]   # parked reefer keeps its whole tractor
print('[grandar] steerable front wheels:', len(WD), '+', len(WR))

# ---- keyframes
def zof(o): return o.matrix_world.translation.z
ZD = (zof(DTR), zof(DTL)); ZR = (zof(RTR), zof(RTL))
for o in OURS:
    o.animation_data_clear(); o.rotation_mode = 'XYZ'; o.hide_render = False; o.hide_viewport = False
def key_truck(tr, tl, dc, wheels, p, z, f):
    tr.location = (p['x'], p['y'], z[0]); tr.rotation_euler = (0, 0, p['h'])
    tr.keyframe_insert('location', frame=f); tr.keyframe_insert('rotation_euler', frame=f)
    for o in [tl] + list(dc):
        o.location = (p['x'], p['y'], z[1]); o.rotation_euler = (0, 0, p['t'])
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    for w in wheels:
        w.rotation_euler = (0, -p['sp'], p['st']); w.keyframe_insert('rotation_euler', frame=f)
for f in range(1, P + 1):
    key_truck(DTR, DTL, DDC, WD, dock[f - 1], ZD, f)
    key_truck(RTR, RTL, RDC, WR, reefer[(f - 1 + off) % P], ZR, f)
for o in list(OURS) + WD + WR:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
print('[grandar] traffic ready: %d frames (%.0f s), removed %d other moving objects; saved' % (P, P / FPS, removed))
