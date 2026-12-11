# SCENE 3 (like the Emons port scene, WITHOUT the airport): a container port at the corner of the ground plane -
# a pier with a moored container ship, 5 ship-to-shore cranes moving containers, a second berth with a feeder ship,
# container yards with RTG cranes, a gate with customs, sheds, terminal trucks driving around. Plus the TRANSITION
# from scene 2: the camera rises above the warehouse, flies over green hills with a serpentine road (a GRANDAR truck
# on it) and comes down to the port.
#   Blender scene "GRANDAR 2-3" = the transition (starts exactly where scene 2 loops, ends where scene 3 starts)
#   Blender scene "GRANDAR 3"   = the port, seamless loop (2 x scene-1 length)
# Needs scene 2 (scene2.py) first. Run again = rebuilt. Without Blender (plain python) it only builds the geometry
# (used for an offline preview).
TRANS_S = 3.0            # seconds of the flight (fast, like a scroll)
RISE = 520.0             # how high the camera climbs in the middle of the flight (m)
DIST3 = 490.0            # scene-3 camera distance to the port (bigger = more of the port in the picture)
MORE_DOWN3 = 12.0        # degrees: the port camera looks this much more from above than the warehouse camera
PT_OFF = (115.0, 0.0)   # what the scene-3 camera looks at, from the coast corner (x along the coast, y out to sea +)
SEED = 7
import math, random
try:
    import bpy; from mathutils import Vector; IN_BLENDER = True
except ImportError:
    IN_BLENDER = False
rnd = random.Random(SEED)
S2N, S3N, STN = 'GRANDAR 2', 'GRANDAR 3', 'GRANDAR 2-3'
# ---------------------------------------------------------------- facts from the .blend (defaults = offline preview)
FPS, P1 = 25, 470
S2T = (272.0, 51.0, 4.0)            # scene-2 camera target
FH = (-0.752, 0.658)                # camera heading (horizontal unit vector)
PITCH = math.radians(40.5)          # camera looks down this much
HFOV = math.radians(48.0)
D2 = 115.0                          # scene-2 camera distance
GX0, GX1, GY0, GY1 = -900.0, 900.0, -700.0, 700.0     # the big ground plane of scene 1
if IN_BLENDER:
    s1 = bpy.data.scenes.get('Scene'); s2 = bpy.data.scenes.get(S2N)
    assert s2, 'run scene2.py first'
    FPS = s1.render.fps; P1 = s1.frame_end
    cam2 = s2.camera
    f3 = cam2.matrix_world.to_3x3() @ Vector((0, 0, -1))
    PITCH = math.asin(-f3.z); hl = math.hypot(f3.x, f3.y); FH = (f3.x / hl, f3.y / hl)
    HFOV = cam2.data.angle if cam2.data.sensor_fit == 'HORIZONTAL' else HFOV
    k_ = (4.0 - cam2.location.z) / f3.z
    S2T = tuple(cam2.location + f3 * k_); D2 = k_
    def base(o): return o.data.name.split('.')[0] if o.type == 'MESH' and o.data else ''
    g = next(o for o in bpy.data.objects if base(o) == 'mesh_0')
    ws = [g.matrix_world @ v.co for v in g.data.vertices]
    GX0, GX1 = min(p.x for p in ws), max(p.x for p in ws); GY0, GY1 = min(p.y for p in ws), max(p.y for p in ws)
LP = 2 * P1                          # port loop length (frames)
TL = LP / FPS
NT = int(round(TRANS_S * FPS))
PC = (GX0, GY1)                      # the port is laid out at this corner of the ground plane ...
def W(x, y): return (PC[0] + x, PC[1] + y)          # port-local -> layout coordinates
def R(p): return (GX0 + GX1 - p[0], GY0 + GY1 - p[1]) + tuple(p[2:])   # ... and then turned 180 deg to the opposite corner,
PT = (*R(W(*PT_OFF)), 0.0)                          # behind the scene-2 camera: the flight goes DOWN the screen, sea in front
ZP = 0.05                            # port slab top (just above the ground plane)
# ---------------------------------------------------------------- geometry collector (pure python)
class Geo:
    def __init__(s, name, mats, final=False):
        s.name = name; s.mats = mats; s.v = []; s.f = []; s.m = []; s.xf = None; s.final = final
        s.is_cont = False; s.is_truck = False; s.col = None
    def V(s, p):
        if s.xf: p = s.xf(p)
        s.v.append(tuple(p)); return len(s.v) - 1
    def F(s, idx, m): s.f.append(tuple(idx)); s.m.append(m)
    def box(s, x0, x1, y0, y1, z0, z1, m, top=True, bottom=False):
        i = [s.V((x1 if k & 1 else x0, y1 if k & 2 else y0, z1 if k & 4 else z0)) for k in range(8)]
        fs = [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        if top: fs.append((4, 5, 7, 6))
        if bottom: fs.append((0, 2, 3, 1))
        for q in fs: s.F([i[a] for a in q], m)
    def boxr(s, cx, cy, z0, sx, sy, sz, ang, m):
        c, n = math.cos(ang), math.sin(ang)
        i = []
        for k in range(8):
            lx = (sx if k & 1 else -sx) / 2; ly = (sy if k & 2 else -sy) / 2
            i.append(s.V((cx + lx * c - ly * n, cy + lx * n + ly * c, z0 + (sz if k & 4 else 0))))
        for q in [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 5, 7, 6)]: s.F([i[a] for a in q], m)
    def beam(s, p0, p1, w, h, m):
        d = [p1[k] - p0[k] for k in range(3)]; L = math.sqrt(sum(c * c for c in d)) or 1e-6; d = [c / L for c in d]
        ref = (0, 0, 1) if abs(d[2]) < 0.95 else (1, 0, 0)
        u = cross(ref, d); un = math.sqrt(sum(c * c for c in u)); u = [c / un for c in u]; v = cross(d, u)
        i = []
        for k in range(8):
            e = p1 if k & 1 else p0; a = (w if k & 2 else -w) / 2; b = (h if k & 4 else -h) / 2
            i.append(s.V(tuple(e[j] + u[j] * a + v[j] * b for j in range(3))))
        for q in [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 5, 7, 6), (0, 2, 3, 1)]: s.F([i[a] for a in q], m)
    def prism(s, pts, z0, z1, m, mside=None, bottom=False):
        n = len(pts); lo = [s.V((x, y, z0)) for x, y in pts]; hi = [s.V((x, y, z1)) for x, y in pts]
        s.F(hi, m)
        if bottom: s.F(lo[::-1], m)
        for k in range(n):
            a, b = k, (k + 1) % n; s.F((lo[a], lo[b], hi[b], hi[a]), m if mside is None else mside)
    def cyl(s, cx, cy, z0, z1, r0, r1, n, m, cap=True):
        lo = [s.V((cx + r0 * math.cos(2 * math.pi * k / n), cy + r0 * math.sin(2 * math.pi * k / n), z0)) for k in range(n)]
        if r1 > 0:
            hi = [s.V((cx + r1 * math.cos(2 * math.pi * k / n), cy + r1 * math.sin(2 * math.pi * k / n), z1)) for k in range(n)]
            for k in range(n): s.F((lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]), m)
            if cap: s.F(hi, m)
        else:
            t = s.V((cx, cy, z1))
            for k in range(n): s.F((lo[k], lo[(k + 1) % n], t), m)
    def wheel(s, cx, cy, cz, r, wd, m, n=10):     # cylinder along Y
        a = [s.V((cx + r * math.cos(2 * math.pi * k / n), cy - wd / 2, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        b = [s.V((cx + r * math.cos(2 * math.pi * k / n), cy + wd / 2, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        for k in range(n): s.F((a[(k + 1) % n], a[k], b[k], b[(k + 1) % n]), m)
        s.F(a[::-1], m); s.F(b, m)
    def blob(s, cx, cy, cz, rx, ry, rz, m, jit=0.12):   # low-poly icosahedron
        t = (1 + 5 ** 0.5) / 2
        P = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        nn = math.sqrt(1 + t * t)
        idx = [s.V((cx + rx * p[0] / nn * rnd.uniform(1 - jit, 1 + jit), cy + ry * p[1] / nn * rnd.uniform(1 - jit, 1 + jit),
                    cz + rz * p[2] / nn * rnd.uniform(1 - jit, 1 + jit))) for p in P]
        for a, b, c in ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
                        (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
                        (8, 6, 7), (9, 8, 1)):
            s.F((idx[a], idx[b], idx[c]), m)
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def sstep(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)
def rot2(ang):
    c, n = math.cos(ang), math.sin(ang); return lambda p: (p[0] * c - p[1] * n, p[0] * n + p[1] * c, p[2])
def xform(ox, oy, oz, ang):
    c, n = math.cos(ang), math.sin(ang)
    return lambda p: (ox + p[0] * c - p[1] * n, oy + p[0] * n + p[1] * c, oz + p[2])
OBJS = []          # (geo, anim) ; anim = None (static) or dict of per-frame channels
def add(geo, anim=None): OBJS.append((geo, anim)); return geo
# colours (name -> rgb, roughness, metallic)
MAT = {
    'grass1': ((0.20, 0.38, 0.13), 0.9, 0), 'grass2': ((0.27, 0.45, 0.17), 0.9, 0), 'rock': ((0.48, 0.47, 0.44), 0.85, 0),
    'tree1': ((0.09, 0.26, 0.09), 0.8, 0), 'tree2': ((0.15, 0.34, 0.12), 0.8, 0), 'trunk': ((0.25, 0.17, 0.1), 0.9, 0),
    'asphalt': ((0.1, 0.1, 0.105), 0.8, 0), 'line': ((0.85, 0.85, 0.82), 0.6, 0), 'yline': ((0.85, 0.65, 0.05), 0.6, 0),
    'concrete': ((0.62, 0.61, 0.58), 0.85, 0), 'quay': ((0.45, 0.44, 0.42), 0.9, 0), 'water': ((0.06, 0.24, 0.40), 0.08, 0),
    'crane': ((0.74, 0.75, 0.77), 0.45, 0.3), 'gold': ((0.78, 0.55, 0.12), 0.35, 0.6), 'dark': ((0.05, 0.05, 0.055), 0.5, 0.2),
    'steel': ((0.3, 0.31, 0.33), 0.4, 0.7), 'hull': ((0.08, 0.10, 0.14), 0.45, 0.2), 'hullred': ((0.35, 0.09, 0.06), 0.6, 0),
    'white': ((0.86, 0.86, 0.85), 0.5, 0), 'glass': ((0.08, 0.12, 0.16), 0.1, 0.3), 'roof': ((0.16, 0.17, 0.18), 0.7, 0),
    'wall': ((0.80, 0.79, 0.76), 0.8, 0), 'tyre': ((0.02, 0.02, 0.02), 0.85, 0), 'cab': ((0.22, 0.27, 0.27), 0.4, 0.3),
    'trailer': ((0.80, 0.58, 0.12), 0.45, 0.1), 'orange': ((0.95, 0.38, 0.05), 0.5, 0),
    'c_white': ((0.82, 0.82, 0.8), 0.6, 0.1), 'c_grey': ((0.55, 0.56, 0.57), 0.6, 0.1), 'c_gold': ((0.76, 0.54, 0.13), 0.5, 0.2),
    'c_dark': ((0.2, 0.22, 0.24), 0.6, 0.1), 'c_teal': ((0.16, 0.33, 0.36), 0.6, 0.1), 'c_rust': ((0.45, 0.2, 0.12), 0.6, 0.1),
    'c_blue': ((0.15, 0.24, 0.42), 0.6, 0.1),
}
CCOL = ['c_white'] * 4 + ['c_grey'] * 4 + ['c_gold'] * 3 + ['c_dark'] * 2 + ['c_teal', 'c_rust', 'c_blue']
CL, CW, CH = 12.19, 2.44, 2.59     # 40 ft container
# ---------------------------------------------------------------- the flight: path frame, hills, serpentine road
PD = (PT[0] - S2T[0], PT[1] - S2T[1]); PLEN = math.hypot(*PD); DIRV = (PD[0] / PLEN, PD[1] / PLEN); RGT = (DIRV[1], -DIRV[0])
def TW(t, w): return (S2T[0] + DIRV[0] * t + RGT[0] * w, S2T[1] + DIRV[1] * t + RGT[1] * w)
def tw_of(x, y):
    dx, dy = x - S2T[0], y - S2T[1]; return dx * DIRV[0] + dy * DIRV[1], dx * RGT[0] + dy * RGT[1]
_a, _b = R(W(0, -330)), R(W(430, 0))
PORT_RECT = ((min(_a[0], _b[0]), min(_a[1], _b[1])), (max(_a[0], _b[0]), max(_a[1], _b[1])))   # port land in the world
RIDGE = (200.0, 640.0)                       # hills between these path distances
def bump(u): return math.sin(math.pi * min(1, max(0, u))) ** 1.3
def hills(x, y):
    t, w = tw_of(x, y)
    h = 58.0 * bump((t - RIDGE[0]) / (RIDGE[1] - RIDGE[0])) * (0.7 + 0.3 * math.cos(w / 230.0))
    h += 34.0 * sstep(260, 650, abs(w)) * bump((t - RIDGE[0] + 150) / (RIDGE[1] - RIDGE[0] + 300))
    h += (9.0 * math.sin(t / 47 + 1.3) * math.sin(w / 61) + 6.0 * math.sin(t / 29 + w / 37) + 4.0 * math.sin(w / 19 - t / 33)) \
         * sstep(0, 25, h)
    ds = math.hypot(x - S2T[0], y - S2T[1])
    dp = math.hypot(max(PORT_RECT[0][0] - x, 0, x - PORT_RECT[1][0]), max(PORT_RECT[0][1] - y, 0, y - PORT_RECT[1][1]))
    dc = min(GX1 - x, y - GY0)
    return h * sstep(200, 300, ds) * sstep(15, 140, dp) * sstep(30, 160, dc)
def fillet(pts, r, step=2.5):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d1 = (b[0] - a[0], b[1] - a[1]); l1 = math.hypot(*d1); d1 = (d1[0] / l1, d1[1] / l1)
        d2 = (c[0] - b[0], c[1] - b[1]); l2 = math.hypot(*d2); d2 = (d2[0] / l2, d2[1] / l2)
        ang = math.acos(max(-1, min(1, d1[0] * d2[0] + d1[1] * d2[1])))
        if ang < 1e-3: out.append(b); continue
        tl = min(r * math.tan(ang / 2), 0.5 * l1, 0.5 * l2); rr = tl / math.tan(ang / 2)
        p1 = (b[0] - d1[0] * tl, b[1] - d1[1] * tl)
        sg = 1 if d1[0] * d2[1] - d1[1] * d2[0] > 0 else -1
        cen = (p1[0] - d1[1] * rr * sg, p1[1] + d1[0] * rr * sg)
        a0 = math.atan2(p1[1] - cen[1], p1[0] - cen[0]); k = max(2, int(ang * rr / step))
        for j in range(k + 1):
            aa = a0 + sg * ang * j / k; out.append((cen[0] + rr * math.cos(aa), cen[1] + rr * math.sin(aa)))
    out.append(pts[-1]); return out
def resample(pts, step):
    out = [pts[0]]; acc = 0.0; L = [0.0]
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]; d = math.hypot(b[0] - a[0], b[1] - a[1])
        while acc + d >= step:
            u = (step - acc) / d; a = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u); d = math.hypot(b[0] - a[0], b[1] - a[1])
            out.append(a); acc = 0.0
        acc += d
    if math.hypot(out[-1][0] - pts[-1][0], out[-1][1] - pts[-1][1]) > 0.3: out.append(pts[-1])
    return out
# road: from the street west of the warehouse, serpentine up over the ridge, serpentine down, into the port gate road
way = [(317.6, -25.0), (317.6, -80.0)]       # from the trucks' exit driveway (scene 1), southwards
legs_up = [245, 285, 325, 365]; legs_dn = [455, 495, 535]
WL, WR = -150.0, 90.0
way.append(TW(legs_up[0] - 40, 60.0))
side = 1
for t_ in legs_up:
    a, b = (WR, WL) if side > 0 else (WL, WR)
    way += [TW(t_, a), TW(t_, b)]; side = -side
way.append(TW(410, WR if side > 0 else WL))
for t_ in legs_dn:
    a, b = (WR, WL) if side > 0 else (WL, WR)
    way += [TW(t_, a), TW(t_, b)]; side = -side
way += [R(W(560, -232)), R(W(430, -232)), R(W(172, -232)), R(W(172, -60))]
ROAD = resample(fillet(way, 22.5), 2.0)
RZ = [hills(x, y) for x, y in ROAD]
K = 14                                      # smooth the road profile (+-28 m)
RZ = [sum(RZ[max(0, i - K):i + K + 1]) / len(RZ[max(0, i - K):i + K + 1]) for i in range(len(RZ))]
BUCK = {}
for i, (x, y) in enumerate(ROAD): BUCK.setdefault((int(x // 30), int(y // 30)), []).append(i)
def road_near(x, y):
    best, bi = 1e9, -1; cx, cy = int(x // 30), int(y // 30)
    for i in range(cx - 1, cx + 2):
        for j in range(cy - 1, cy + 2):
            for k in BUCK.get((i, j), ()):
                d = (ROAD[k][0] - x) ** 2 + (ROAD[k][1] - y) ** 2
                if d < best: best, bi = d, k
    return math.sqrt(best), bi
def terrain_z(x, y):
    h = hills(x, y); d, i = road_near(x, y)
    if i >= 0 and d < 28: h += (RZ[i] - 0.25 - h) * (1 - sstep(7, 28, d))
    return h
# ---- hills mesh (only the parts above the ground plane are kept)
geo = add(Geo('gd_s3_hills', ['grass1', 'grass2', 'rock'], final=True))
CELL = 15.0
TS = [150 + CELL * i for i in range(int((1000 - 150) / CELL) + 1)]
WS = [-780 + CELL * j for j in range(int(1560 / CELL) + 1)]
GRID = {}
for i, t_ in enumerate(TS):
    for j, w_ in enumerate(WS):
        x, y = TW(t_ + rnd.uniform(-4, 4), w_ + rnd.uniform(-4, 4)); GRID[i, j] = (x, y, terrain_z(x, y))
VID = {}
def gv(k):
    if k not in VID: VID[k] = geo.V(GRID[k])
    return VID[k]
for i in range(len(TS) - 1):
    for j in range(len(WS) - 1):
        q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        tris = [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (i + j) % 2 else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
        for tr in tris:
            P = [GRID[k] for k in tr]
            if max(p[2] for p in P) < 0.02: continue
            if not all(GX0 < p[0] < GX1 and GY0 < p[1] < GY1 for p in P): continue
            n = cross((P[1][0] - P[0][0], P[1][1] - P[0][1], P[1][2] - P[0][2]), (P[2][0] - P[0][0], P[2][1] - P[0][1], P[2][2] - P[0][2]))
            nz = abs(n[2]) / (math.sqrt(sum(c * c for c in n)) or 1)
            m = 2 if nz < 0.8 or min(p[2] for p in P) > 62 else (0 if rnd.random() < 0.6 else 1)
            ids = [gv(k) for k in tr]
            if n[2] < 0: ids = ids[::-1]
            geo.F(ids, m)
# ---- road strip
geo = add(Geo('gd_s3_road', ['asphalt', 'line'], final=True))
prev = None
for i, (x, y) in enumerate(ROAD):
    a = ROAD[max(0, i - 1)]; b = ROAD[min(len(ROAD) - 1, i + 1)]
    dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1; nx, ny = -dy / l, dx / l
    z = max(RZ[i], 0.0) + 0.07
    cur = [geo.V((x + nx * s_, y + ny * s_, z + (0.005 if abs(s_) < 3.6 else 0))) for s_ in (-4.2, -3.9, 3.9, 4.2)]
    if prev:
        for k, m in ((0, 1), (1, 0), (2, 1)): geo.F((prev[k], prev[k + 1], cur[k + 1], cur[k]), m)
    prev = cur
# ---- trees on the hills
geo = add(Geo('gd_s3_trees', ['tree1', 'tree2', 'trunk'], final=True))
ntree = 0
for _ in range(9000):
    if ntree >= 900: break
    t_, w_ = rnd.uniform(220, 950), rnd.uniform(-700, 700)
    x, y = TW(t_, w_)
    if not (GX0 < x < GX1 - 40 and GY0 + 40 < y < GY1): continue
    z = terrain_z(x, y)
    if z < 1.5 or z > 70: continue
    if road_near(x, y)[0] < 11: continue
    dz = max(abs(terrain_z(x + 4, y) - z), abs(terrain_z(x, y + 4) - z))
    if dz > 2.6: continue
    s_ = rnd.uniform(0.75, 1.3); m = rnd.randrange(2)
    if rnd.random() < 0.55:      # round tree
        geo.cyl(x, y, z - 0.5, z + 3.0 * s_, 0.35 * s_, 0.25 * s_, 5, 2)
        geo.blob(x, y, z + 6.0 * s_, 3.6 * s_, 3.6 * s_, 4.6 * s_, m, 0.15)
    else:                        # conifer
        geo.cyl(x, y, z - 0.5, z + 2.0 * s_, 0.35 * s_, 0.25 * s_, 5, 2)
        geo.cyl(x, y, z + 1.5 * s_, z + 9.5 * s_, 3.3 * s_, 0, 6, m)
        geo.cyl(x, y, z + 5.5 * s_, z + 13.0 * s_, 2.4 * s_, 0, 6, m)
    ntree += 1
# ---------------------------------------------------------------- water
geo = add(Geo('gd_s3_water', ['water']))
WZ = -1.6
WX0, WX1, WY0, WY1, WC = PC[0] - 900, PC[0] + 1104, PC[1] - 900, PC[1] + 900, 12.0
nx_, ny_ = int((WX1 - WX0) / WC), int((WY1 - WY0) / WC)
WV = {}
def wv(i, j):
    if (i, j) not in WV:
        x_, y_ = WX0 + i * WC, WY0 + j * WC
        e = 0 < i < nx_ and 0 < j < ny_ and abs(x_ - GX0) > 1 and abs(y_ - GY1) > 1     # coast vertices stay on the coast
        WV[i, j] = geo.V((x_, y_, WZ))
    return WV[i, j]
for i in range(nx_):
    for j in range(ny_):
        x0, y0 = WX0 + i * WC, WY0 + j * WC
        if x0 >= GX0 - 0.5 and y0 + WC <= GY1 + 0.5: continue    # land
        if (i + j) % 2: geo.F((wv(i, j), wv(i + 1, j), wv(i + 1, j + 1)), 0); geo.F((wv(i, j), wv(i + 1, j + 1), wv(i, j + 1)), 0)
        else: geo.F((wv(i, j), wv(i + 1, j), wv(i, j + 1)), 0); geo.F((wv(i + 1, j), wv(i + 1, j + 1), wv(i, j + 1)), 0)
B_ = 6000.0                                                       # far sea
for (a, b, c, d) in ((WX0 - B_, WX0, WY0 - B_, WY1 + B_), (WX0, GX0, WY0 - B_, WY0), (WX0, WX1 + B_, WY1, WY1 + B_),
                     (WX1, WX1 + B_, GY1, WY1)):
    geo.F((geo.V((a, c, WZ)), geo.V((b, c, WZ)), geo.V((b, d, WZ)), geo.V((a, d, WZ))), 0)
# ---------------------------------------------------------------- port: slab, quays, markings
geo = add(Geo('gd_s3_port', ['concrete', 'quay', 'asphalt', 'line', 'yline', 'steel', 'dark']))
CON, QUAY, ASP, LIN, YEL, STL, DRK = range(7)
def pl(pts): return [W(x, y) for x, y in pts]
geo.prism(pl([(0, -330), (430, -330), (430, 0), (0, 0)]), -3.0, ZP, CON, QUAY)
geo.prism(pl([(70, 0), (110, 0), (110, 232), (70, 232)]), -3.0, ZP, CON, QUAY)
geo.box(GX0 - 1.2, GX0, GY0, GY1 - 330, -3.0, 0.0, QUAY)                   # quay walls along the rest of the coast
geo.box(PC[0] + 430, GX1, GY1, GY1 + 1.2, -3.0, 0.0, QUAY)
def strip(x0, x1, y0, y1, m, z=ZP + 0.012):
    a, b = W(x0, y0), W(x1, y1); geo.box(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), ZP, z, m)
strip(430, 600, -240, -224, ASP)                                            # road into the port
strip(0, 430, -240, -224, ASP); strip(162, 184, -240, -36, ASP)
x = 2.0
while x < 428:
    strip(x, x + 5, -12.2, -11.8, LIN); x += 10                              # apron lane dashes
for xx in (14.0, 22.0):
    for yy in range(-320, -40, 10): strip(xx - 0.2, xx + 0.2, yy, yy + 5, LIN)
for yy in (-2.0, -26.0): strip(0, 430, yy - 0.35, yy + 0.35, STL, ZP + 0.03)  # crane rails on the quay
for xx in (84.0, 108.0): strip(xx - 0.35, xx + 0.35, -24, 231, STL, ZP + 0.03)  # crane rails on the pier
for yy in (-56.0, -158.0): strip(36, 410, yy - 0.15, yy + 0.15, YEL)
strip(36, 36.3, -158, -56, YEL); strip(409.7, 410, -158, -56, YEL)
for k in range(28):                                                         # bollards
    xx = 6 + k * 15.5
    if xx < 428 and not 66 < xx < 114: geo.cyl(*W(xx, -0.9), ZP, ZP + 0.7, 0.3, 0.3, 6, DRK)
for k in range(15): geo.cyl(*W(109.1, 6 + k * 15.5), ZP, ZP + 0.7, 0.3, 0.3, 6, DRK); geo.cyl(*W(70.9, 6 + k * 15.5), ZP, ZP + 0.7, 0.3, 0.3, 6, DRK)
for k in range(20): geo.cyl(*W(0.9, -14 - k * 15.5), ZP, ZP + 0.7, 0.3, 0.3, 6, DRK)
# ---------------------------------------------------------------- containers: yard blocks, pier buffer
geo = add(Geo('gd_s3_boxes', CCOL[:0] + ['c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal', 'c_rust', 'c_blue', 'dark']))
geo.is_cont = True
CI = {n: i for i, n in enumerate(['c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal', 'c_rust', 'c_blue'])}
CPL = []   # every standing container: position of its bottom centre, heading of its long side, colour (for the scene-1 model)
def container(g, cx, cy, z, along_x, col=None, xf=None):
    cn = col or rnd.choice(CCOL); col = CI[cn]
    CPL.append({'p': (cx, cy, z), 'a': 0.0 if along_x else math.pi / 2, 'c': cn, 'final': False})
    hx, hy = (CL / 2, CW / 2) if along_x else (CW / 2, CL / 2)
    g.box(cx - hx, cx + hx, cy - hy, cy + hy, z, z + CH - 0.02, col)
    g.box(cx - hx + 0.15, cx + hx - 0.15, cy - hy - 0.01, cy + hy + 0.01, z + 0.12, z + CH - 0.14, col)   # side panels (shadow line)
def block(x0, y0, nb, nr, maxt, along_x=True, fill=0.9):
    for b in range(nb):
        for r_ in range(nr):
            if rnd.random() > fill: continue
            tiers = rnd.choice([1, 2, 2, 3, 3, 3, 4][:maxt + 3])
            tiers = min(tiers, maxt)
            for t_ in range(tiers):
                cx, cy = (x0 + b * 13.0 + CL / 2, y0 - r_ * 2.75 - CW / 2) if along_x else (x0 + r_ * 2.75 + CW / 2, y0 + b * 13.0 + CL / 2)
                container(geo, *W(cx, cy), ZP + t_ * CH, along_x)
for (bx, by, nb) in ((40, -62, 8), (40, -96, 8), (40, -130, 8), (190, -62, 16), (190, -96, 16), (190, -130, 16)):
    block(bx, by, nb, 7, 4)
block(75.5, 12, 16, 2, 2, along_x=False, fill=0.55)                          # buffer rows on the pier (crane backreach side)
# ---------------------------------------------------------------- buildings: gate + customs, sheds, office, light masts
geo = add(Geo('gd_s3_build', ['wall', 'roof', 'gold', 'glass', 'dark', 'white', 'crane']))
WAL, ROF, GLD, GLS, DK, WHT, GRY = range(7)
def bld(x0, x1, y0, y1, h, wm=WAL):
    a, b = W(x0, y0), W(x1, y1)
    geo.box(a[0], b[0], a[1], b[1], ZP, ZP + h, wm); geo.box(a[0] - 0.3, b[0] + 0.3, a[1] - 0.3, b[1] + 0.3, ZP + h, ZP + h + 0.5, ROF)
    return a, b
a, b = W(156, -206), W(190, -196)                                           # gate canopy over 4 lanes
geo.box(a[0], b[0], a[1], b[1], ZP + 6.5, ZP + 7.6, GLD)
geo.box(a[0] + 0.3, b[0] - 0.3, a[1] + 0.3, b[1] - 0.3, ZP + 7.6, ZP + 7.8, ROF)
for xx in (157, 172, 189):
    geo.box(W(xx - 0.3, 0)[0], W(xx + 0.3, 0)[0], a[1] + 4.6, a[1] + 5.4, ZP, ZP + 6.5, GRY)
for xx in (170.4, 173.6):
    p = W(xx, -203); geo.box(p[0] - 0.8, p[0] + 0.8, p[1] - 1.4, p[1] + 1.4, ZP, ZP + 2.6, WHT)
    geo.box(p[0] - 0.9, p[0] + 0.9, p[1] - 1.5, p[1] + 1.5, ZP + 2.6, ZP + 2.8, GLD)
bld(194, 222, -214, -192, 5.0); a, b = W(194, -214), W(222, -192)
geo.box(a[0] - 0.05, b[0] + 0.05, a[1] - 0.05, b[1] + 0.05, ZP + 2.0, ZP + 3.4, GLS)        # customs office windows
geo.box(a[0] - 0.06, b[0] + 0.06, a[1] - 0.06, b[1] + 0.06, ZP + 4.2, ZP + 4.6, GLD)
for (x0, x1, y0, y1) in ((222, 322, -320, -258), (338, 424, -320, -258)):
    bld(x0, x1, y0, y1, 13.0)
    a, b = W(x0, y0), W(x1, y1)
    for k in range(int((x1 - x0 - 6) // 7)):                               # dock doors facing the yard
        xx = a[0] + 4 + k * 7; geo.box(xx, xx + 4.2, b[1] - 0.05, b[1] + 0.06, ZP, ZP + 4.6, DK)
    geo.box(a[0] - 0.05, b[0] + 0.05, a[1] - 0.05, b[1] + 0.05, ZP + 11.6, ZP + 12.4, GLD)     # gold band
    for k in range(int((x1 - x0) // 10)):                                  # roof lights
        xx = a[0] + 5 + k * 10; geo.box(xx, xx + 1.6, a[1] + 6, b[1] - 6, ZP + 13.5, ZP + 14.0, WHT)
a, b = bld(60, 110, -320, -280, 16.0)                                     # terminal office
for k in range(4):
    geo.box(a[0] - 0.05, b[0] + 0.05, a[1] - 0.05, b[1] + 0.05, ZP + 1.2 + k * 3.8, ZP + 3.6 + k * 3.8, GLS)
geo.box(a[0] - 0.07, b[0] + 0.07, a[1] - 0.07, b[1] + 0.07, ZP + 15.0, ZP + 16.0, GLD)
for (mx, my) in ((36, -54), (410, -54), (36, -160), (410, -160), (150, -54), (300, -54), (90, 95), (90, 200)):
    p = W(mx, my); geo.cyl(p[0], p[1], ZP, ZP + 32, 0.45, 0.25, 6, GRY)
    geo.box(p[0] - 1.6, p[0] + 1.6, p[1] - 0.8, p[1] + 0.8, ZP + 32, ZP + 33.2, DK)
# ---------------------------------------------------------------- ships
SHIP_GLB_URL = 'https://raw.githubusercontent.com/RomanMokeychuk/grandar-site/main/video/models/ship1.glb'
def load_glb(L, deck_top):
    """generated container ship (Hunyuan3D, glTF y-up, bow +z) -> ship-local (X from stern, Y beam, Z up), length L"""
    import struct, os, json as _j
    try:
        if IN_BLENDER:
            import subprocess
            p = os.path.expanduser('~/Downloads/g_ship1.glb')
            subprocess.run(['curl', '-L', '-s', '-o', p, SHIP_GLB_URL], check=True)
        else:
            p = '/home/claude/grandar-site/video/models/ship1.glb'
        b = open(p, 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]; J = _j.loads(b[20:20 + n]); b0 = 20 + n + 8
        pr = J['meshes'][0]['primitives'][0]
        def acc(i):
            a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = b0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
            fmt = {5126: 'f', 5125: 'I', 5123: 'H'}[a['componentType']]; k = {'VEC3': 3, 'SCALAR': 1}[a['type']]
            vals = struct.unpack_from('<%d%s' % (a['count'] * k, fmt), b, o)
            return [vals[i:i + k] for i in range(0, len(vals), k)] if k > 1 else list(vals)
        P = acc(pr['attributes']['POSITION']); I = acc(pr['indices'])
    except Exception as e:
        print('[grandar] ship model not loaded (%s) - using the simple ship' % e); return None
    zs = [q[2] for q in P]; z0, z1 = min(zs), max(zs); sc = L / (z1 - z0)
    xs = [q[0] for q in P]; xc = (min(xs) + max(xs)) / 2
    mid = [q[1] for q in P if abs(q[2] - (z0 + z1) / 2) < 0.2 * (z1 - z0)]; ytop = max(mid)          # deck level
    V = [((q[2] - z0) * sc, (q[0] - xc) * sc, (q[1] - ytop) * sc + deck_top) for q in P]
    F = [tuple(I[i:i + 3]) for i in range(0, len(I), 3)]
    sup = max([v[0] for v in V if v[2] > deck_top + 2.5 and v[0] < L / 2] or [12.0])
    B = (max(xs) - min(xs)) * sc
    return V, F, sup, B
SHIPC = {}
BAY0 = 24.0                       # first container bay starts here (m from the stern), after the superstructure
def ship(name, L, B, deck, bow_dir, ox, oy, sup_at_stern=True, tiers=(2, 6), skip=(), model=None):
    g = add(Geo(name, ['hull', 'hullred', 'white', 'glass', 'dark', 'gold', 'steel', 'c_white', 'c_grey', 'c_gold', 'c_dark',
                       'c_teal', 'c_rust', 'c_blue', 'orange', 'crane']))
    HUL, RED, WH, GL, DKk, GD, ST = range(7); ORG, LGR = 14, 15
    g.xf = xform(ox, oy, 0, bow_dir)
    def outline(sc, bowl, n=10):     # deck plan: rounded transom at the stern, long fine bow
        hb = B / 2 * sc
        pts = [(0.0, -hb * 0.86), (0.6, -hb * 0.96), (2.0, -hb), (L - bowl, -hb)]
        for k in range(1, n):
            u = k / n; pts.append((L - bowl + bowl * u, -hb * (1 - u ** 2.2) ** 0.75))
        pts.append((L, 0.0))
        return pts + [(x, -y) for x, y in pts[-2:0:-1]] + [(0.0, hb * 0.86)]
    secs = [(deck + 1.3, outline(1.0, 0.18 * L)), (deck, outline(1.0, 0.18 * L)), (deck - 1.2, outline(1.0, 0.18 * L)),
            (deck - 1.9, outline(0.998, 0.18 * L)), (WZ + 0.35, outline(0.985, 0.17 * L)), (WZ - 0.2, outline(0.98, 0.17 * L)),
            (-9.5, outline(0.86, 0.24 * L))]
    mats = [HUL, HUL, GD, HUL, HUL, RED]      # bulwark, top band, gold stripe, hull side, boot top, bottom
    ids = [[g.V((x, y, z)) for x, y in pts] for z, pts in secs]
    n = len(ids[0])
    g.F(ids[1], ST); g.F(ids[-1][::-1], HUL)
    for s_ in range(len(secs) - 1):
        for k in range(n):
            g.F((ids[s_ + 1][k], ids[s_ + 1][(k + 1) % n], ids[s_][(k + 1) % n], ids[s_][k]), mats[s_])
    inner = [g.V((x, y, deck + 1.3)) for x, y in outline(0.985, 0.18 * L)]          # bulwark has thickness
    inl = [g.V((x, y, deck)) for x, y in outline(0.985, 0.18 * L)]
    for k in range(n):
        g.F((ids[0][k], ids[0][(k + 1) % n], inner[(k + 1) % n], inner[k]), HUL)
        g.F((inl[k], inl[(k + 1) % n], inner[(k + 1) % n], inner[k]), HUL)
    # ---- superstructure (accommodation + bridge) at the stern
    s0, sl, W_ = 7.0, 14.0, B * 0.74
    LV, LH = 6, 2.75
    for k in range(LV):
        z0 = deck + k * LH; sh = 0.0 if k < 2 else 0.6
        g.box(s0 + sh, s0 + sl, -W_ / 2, W_ / 2, z0, z0 + LH, WH)
        g.box(s0 + sh - 0.25, s0 + sl + 0.35, -W_ / 2 - 0.35, W_ / 2 + 0.35, z0 + LH - 0.16, z0 + LH, WH)       # deck edge
        if k > 0:
            g.box(s0 + sl - 0.04, s0 + sl + 0.06, -W_ / 2 + 0.6, W_ / 2 - 0.6, z0 + 0.95, z0 + 2.05, GL)          # front windows
            for sd in (-1, 1):
                yy = sd * (W_ / 2 + 0.03)
                g.box(s0 + sh + 0.8, s0 + sl - 0.6, min(yy, yy + sd * 0.06), max(yy, yy + sd * 0.06), z0 + 0.95, z0 + 2.05, GL)
    zb = deck + LV * LH
    g.box(s0 + 4.0, s0 + sl + 0.6, -B / 2 - 1.2, B / 2 + 1.2, zb, zb + 3.0, WH)          # bridge with wings
    g.box(s0 + sl + 0.55, s0 + sl + 0.68, -B / 2 - 1.0, B / 2 + 1.0, zb + 0.9, zb + 2.5, GL)
    for sd in (-1, 1):
        g.box(s0 + 4.6, s0 + sl + 0.2, min(sd * (B / 2 + 1.22), sd * (B / 2 + 1.3)), max(sd * (B / 2 + 1.22), sd * (B / 2 + 1.3)),
              zb + 0.9, zb + 2.5, GL)
    g.box(s0 + 3.7, s0 + sl + 0.9, -B / 2 - 1.5, B / 2 + 1.5, zb + 3.0, zb + 3.3, WH)     # bridge roof
    g.box(s0 + 9.0, s0 + 9.3, -0.15, 0.15, zb + 3.3, zb + 11.0, LGR)                   # radar mast
    g.box(s0 + 8.9, s0 + 9.4, -3.2, 3.2, zb + 8.4, zb + 8.7, LGR)
    g.box(s0 + 8.7, s0 + 9.6, -1.6, -0.4, zb + 6.0, zb + 6.3, DKk); g.box(s0 + 8.7, s0 + 9.6, 0.6, 2.2, zb + 7.0, zb + 7.25, DKk)
    g.box(s0 - 5.5, s0 - 0.6, -2.8, 2.8, deck, zb + 2.0, WH)                            # funnel: white, gold band, black top
    g.box(s0 - 5.55, s0 - 0.55, -2.85, 2.85, zb + 2.0, zb + 5.2, GD)
    g.box(s0 - 5.55, s0 - 0.55, -2.85, 2.85, zb + 5.2, zb + 6.2, DKk)
    for sd in (-1, 1):                                                                   # lifeboats on davits
        cy_ = sd * (W_ / 2 + 1.5)
        g.blob(s0 + 6.5, cy_, deck + 2 * LH + 1.2, 4.2, 1.3, 1.0, ORG, 0.03)
        for xx in (s0 + 4.3, s0 + 8.7): g.box(xx - 0.15, xx + 0.15, min(cy_, sd * W_ / 2), max(cy_, sd * W_ / 2), deck + 2 * LH + 1.9, deck + 2 * LH + 2.2, LGR)
    for xx, yy in ((2.5, -B * 0.3), (2.5, B * 0.3), (L - 9, -B * 0.18), (L - 9, B * 0.18), (L - 14, 0)):   # mooring winches
        g.box(xx - 1.1, xx + 1.1, yy - 1.4, yy + 1.4, deck, deck + 1.3, GD if xx > L / 2 else LGR)
    g.box(L - 3.5, L - 3.3, -0.12, 0.12, deck + 1.3, deck + 9.0, LGR)                  # foremast
    for sd in (-1, 1):                                                                   # breakwater (V)
        g.beam((L * 0.85, 0.0, deck + 1.6), (L * 0.83, sd * B * 0.45, deck + 1.6), 0.25, 3.2, LGR)
    # ---- containers: hatch covers, lashing bridges, stacks
    rows = int((B - 1.5) // 2.5); y0 = -(rows * 2.5) / 2 + 1.25
    cg = add(Geo(name + '_boxes', ['c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal', 'c_rust', 'c_blue'])); cg.is_cont = True
    SHIPC[name] = {'c': g.xf((L / 2, 0.0, 0.0)), 'h': bow_dir, 'final': False}
    cg.xf = g.xf
    bays = []; x = BAY0
    while x + CL < L * 0.82:
        bays.append(x + CL / 2); x += CL + 0.9
    for bi, bx in enumerate(bays):
        g.box(bx - CL / 2 - 0.25, bx + CL / 2 + 0.25, y0 - 1.35, y0 + rows * 2.5 - 1.15, deck, deck + 0.5, ST)
        for edge in (-1, 1):                                                             # lashing bridge between bays
            xe = bx + edge * (CL / 2 + 0.45)
            for r_ in range(0, rows + 1, 2):
                yy = y0 - 1.25 + r_ * 2.5
                g.box(xe - 0.1, xe + 0.1, yy - 0.1, yy + 0.1, deck + 0.5, deck + 0.5 + 2 * CH, LGR)
            for lv in (1, 2):
                g.box(xe - 0.35, xe + 0.35, y0 - 1.35, y0 + rows * 2.5 - 1.15, deck + 0.5 + lv * CH - 0.1, deck + 0.5 + lv * CH, LGR)
        for r_ in range(rows):
            cy = y0 + r_ * 2.5
            tmax = rnd.randint(*tiers)
            if (bi, r_) in skip: tmax = skip[(bi, r_)]
            for t_ in range(tmax):
                c = rnd.choice(CCOL); ci = ['c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal', 'c_rust', 'c_blue'].index(c)
                z = deck + 0.5 + t_ * CH
                cg.box(bx - CL / 2, bx + CL / 2, cy - CW / 2 + 0.03, cy + CW / 2 - 0.03, z, z + CH - 0.03, ci)
                CPL.append({'p': g.xf((bx, cy, z)), 'a': bow_dir, 'c': c, 'final': False, 'ship': name})
    g.xf = None; cg.xf = None
    return bays, y0, rows
# ship 1 at the pier (bow out to sea = +y), ship 2 at the quay (bow -x)
DECK1, DECK2 = 7.0, 6.0
SHIP1 = dict(L=172.0, B=28.0, ox=W(127, 36)[0], oy=W(127, 36)[1], dir=math.pi / 2)
SHIP2 = dict(L=138.0, B=22.0, ox=W(296, 18)[0], oy=W(296, 18)[1], dir=math.pi)
MODEL1 = None                     # the generated ship looked rough up close: both ships are built here
if MODEL1: SHIP1['B'] = MODEL1[3]
_nb = int((172.0 * 0.82 - BAY0 - CL) // (CL + 0.9)) + 1   # bays on ship 1
CR1 = [(1, 4), (_nb // 2, 6), (_nb - 2, 3)]   # pier cranes: (bay index, row index) they work on
_nb2 = int((138.0 * 0.82 - BAY0 - CL) // (CL + 0.9)) + 1
CR2 = [(1, 3), (_nb2 - 2, 5)]
rnd_state = rnd.getstate()
skip1 = {(b, r): 3 for b, r in CR1}; skip2 = {(b, r): 2 for b, r in CR2}
bays1, y01, rows1 = ship('gd_s3_ship1', SHIP1['L'], SHIP1['B'], DECK1, SHIP1['dir'], SHIP1['ox'], SHIP1['oy'], True, (2, 6), skip1, MODEL1)
bays2, y02, rows2 = ship('gd_s3_ship2', SHIP2['L'], SHIP2['B'], DECK2, SHIP2['dir'], SHIP2['ox'], SHIP2['oy'], True, (1, 4), skip2)
def ship_pt(sh, bx, cy):
    f = xform(sh['ox'], sh['oy'], 0, sh['dir']); return f((bx, cy, 0))[:2]
# ---------------------------------------------------------------- ship-to-shore cranes (static frame + moving parts)
G_, HB = 24.0, 40.0
def anim_keys(fn):            # fn(time_in_loop) -> value ; returns LP+1 values (last = first)
    vals = [fn((f % LP) / FPS) for f in range(LP)]
    return vals + [vals[0]]
CRANES = []
def sts(name, lx, ly, ang, out, br, slot_x, slot_z, quay_x, phase):
    # crane local: X = towards the water (boom), Y = along the rails, origin = land rail; (lx, ly) = world of origin
    g = add(Geo(name, ['crane', 'gold', 'dark', 'steel']))
    CRN, GLD_, DK_, ST_ = range(4)
    g.xf = xform(lx, ly, ZP, ang)
    for X in (0.0, G_):
        for Y in (-8.0, 8.0):
            g.box(X - 0.8, X + 0.8, Y - 0.8, Y + 0.8, 1.0, HB, CRN)
            g.box(X - 2.0, X + 2.0, Y - 1.4, Y + 1.4, 0.0, 1.2, DK_)
        g.box(X - 0.9, X + 0.9, -8.8, 8.8, 13.0, 15.0, CRN); g.box(X - 0.9, X + 0.9, -8.8, 8.8, HB - 2.0, HB, CRN)
    for Y in (-8.0, 8.0):
        g.box(-0.8, G_ + 0.8, Y - 0.7, Y + 0.7, 13.5, 14.8, CRN)
        g.beam((0.0, Y, 15.0), (G_, Y, HB - 2.0), 0.5, 0.5, CRN)
    for Y in (-4.6, 4.6):
        g.box(-br, out, Y - 0.6, Y + 0.6, HB, HB + 2.2, CRN)
    for X in [(-br + k * (out + br) / 9) for k in range(10)]:
        g.box(X - 0.3, X + 0.3, -4.6, 4.6, HB + 1.6, HB + 2.2, CRN)
    apx = G_ * 0.55
    for Y in (-4.0, 4.0):
        g.beam((0.0, Y * 2, HB), (apx, Y, HB + 22), 0.9, 0.9, CRN); g.beam((G_, Y * 2, HB), (apx, Y, HB + 22), 0.9, 0.9, CRN)
        g.beam((apx, Y, HB + 22), (out - 6, Y * 1.15, HB + 2.2), 0.35, 0.35, DK_)
        g.beam((apx, Y, HB + 22), (-br + 3, Y * 1.15, HB + 2.2), 0.35, 0.35, DK_)
    g.box(apx - 1, apx + 1, -4.8, 4.8, HB + 21, HB + 23, CRN)
    g.box(-br, -br + 10, -5.2, 5.2, HB + 2.2, HB + 6.2, GLD_)                 # machinery house
    g.box(-br + 0.5, -br + 9.5, -5.3, 5.3, HB + 6.2, HB + 6.5, DK_)
    g.xf = None
    # moving parts
    tr = add(Geo(name + '_trolley', ['steel', 'dark']));  tr.box(-2.6, 2.6, -5.6, 5.6, 0.0, 1.8, 0); tr.box(-1.2, 1.2, -1.5, 1.5, -3.4, 0.0, 1)
    sp = add(Geo(name + '_spreader', ['gold', 'dark']));  sp.box(-1.3, 1.3, -6.15, 6.15, 0.0, 0.45, 0); sp.box(-0.5, 0.5, -1.0, 1.0, 0.45, 1.2, 1)
    cb = add(Geo(name + '_cables', ['dark']))
    for X in (-0.9, 0.9):
        for Y in (-4.0, 4.0): cb.box(X - 0.04, X + 0.04, Y - 0.04, Y + 0.04, -1.0, 0.0, 0)
    ct = add(Geo(name + '_box', ['c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal', 'c_rust', 'c_blue']))
    ci_ = rnd.randrange(7); ct.box(-CW / 2, CW / 2, -CL / 2, CL / 2, 0.0, CH - 0.02, ci_); ct.is_cont = True
    ct.col = ct.mats[ci_]
    ZUP = HB - 7.0
    ops = [('move', slot_x), ('lift', slot_z + CH), ('att', 1), ('lift', ZUP), ('move', quay_x), ('lift', ZP + CH), ('att', 0),
           ('lift', ZUP), ('wait',), ('lift', ZP + CH), ('att', 1), ('lift', ZUP), ('move', slot_x), ('lift', slot_z + CH),
           ('att', 0), ('lift', ZUP), ('wait',)]
    st = {'x': slot_x, 'z': ZUP}; plan = []
    for op in ops:
        a = dict(st)
        if op[0] == 'move': d = 1.2 + abs(op[1] - st['x']) / 9.0; st['x'] = op[1]
        elif op[0] == 'lift': d = 0.8 + abs(op[1] - st['z']) / 7.0; st['z'] = op[1]
        else: d = 0.0
        plan.append([d, a, dict(st), op])
    busy = sum(p[0] for p in plan); k_ = min(1.0, TL * 0.86 / busy)
    for p in plan: p[0] *= k_
    sp_ = TL - sum(p[0] for p in plan)
    for p in plan:
        if p[3][0] == 'wait': p[0] = sp_ / 2
    keys = []; t = 0.0; att = 0; where = 'ship'
    for d, a, b, op in plan:
        if op[0] == 'att':
            att = op[1]
            if not att: where = 'quay' if abs(a['x'] - quay_x) < 1 else 'ship'
        keys.append((t, t + d, a, b, att, where)); t += d
    def pose(tt):
        tt = (tt + phase * TL) % TL
        for t0, t1, a, b, att, where in keys:
            if tt < t1 or t1 >= keys[-1][1] - 1e-9:
                u = min(1.0, max(0.0, (tt - t0) / max(1e-6, t1 - t0))); u = u * u * (3 - 2 * u)
                return a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u, att, where
        return keys[-1][3]['x'], keys[-1][3]['z'], 0, 'ship'
    f = xform(lx, ly, 0, ang)
    def wpos(X, z): p = f((X, 0, z)); return p
    tr_k, sp_k, cb_k, ct_k = [], [], [], []
    for fr in range(LP):
        X, z, att, where = pose(fr / FPS)
        tr_k.append(wpos(X, ZP + HB + 2.2)); sp_k.append(wpos(X, ZP + z)); cb_k.append(HB + 2.2 - z - 3.4 - 1.2)
        if att: ct_k.append(wpos(X, ZP + z - CH))
        else: ct_k.append(wpos(quay_x, ZP) if where == 'quay' else wpos(slot_x, ZP + slot_z))
    for k_list in (tr_k, sp_k, ct_k): k_list.append(k_list[0])
    cb_k.append(cb_k[0])
    OBJS[-4] = (tr, {'loc': tr_k, 'rot': ang})
    OBJS[-3] = (sp, {'loc': sp_k, 'rot': ang})
    OBJS[-2] = (cb, {'loc': [(p[0], p[1], ZP + HB + 2.2 - 3.4) for p in tr_k], 'rot': ang, 'sz': cb_k})
    OBJS[-1] = (ct, {'loc': ct_k, 'rot': ang})
    CRANES.append(name)
# pier cranes: origin on the land rail x=84, boom towards +x (over ship 1); slots = ship rows
for n_, (bi, ri) in enumerate(CR1):
    sx, sy = ship_pt(SHIP1, bays1[bi], y01 + ri * 2.5)          # world position of the stack
    lx, ly = W(84, 0)[0], sy
    sts('gd_s3_sts%d' % (n_ + 1), lx, ly, 0.0, 66.0, 16.0, sx - lx, ZP + DECK1 + 0.5 + skip1[(bi, ri)] * CH - ZP, -12.0,
        [0.0, 0.33, 0.66][n_])
for n_, (bi, ri) in enumerate(CR2):
    sx, sy = ship_pt(SHIP2, bays2[bi], y02 + ri * 2.5)
    lx, ly = sx, W(0, -26)[1]
    sts('gd_s3_sts%d' % (n_ + 4), lx, ly, math.pi / 2, 68.0, 14.0, sy - ly, ZP + DECK2 + 0.5 + skip2[(bi, ri)] * CH - ZP, -6.0,
        [0.15, 0.55][n_])
# ---------------------------------------------------------------- RTG cranes over the yard blocks (slow back and forth)
for n_, (bx, by, nb, ph) in enumerate(((40, -62, 8, 0.1), (190, -96, 16, 0.6), (190, -62, 16, 0.35))):
    g = add(Geo('gd_s3_rtg%d' % (n_ + 1), ['gold', 'dark', 'crane']))
    yc = by - 7 * 2.75 / 2
    for Xo in (-3.5, 3.5):
        for Yo in (-12.5, 12.5):
            g.box(Xo - 0.5, Xo + 0.5, Yo - 0.5, Yo + 0.5, 0.0, 15.5, 0); g.wheel(Xo, Yo, 0.6, 0.6, 0.6, 1)
        g.box(Xo - 0.7, Xo + 0.7, -13.2, 13.2, 15.5, 17.2, 0)
    g.box(-1.6, 1.6, 6.0, 9.0, 13.5, 15.4, 1)
    x0, x1 = W(bx + 8, 0)[0], W(bx + nb * 13.0 - 8, 0)[0]; yw = W(0, yc)[1]
    vals = anim_keys(lambda t, x0=x0, x1=x1, ph=ph: (x0 + (x1 - x0) * (1 - math.cos(2 * math.pi * (t / TL + ph))) / 2, yw, ZP))
    OBJS[-1] = (g, {'loc': vals, 'rot': 0.0})
# ---------------------------------------------------------------- turn the port (not hills/road) 180 deg to its corner
def turn_port():
    for sh in SHIPC.values():
        if not sh['final']: sh['final'] = True; sh['c'] = R(sh['c']); sh['h'] += math.pi
    for c in CPL:
        if not c['final']: c['final'] = True; c['p'] = R(c['p']); c['a'] += math.pi
    for g, an in OBJS:
        if g.final: continue
        g.final = True; g.v = [R(v) for v in g.v]
        if an:
            an['loc'] = [R(p) for p in an['loc']]
            if 'rot' in an: an['rot'] += math.pi
            if 'rotz' in an: an['rotz'] = [r_ + math.pi for r_ in an['rotz']]
            if 'trl' in an: an['trl'] = [r_ + math.pi for r_ in an['trl']]
turn_port()
# ---------------------------------------------------------------- cameras
PITCH3 = PITCH + math.radians(MORE_DOWN3)
def cam_at(tx, ty, tz, d, pitch=None):
    pitch = PITCH3 if pitch is None else pitch
    fx, fy, fz = FH[0] * math.cos(pitch), FH[1] * math.cos(pitch), -math.sin(pitch)
    return (tx - fx * d, ty - fy * d, tz - fz * d)
CAM3 = cam_at(PT[0], PT[1], 0.0, DIST3)
def ss5(u): return u * u * (3 - 2 * u)
TRANS_CAM = []; TRANS_PITCH = []
for fr in range(NT):
    e = ss5(fr / (NT - 1))
    tx = S2T[0] + (PT[0] - S2T[0]) * e; ty = S2T[1] + (PT[1] - S2T[1]) * e; tz = S2T[2] * (1 - e)
    d = D2 + (DIST3 - D2) * e + RISE * math.sin(math.pi * e) ** 1.2
    pe = PITCH + (PITCH3 - PITCH) * e; TRANS_PITCH.append(pe)
    TRANS_CAM.append(cam_at(tx, ty, tz, d, pe))
def footprint(C, margin, pitch=None):
    pitch = PITCH3 if pitch is None else pitch
    fx, fy, fz = FH[0] * math.cos(pitch), FH[1] * math.cos(pitch), -math.sin(pitch)
    f = (fx, fy, fz); r = cross(f, (0, 0, 1)); rn = math.sqrt(sum(c * c for c in r)); r = tuple(c / rn for c in r); u = cross(r, f)
    th = math.tan(HFOV / 2); q = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        d = [f[k] + r[k] * a * th + u[k] * b * th * 9 / 16 for k in range(3)]; t = -C[2] / d[2]
        q.append((C[0] + d[0] * t, C[1] + d[1] * t))
    def inside(p):
        dmin = 1e9; ins = True
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]; ex, ey = b[0] - a[0], b[1] - a[1]
            if ex * (p[1] - a[1]) - ey * (p[0] - a[0]) < 0: ins = False
            L2 = ex * ex + ey * ey; t = max(0, min(1, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / L2))
            dmin = min(dmin, math.hypot(p[0] - a[0] - ex * t, p[1] - a[1] - ey * t))
        return ins or dmin < margin
    return inside
# ---------------------------------------------------------------- terminal trucks (tractor + chassis + container)
def truck_geo(name, kind, col):
    g = Geo(name, ['cab', 'dark', 'tyre', 'glass', 'trailer', 'white', 'c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal',
                   'c_rust', 'c_blue', 'gold'])
    CB, DK, TY, GL, TR, WH = range(6)
    g.box(-8.4, 8.0, -1.1, 1.1, 0.55, 1.15, DK)                                 # chassis
    g.box(5.6, 8.3, -1.25, 1.25, 1.15, 3.8, CB); g.box(8.28, 8.33, -1.1, 1.1, 2.35, 3.55, GL)
    g.box(5.9, 8.0, -1.27, 1.27, 2.5, 3.4, GL)
    for wx in (7.2, 4.6, 3.3, -6.0, -7.3):
        for s in (-1, 1): g.wheel(wx, s * 1.0, 0.52, 0.52, 0.5, TY)
    if kind == 'trailer':
        g.box(-8.6, 4.8, -1.27, 1.27, 1.2, 4.0, TR); g.box(-8.62, 4.82, -1.29, 1.29, 3.75, 3.95, 13)
    else:
        ci = 6 + ['c_white', 'c_grey', 'c_gold', 'c_dark', 'c_teal', 'c_rust', 'c_blue'].index(col)
        g.box(-8.2, 4.0, -1.22, 1.22, 1.2, 3.77, ci)
    return g
VMAX, ALAT, ACC, DEC = 7.0, 1.3, 0.9, 1.4      # real truck: top speed m/s, side / forward / braking acceleration m/s2
PLAY = 2.0                                       # port plays 2x like scene 1
LTR_ = 8.75                                      # kingpin -> trailer axles (m)
def path_anim(pts, phase, stops=()):
    P = resample(fillet(pts, 13.0, 1.0), 1.0)
    ins = [i for i, p in enumerate(P) if IN_VIEW(R(p))]
    if ins: P = P[max(0, ins[0] - 2):ins[-1] + 3]
    n = len(P)
    hd = [math.atan2(P[min(n - 1, i + 2)][1] - P[max(0, i - 2)][1], P[min(n - 1, i + 2)][0] - P[max(0, i - 2)][0]) for i in range(n)]
    vl = []
    for i in range(n):                           # curve speed limit from the heading change over 6 m
        d_ = abs((hd[min(n - 1, i + 3)] - hd[max(0, i - 3)] + math.pi) % (2 * math.pi) - math.pi)
        rad = 6.0 / max(d_, 1e-4); vl.append(min(VMAX, math.sqrt(ALAT * rad)))
    stop_i = []
    for sp in stops:                             # stop points (gate), given as port-local points
        q = W(*sp); stop_i.append(min(range(n), key=lambda i: (P[i][0] - q[0]) ** 2 + (P[i][1] - q[1]) ** 2))
    for i in stop_i: vl[i] = 0.0
    v = vl[:]; v[0] = min(v[0], VMAX)
    for i in range(1, n): v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * ACC))       # accelerate
    for i in range(n - 2, -1, -1): v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * DEC))  # brake in time
    T = [0.0]
    for i in range(1, n):
        T.append(T[-1] + 2.0 / max(0.3, v[i - 1] + v[i]) / PLAY)
        if i in stop_i: T[-1] += 3.0 / PLAY      # wait at the gate
    tot = T[-1]; k = max(1.0, tot / (TL * 0.97))  # too long for one loop: play a bit faster
    T = [t_ / k for t_ in T]; tot /= k
    def s_at(t):                                 # path position (m) at time t (out of the picture after the end)
        t = t % TL
        if t >= tot: return n - 1.0
        lo_, hi_ = 0, n - 1
        while hi_ - lo_ > 1:
            m_ = (lo_ + hi_) // 2
            if T[m_] <= t: lo_ = m_
            else: hi_ = m_
        return lo_ + (t - T[lo_]) / max(1e-6, T[hi_] - T[lo_])
    def pt(s_):
        s_ = max(-20.0, min(n - 1.0, s_))
        if s_ < 0: return (P[0][0] + math.cos(hd[0]) * s_, P[0][1] + math.sin(hd[0]) * s_)
        i = min(int(s_), n - 2); u = s_ - i
        return (P[i][0] + (P[i + 1][0] - P[i][0]) * u, P[i][1] + (P[i + 1][1] - P[i][1]) * u)
    locs, rots, trl = [], [], []
    for fr in range(LP):
        s_ = s_at(fr / FPS + phase * TL)
        p = pt(s_); f_ = pt(s_ + 2.0); b_ = pt(s_ - 2.0); ax_ = pt(s_ - LTR_)
        h = math.atan2(f_[1] - b_[1], f_[0] - b_[0]); t_ = math.atan2(p[1] - ax_[1], p[0] - ax_[0])
        if rots:
            while h - rots[-1] > math.pi: h -= 2 * math.pi
            while h - rots[-1] < -math.pi: h += 2 * math.pi
            while t_ - trl[-1] > math.pi: t_ -= 2 * math.pi
            while t_ - trl[-1] < -math.pi: t_ += 2 * math.pi
        locs.append((p[0], p[1], ZP)); rots.append(h); trl.append(t_)
    locs.append(locs[0]); rots.append(rots[0]); trl.append(trl[0])
    return locs, rots, (n - 1) / tot, trl
ROUTES = [  # port-local waypoints, both ends out of the picture
    ([(520, -8), (10, -8), (10, -420)], 3),
    ([(18, -420), (18, -16), (520, -16)], 3),
    ([(640, -228), (166, -228), (166, -42), (520, -42)], 2),
    ([(520, -48), (178, -48), (178, -236), (640, -236)], 2),
]
IN_VIEW = footprint(CAM3, 28.0)
GATE_STOPS = {2: [(166, -196)], 3: [(178, -210)]}          # trucks stop at the customs gate
NTR = 0; SPEEDS = []
for ri, (wp, n) in enumerate(ROUTES):
    for k in range(n):
        cc_ = rnd.choice(CCOL); g = add(truck_geo('gd_s3_truck%d' % (NTR + 1), 'box', cc_)); g.is_truck = True; g.col = cc_
        locs, rots, v, trl = path_anim([W(*p) for p in wp], (k + rnd.uniform(0.1, 0.4)) / n, GATE_STOPS.get(ri, ()))
        OBJS[-1] = (g, {'loc': locs, 'rotz': rots, 'trl': trl}); NTR += 1; SPEEDS.append(v)
turn_port()
# ---------------------------------------------------------------- the truck on the serpentine (transition only)
RL = resample(ROAD, 1.0); RLZ = [max(0.0, hills(x, y)) for x, y in RL]
RLZ = [sum(RLZ[max(0, i - 28):i + 29]) / len(RLZ[max(0, i - 28):i + 29]) + 0.07 for i in range(len(RLZ))]
ROADTRUCKS = []
def road_truck(name, s0, v, LTR=9.0):
    g = truck_geo(name, 'trailer', None); g.final = True; add(g)
    locs, rots, trl = [], [], []; prev = None
    for fr in range(NT + 1):
        s = min(len(RL) - 2, max(0.0, s0 + v * fr / FPS)); i = int(s); u = s - i
        a, b = RL[i], RL[i + 1]; c, d = RL[max(0, i - 5)], RL[min(len(RL) - 1, i + 6)]
        h = math.atan2(d[1] - c[1], d[0] - c[0])
        if prev is not None:
            while h - prev > math.pi: h -= 2 * math.pi
            while h - prev < -math.pi: h += 2 * math.pi
        prev = h
        if v < 0: h += math.pi
        if prev is not None:
            while h - prev > math.pi: h -= 2 * math.pi
            while h - prev < -math.pi: h += 2 * math.pi
        prev = h
        locs.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, RLZ[i] + (RLZ[i + 1] - RLZ[i]) * u)); rots.append(h)
        j = int(min(len(RL) - 1, max(0, s - LTR if v > 0 else s + LTR)))      # trailer axle point (behind the kingpin)
        trl.append(math.atan2(locs[-1][1] - RL[j][1], locs[-1][0] - RL[j][0]))
    for k in range(1, len(trl)):
        while trl[k] - trl[k - 1] > math.pi: trl[k] -= 2 * math.pi
        while trl[k] - trl[k - 1] < -math.pi: trl[k] += 2 * math.pi
    OBJS[-1] = (g, {'loc': locs, 'rotz': rots, 'trans': True})
    ROADTRUCKS.append((g.name, locs, rots, trl))
def s_near(t_):
    x, y = TW(t_, 0.0); return min(range(len(RL)), key=lambda i: (RL[i][0] - x) ** 2 + (RL[i][1] - y) ** 2)
road_truck('gd_s3_roadtruck1', s_near(300) - 30, 24.0)
road_truck('gd_s3_roadtruck2', s_near(480) + 40, -22.0)
road_truck('gd_s3_roadtruck3', s_near(380), 23.0)
STATS = dict(trees=ntree, road_m=len(ROAD) * 2, trucks=NTR, cranes=len(CRANES), truck_speed=round(sum(SPEEDS) / len(SPEEDS), 1),
             loop_frames=LP, trans_frames=NT, faces=sum(len(g.f) for g, _ in OBJS))
# ================================================================ Blender part
if IN_BLENDER:
    win = bpy.context.window
    for nm in (S3N, STN):
        sc = bpy.data.scenes.get(nm)
        if sc:
            if win.scene == sc: win.scene = s1
            bpy.data.scenes.remove(sc)
    for cn in ('GD_s3', 'GD_trans'):
        c = bpy.data.collections.get(cn)
        if c:
            for o in list(c.objects):
                d_ = o.data; bpy.data.objects.remove(o)
                if d_ and d_.users == 0:
                    (bpy.data.meshes if isinstance(d_, bpy.types.Mesh) else bpy.data.cameras).remove(d_)
            bpy.data.collections.remove(c)
    for a_ in list(bpy.data.actions):
        if a_.name.startswith('gd_s3_') and a_.users == 0: bpy.data.actions.remove(a_)
    def mat(name):
        rgb, rough, metal = MAT[name]; nm = 'GD3_' + name
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True
        b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if name == 'water':
            for k_ in ('Specular', 'Specular IOR Level'):
                if k_ in b.inputs: b.inputs[k_].default_value = 0.7
        nt = m.node_tree
        if (name.startswith('c_') or name == 'water') and 'gd_bump' not in nt.nodes:
            def node(t, **kw):
                n_ = nt.nodes.new(t)
                for k_, v_ in kw.items(): setattr(n_, k_, v_)
                return n_
            def mth(op, a_, b_=None):
                n_ = node('ShaderNodeMath', operation=op)
                for i_, v_ in enumerate((a_, b_)):
                    if v_ is None: continue
                    if isinstance(v_, (int, float)): n_.inputs[i_].default_value = v_
                    else: nt.links.new(v_, n_.inputs[i_])
                return n_.outputs[0]
            geo_ = node('ShaderNodeNewGeometry')
            bump = node('ShaderNodeBump', name='gd_bump')
            if name == 'water':                      # gentle ripples
                tex = node('ShaderNodeTexNoise', noise_dimensions='4D'); tex.inputs['Scale'].default_value = 0.15
                tex.inputs['Detail'].default_value = 4.0
                off = node('ShaderNodeCombineXYZ'); add_ = node('ShaderNodeVectorMath', operation='ADD')
                nt.links.new(geo_.outputs['Position'], add_.inputs[0]); nt.links.new(off.outputs[0], add_.inputs[1])
                nt.links.new(add_.outputs[0], tex.inputs['Vector'])
                for sock, fn_ in ((off.inputs['Z'], 'cos'), (tex.inputs['W'], 'sin')):     # circle in (z, w): moves and loops
                    fc_ = sock.driver_add('default_value'); fc_.driver.type = 'SCRIPTED'
                    fc_.driver.expression = '7.0*%s(frame*%.8f)' % (fn_, 2 * math.pi / LP)
                nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
                bump.inputs['Strength'].default_value = 0.25; bump.inputs['Distance'].default_value = 0.6
            else:                                    # corrugated container walls (vertical ribs every 0.28 m)
                P = node('ShaderNodeSeparateXYZ'); N = node('ShaderNodeSeparateXYZ')
                nt.links.new(geo_.outputs['Position'], P.inputs[0]); nt.links.new(geo_.outputs['Normal'], N.inputs[0])
                rx = mth('MULTIPLY', mth('ABSOLUTE', N.outputs[1]), mth('SINE', mth('MULTIPLY', P.outputs[0], 22.4)))
                ry = mth('MULTIPLY', mth('ABSOLUTE', N.outputs[0]), mth('SINE', mth('MULTIPLY', P.outputs[1], 22.4)))
                nt.links.new(mth('ADD', rx, ry), bump.inputs['Height'])
                bump.inputs['Strength'].default_value = 0.45; bump.inputs['Distance'].default_value = 0.05
            nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        return m
    c3 = bpy.data.collections.new('GD_s3')
    gr = bpy.data.objects.get('ground') or next((o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and
                                                 any(m and m.name.startswith('GD_ground') for m in o.data.materials)), None)
    cg = bpy.data.collections.get('GD_ground_s12') or bpy.data.collections.new('GD_ground_s12')
    if gr:
        for c in list(gr.users_collection):
            if c != cg: c.objects.unlink(gr)
        if gr.name not in cg.objects: cg.objects.link(gr)
        for sc_ in (s1, s2):
            if cg.name not in sc_.collection.children: sc_.collection.children.link(cg)
        wv = [gr.matrix_world @ v.co for v in gr.data.vertices]
        gz = max(p.z for p in wv)
        ax0, ax1 = min(p.x for p in wv), min(max(p.x for p in wv), GX1)      # sea = x > GX1 or y < GY0
        ay0, ay1 = max(min(p.y for p in wv), GY0), max(p.y for p in wv)
        gme = bpy.data.meshes.new('gd_s3_ground')
        gme.from_pydata([(ax0, ay0, gz), (ax1, ay0, gz), (ax1, ay1, gz), (ax0, ay1, gz)], [], [(0, 1, 2, 3)])
        for m in gr.data.materials: gme.materials.append(m)
        c3.objects.link(bpy.data.objects.new('gd_s3_ground', gme))
    ct_ = bpy.data.collections.new('GD_trans')
    # trucks on the serpentine = copies of the parked scene-1 trucks (same model, yellow GRANDAR trailers)
    fleet = {}
    for o in bpy.data.objects:
        f_ = o.get('gd_fleet')
        if f_ is not None and not o.get('gd_wheel') and o.type == 'MESH': fleet.setdefault(f_, []).append(o)
    TMPL = []
    for f_, parts in fleet.items():
        trs = [p for p in parts if p.name.endswith('_tractor')]
        if not trs or any(p.animation_data and p.animation_data.action for p in parts) or any(p.hide_render for p in parts): continue
        tr0 = trs[0]; rest = [p for p in parts if p is not tr0]
        semi = all((p.location.xy - tr0.location.xy).length < 0.5 for p in rest)
        TMPL.append((0 if semi else 1, f_, tr0, rest))
    TMPL.sort(key=lambda q: q[0])
    # ---- the container from a scene-1 trailer: find it, cut it out (copy), make colour variants as instance collections
    import bmesh
    from mathutils import Matrix as _M
    for cn in [c.name for c in bpy.data.collections if c.name.startswith('GD_cont_')]:
        c = bpy.data.collections[cn]
        for o in list(c.objects):
            d_ = o.data; bpy.data.objects.remove(o)
            if d_ and d_.users == 0 and isinstance(d_, bpy.types.Mesh): bpy.data.meshes.remove(d_)
        bpy.data.collections.remove(c)
    CONT = None
    def islands_of(me):
        bm_ = bmesh.new(); bm_.from_mesh(me); bm_.faces.ensure_lookup_table(); seen = set(); out = []
        for f in bm_.faces:
            if f.index in seen: continue
            st_ = [f]; isl = []; seen.add(f.index)
            while st_:
                q = st_.pop(); isl.append(q.index)
                for e in q.edges:
                    for h2 in e.link_faces:
                        if h2.index not in seen: seen.add(h2.index); st_.append(h2)
            vs = {v for i in isl for v in bm_.faces[i].verts}
            lo = [min(v.co[k] for v in vs) for k in range(3)]; hi = [max(v.co[k] for v in vs) for k in range(3)]
            out.append((isl, lo, hi))
        bm_.free(); return out
    found = None
    for f_, parts in fleet.items():
        for p in parts:
            if p.name.endswith('_tractor') or len(p.data.polygons) < 30 or '_logo' in p.name or '_decal' in p.name: continue
            if max(p.dimensions) < 11.0: continue
            isl = islands_of(p.data)
            for idx, lo, hi in sorted(isl, key=lambda q: -len(q[0])):
                d = [hi[k] - lo[k] for k in range(3)]; ax = 0 if d[0] >= d[1] else 1
                if 11.4 < d[ax] < 12.9 and 2.2 < d[1 - ax] < 2.75 and 2.2 < d[2] < 3.0:
                    lo2 = [lo[k] - 0.12 for k in range(3)]; hi2 = [hi[k] + 0.12 for k in range(3)]
                    sel = [i for i2, l_, h_ in isl if all(lo2[k] <= l_[k] and h_[k] <= hi2[k] for k in range(3)) for i in i2]
                    found = (p, sel, lo, hi, ax); break
            if found: break
        if found: break
    if found:
        p, sel, lo, hi, ax = found
        c0 = _M.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
        rz = _M.Rotation(-math.pi / 2, 4, 'Z') if ax == 1 else _M.Identity(4)
        src = p.data; keep = sorted(set(sel)); xf_ = rz @ c0
        vmap = {}; VV = []; FF = []; loops_ = []
        for fi in keep:
            pl_ = src.polygons[fi]; ff = []
            for vi in pl_.vertices:
                if vi not in vmap: vmap[vi] = len(VV); VV.append(tuple(xf_ @ src.vertices[vi].co))
                ff.append(vmap[vi])
            FF.append(ff); loops_ += list(range(pl_.loop_start, pl_.loop_start + pl_.loop_total))
        def make_cont_mesh(nm_):
            me0 = bpy.data.meshes.new(nm_); me0.from_pydata(VV, [], FF)
            for m_ in src.materials: me0.materials.append(m_)
            mi = [0] * len(src.polygons); src.polygons.foreach_get('material_index', mi)
            me0.polygons.foreach_set('material_index', [mi[f] for f in keep])
            PROP = {'FLOAT': 'value', 'INT': 'value', 'BOOLEAN': 'value', 'INT8': 'value', 'FLOAT_VECTOR': 'vector',
                    'FLOAT2': 'vector', 'FLOAT_COLOR': 'color', 'BYTE_COLOR': 'color'}
            WID = {'value': 1, 'vector': 3, 'color': 4}
            inv_v = sorted(vmap, key=vmap.get)
            for at in src.attributes:                     # carry the paint (Col, metal, rough, ...) over to the copy
                if at.name.startswith('.') or at.name in ('position', 'material_index', 'sharp_face') or at.data_type not in PROP: continue
                if at.domain not in ('FACE', 'POINT', 'CORNER'): continue
                pr = PROP[at.data_type]; w = WID[pr] if at.data_type != 'FLOAT2' else 2
                arr = [0.0 if at.data_type not in ('INT', 'BOOLEAN', 'INT8') else 0] * (len(at.data) * w)
                if at.data_type == 'BOOLEAN': arr = [False] * len(at.data)
                at.data.foreach_get(pr, arr)
                idx = keep if at.domain == 'FACE' else inv_v if at.domain == 'POINT' else loops_
                out = [arr[i * w + k] for i in idx for k in range(w)]
                na = me0.attributes.get(at.name) or me0.attributes.new(at.name, at.data_type, at.domain)
                na.data.foreach_set(pr, out)
            me0.update()
            return me0
        base_me = make_cont_mesh('gd_container40')
        Lm, Wm, Hm = (hi[ax] - lo[ax]), (hi[1 - ax] - lo[1 - ax]), (hi[2] - lo[2])
        frame = p.matrix_world @ c0.inverted() @ rz.inverted()          # world matrix of the container in the scene-1 truck
        decals = [o for o in fleet[p.get('gd_fleet')] if ('_logo' in o.name or '_decal' in o.name)] if p.get('gd_fleet') is not None else []
        decals = []          # no lettering on the port containers
        CONT = {'scale': (CL / Lm, CW / Wm, CH / Hm), 'var': {}}; CCOLOR = {}
        PAINT_ATTRS = set()
        for m_ in p.data.materials:
            if m_ and m_.use_nodes:
                for nd in m_.node_tree.nodes:
                    if nd.type == 'ATTRIBUTE': PAINT_ATTRS.add(nd.attribute_name)
        print('[grandar] paint attributes:', sorted(PAINT_ATTRS), 'part properties:', list(p.keys()))
        for cn in ['c_gold', 'c_white', 'c_grey', 'c_dark', 'c_teal', 'c_rust', 'c_blue']:
            col_ = bpy.data.collections.new('GD_cont_' + cn)
            me_ = base_me if cn == 'c_gold' else make_cont_mesh('gd_container40_' + cn)   # own data (no shared arrays)
            ca = me_.attributes.get('Col')
            if cn != 'c_gold' and ca is not None and ca.data_type in ('FLOAT_COLOR', 'BYTE_COLOR'):
                rgb_ = MAT[cn][0]; arr = [0.0] * (4 * len(ca.data)); ca.data.foreach_get('color', arr)
                lum = [0.3 * arr[i] + 0.59 * arr[i + 1] + 0.11 * arr[i + 2] for i in range(0, len(arr), 4)]
                ref = sorted(lum)[int(len(lum) * 0.7)] or 1.0          # the main body colour
                for j, l_ in enumerate(lum):
                    k_ = 0.8 + 0.2 * min(1.2, l_ / ref)          # keep the shading soft (no grey stripes)
                    arr[4 * j:4 * j + 3] = [min(1.0, c_ * k_) for c_ in rgb_]
                ca.data.foreach_set('color', arr)
            ob_ = bpy.data.objects.new('gd_container_' + cn, me_); col_.objects.link(ob_)
            rgb = (*[c_ ** 0.9 for c_ in MAT[cn][0]], 1.0)
            ob_.color = tuple(p.color) if cn == 'c_gold' else rgb
            props = {}
            for key in p.keys():                      # the paint colour lives in custom properties of the scene-1 parts
                if key in ('gd_fleet', 'gd_part', 'gd_role', 'gd_mesh0'): continue
                try: v_ = list(p[key])
                except TypeError: v_ = p[key]
                if cn != 'c_gold' and (key in PAINT_ATTRS or not PAINT_ATTRS) and isinstance(v_, list) and len(v_) in (3, 4) \
                        and all(isinstance(x_, float) for x_ in v_):
                    v_ = list(rgb[:len(v_)])
                props[key] = v_
            for key, v_ in props.items(): ob_[key] = v_
            CCOLOR[cn] = (tuple(ob_.color), props)
            if cn == 'c_gold':
                for dcl in decals:
                    dc = dcl.copy(); dc.parent = None; dc.animation_data_clear() if dc.animation_data else None
                    for key in ('gd_fleet', 'gd_part', 'gd_role'):
                        if key in dc: del dc[key]
                    dc.matrix_world = frame.inverted() @ dcl.matrix_world; col_.objects.link(dc)
            CONT['var'][cn] = col_
        print('[grandar] container taken from %s: %.1f x %.1f x %.1f m, %d faces, %d logo parts' % (p.name, Lm, Wm, Hm, len(base_me.polygons), len(decals)))
    else:
        print('[grandar] no container found on the scene-1 trailers - simple containers kept')
    def cont_inst(name, cn, coll):
        e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'
        e.instance_collection = CONT['var'].get(cn, CONT['var']['c_gold']); e.scale = CONT['scale']
        col_, props = CCOLOR.get(cn, CCOLOR['c_gold']); e.color = col_
        for key, v_ in props.items(): e[key] = v_
        e.empty_display_size = 0.5; coll.objects.link(e); return e
    def keys(ob, path, idx, vals, start=1):
        if not ob.animation_data: ob.animation_data_create()
        act = ob.animation_data.action or bpy.data.actions.new(ob.name + '_act'); ob.animation_data.action = act
        fc = act.fcurves.find(path, index=idx) or act.fcurves.new(path, index=idx)
        fc.keyframe_points.add(len(vals))
        co = [0.0] * (2 * len(vals))
        for i, v_ in enumerate(vals): co[2 * i] = start + i; co[2 * i + 1] = v_
        fc.keyframe_points.foreach_set('co', co)
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.update()
        return fc
    nobj = 0
    rt_names = {q[0] for q in ROADTRUCKS} if TMPL else set()
    tractors = [q for q in TMPL]
    SHIPOB = {}
    for g, an in OBJS:
        if g.name in rt_names: continue
        if CONT and g.is_cont and not an: continue
        if CONT and g.is_cont and an:                 # container carried by a crane
            ob = cont_inst(g.name, g.col, c3); nobj += 1
            for i in range(3): keys(ob, 'location', i, [p[i] for p in an['loc']]).modifiers.new('CYCLES')
            ob.rotation_euler.z = an['rot'] + math.pi / 2
            continue
        if tractors and g.is_truck and an:            # port truck = scene-1 tractor + container chassis + container
            semi, f_, tr0, rest = tractors[nobj % len(tractors)]
            ob = tr0.copy(); c3.objects.link(ob); ob.parent = None; ob.name = g.name
            for key in ('gd_fleet', 'gd_part', 'gd_role', 'gd_mesh0'):
                if key in ob: del ob[key]
            if ob.animation_data: ob.animation_data_clear()
            ob.rotation_mode = 'XYZ'; z0 = tr0.matrix_world.translation.z
            for i, vals_ in enumerate(([p[0] for p in an['loc']], [p[1] for p in an['loc']], [p[2] + z0 for p in an['loc']])):
                keys(ob, 'location', i, vals_).modifiers.new('CYCLES')
            keys(ob, 'rotation_euler', 2, an['rotz']).modifiers.new('CYCLES')
            ch = Geo('ch', ['dark', 'tyre']); ch.box(-11.3, 1.3, -0.9, 0.9, 1.0, 1.35, 0)
            for wx in (-9.4, -8.1):
                for sd in (-1, 1): ch.wheel(wx, sd * 1.0, 0.52, 0.52, 0.45, 1)
            cme = bpy.data.meshes.new(g.name + '_chassis'); cme.from_pydata(ch.v, [], ch.f)
            for mn in ch.mats: cme.materials.append(mat(mn))
            cme.polygons.foreach_set('material_index', ch.m); cme.update()
            cob = bpy.data.objects.new(g.name + '_chassis', cme); c3.objects.link(cob); cob.rotation_mode = 'XYZ'
            for i, vals_ in enumerate(([p[0] for p in an['loc']], [p[1] for p in an['loc']], [p[2] for p in an['loc']])):
                keys(cob, 'location', i, vals_).modifiers.new('CYCLES')
            keys(cob, 'rotation_euler', 2, an.get('trl', an['rotz'])).modifiers.new('CYCLES')     # trailer swings behind
            if CONT:
                ce = cont_inst(g.name + '_box', g.col, c3); ce.parent = cob; ce.location = (-5.0, 0, 1.36)
            else:
                cb_ = Geo('cb', [g.col]); cb_.box(-11.1, 1.1, -CW / 2, CW / 2, 1.36, 1.36 + CH, 0)
                bme = bpy.data.meshes.new(g.name + '_box'); bme.from_pydata(cb_.v, [], cb_.f); bme.materials.append(mat(g.col))
                bob = bpy.data.objects.new(g.name + '_box', bme); c3.objects.link(bob); bob.parent = cob
            nobj += 1
            continue
        me = bpy.data.meshes.new(g.name); me.from_pydata(g.v, [], g.f)
        for mn in g.mats: me.materials.append(mat(mn))
        me.polygons.foreach_set('material_index', g.m)
        shp = SHIPC.get(g.name) or SHIPC.get(g.name[:-6]) if g.name.endswith('_boxes') or g.name in SHIPC else None
        if shp:                                       # ship: origin in its middle, axes along the hull (to roll it)
            cx_, cy_, _ = shp['c']; hc, hs = math.cos(-shp['h']), math.sin(-shp['h'])
            me.vertices.foreach_set('co', [c_ for v_ in g.v for c_ in ((v_[0] - cx_) * hc - (v_[1] - cy_) * hs,
                                                                       (v_[0] - cx_) * hs + (v_[1] - cy_) * hc, v_[2])])
        if g.name == 'gd_s3_water': me.polygons.foreach_set('use_smooth', [True] * len(g.f))
        me.update()
        ob = bpy.data.objects.new(g.name, me); c3.objects.link(ob); nobj += 1
        if shp:
            ob.rotation_mode = 'XYZ'; SHIPOB[g.name] = ob
            ph = (hash(g.name[:13]) % 100) / 100.0 * 2 * math.pi
            fr_ = range(LP + 1)
            keys(ob, 'location', 0, [shp['c'][0]] * 2); keys(ob, 'location', 1, [shp['c'][1]] * 2)
            for i_, vals_ in ((('location', 2), [0.10 * math.sin(2 * math.pi * 2 * f / LP + ph) for f in fr_]),
                              (('rotation_euler', 0), [math.radians(0.3) * math.sin(2 * math.pi * 3 * f / LP + ph * 1.7) for f in fr_]),
                              (('rotation_euler', 1), [math.radians(0.08) * math.sin(2 * math.pi * 1 * f / LP + ph * 0.6) for f in fr_])):
                keys(ob, i_[0], i_[1], vals_).modifiers.new('CYCLES')
            ob.rotation_euler.z = shp['h']
            continue
        if not an: continue
        L_ = an['loc']
        for i in range(3):
            fc = keys(ob, 'location', i, [p[i] for p in L_])
            if not an.get('trans'): fc.modifiers.new('CYCLES')
        if 'rotz' in an:
            fc = keys(ob, 'rotation_euler', 2, an['rotz'])
            if not an.get('trans'): fc.modifiers.new('CYCLES')
        else: ob.rotation_euler.z = an['rot']
        if 'sz' in an:
            fc = keys(ob, 'scale', 2, an['sz']); fc.modifiers.new('CYCLES')
    if CONT:
        for k_, c in enumerate(CPL):
            e = cont_inst('gd_s3_c%04d' % k_, c['c'], c3)
            sob = SHIPOB.get(c.get('ship', ''))
            if sob:                                   # containers on deck move with their ship
                sh = SHIPC[c['ship']]; hc, hs = math.cos(-sh['h']), math.sin(-sh['h']); dx, dy = c['p'][0] - sh['c'][0], c['p'][1] - sh['c'][1]
                e.parent = sob; e.location = (dx * hc - dy * hs, dx * hs + dy * hc, c['p'][2]); e.rotation_euler.z = c['a'] - sh['h']
            else:
                e.location = c['p']; e.rotation_euler.z = c['a']
    # cameras
    cam3 = bpy.data.objects.new('cam3', cam2.data.copy()); c3.objects.link(cam3)
    cam3.data.clip_start, cam3.data.clip_end = 1.0, 12000.0
    cam3.rotation_euler = cam2.rotation_euler; cam3.rotation_euler.x -= PITCH3 - PITCH; cam3.location = CAM3
    for k_, (nm, locs, rots, trl) in enumerate(ROADTRUCKS if TMPL else []):
        semi, f_, tr0, rest = TMPL[k_ % len(TMPL)]
        h0 = tr0.matrix_world.to_euler().z
        for p in [tr0] + rest:
            cp = p.copy(); ct_.objects.link(cp); cp.parent = None
            for key in ('gd_fleet', 'gd_part', 'gd_role', 'gd_mesh0'):
                if key in cp: del cp[key]
            if cp.animation_data: cp.animation_data_clear()
            cp.rotation_mode = 'XYZ'; cp.name = '%s_%s' % (nm, p.name)
            off = p.matrix_world.translation - tr0.matrix_world.translation; dh = p.matrix_world.to_euler().z - h0
            z0 = p.matrix_world.translation.z
            art = semi and p is not tr0
            lx = [];  ly = []; lz = []; rz = []
            for (x_, y_, zr_), h_, t_ in zip(locs, rots, trl):
                if p is tr0 or art: ox = oy = 0.0
                else:
                    c_, s_ = math.cos(h_ - h0), math.sin(h_ - h0); ox, oy = off.x * c_ - off.y * s_, off.x * s_ + off.y * c_
                lx.append(x_ + ox); ly.append(y_ + oy); lz.append(zr_ + z0)
                rz.append((t_ if art else h_) + (0.0 if p is tr0 or art else dh))
            keys(cp, 'location', 0, lx); keys(cp, 'location', 1, ly); keys(cp, 'location', 2, lz)
            keys(cp, 'rotation_euler', 2, rz)
    camt = bpy.data.objects.new('cam23', cam2.data.copy()); ct_.objects.link(camt)
    camt.data.clip_start, camt.data.clip_end = 0.5, 12000.0
    camt.rotation_euler = cam2.rotation_euler
    for i in range(3): keys(camt, 'location', i, [p[i] for p in TRANS_CAM])
    camt.rotation_mode = 'XYZ'
    keys(camt, 'rotation_euler', 0, [cam2.rotation_euler.x - (pe - PITCH) for pe in TRANS_PITCH])
    # scene 3 = scene 1 objects (far away, out of the picture) + the port; frames NT .. NT+LP-1 so it starts where the flight ends
    win.scene = s1; bpy.ops.scene.new(type='LINK_COPY'); s3 = win.scene; s3.name = S3N
    s3.collection.children.link(c3); s3.camera = cam3
    if cg.name in s3.collection.children: s3.collection.children.unlink(cg)
    s3.frame_start, s3.frame_end = NT, NT + LP - 1
    # transition = scene 2 objects + port + hills, own camera
    win.scene = s2; bpy.ops.scene.new(type='LINK_COPY'); st = win.scene; st.name = STN
    if c3.name not in st.collection.children: st.collection.children.link(c3)
    st.collection.children.link(ct_); st.camera = camt
    if cg.name in st.collection.children: st.collection.children.unlink(cg)
    st.frame_start, st.frame_end = 1, NT
    win.scene = s3; s3.frame_set(NT)
    bpy.ops.wm.save_mainfile()
    print('[grandar] scene 3 "%s" (port, frames %d-%d = %d, %.0f s) and transition "%s" (frames 1-%d, %.0f s) built: %d objects, '
          '%d trees, %d m serpentine road, %d cranes, %d trucks; saved. In Colab just run the scene-3 cells, no numbers needed.'
          % (S3N, NT, NT + LP - 1, LP, LP / FPS, STN, NT, NT / FPS, nobj, ntree, STATS['road_m'], len(CRANES) + 3, NTR + len(ROADTRUCKS)))
else:
    print(STATS)
