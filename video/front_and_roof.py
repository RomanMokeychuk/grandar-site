# 1) Office front: hides the ramp (with its railings) and the two parking stripes next to it,
#    and puts small stairs (with handrails) in the ramp's place, up to the landing in front of the door.
# 2) Warehouse roof: a bit lighter (LIGHTER x the current colour) + rooftop vents and AC units (Emons-like).
# Reversible: hidden parts are only masked (modifier "hide_front" on the ground); new parts are the objects
# "office_steps" and "roof_hvac" (delete them to remove). Safe to run again.
LIGHTER = 1.8          # roof brightness vs the colour it had before the first run (1.0 = unchanged)
N_AHU, N_AC, N_CAP = 2, 5, 12
SEED = 7
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
sc = bpy.context.scene
xm = sc.get('gd_xmap')
def X(x):                                   # original-layout x -> current x (after reshape.py)
    if not xm: return x
    X1, X2, O1, O2, PLUS = list(xm); D = X2 - X1; S = (O2 - O1 + PLUS) / (O2 - O1)
    x = x if x <= X1 else (X1 if x < X2 else x - D)
    return x if x <= O1 else (O1 + (x - O1) * S if x <= O2 else x + PLUS)
KEYS = ('Col', 'rough', 'coat', 'metal', 'emit')
def base(o): return o.data.name.split('.')[0]
def coll_of(o): return o.users_collection[0] if o.users_collection else sc.collection

# ================================================================ 1. office front
gl = [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'mesh_0']
assert gl, 'ground model (mesh_0) not found'
g = gl[0]; gm = g.data; gw = g.matrix_world
bm = bmesh.new(); bm.from_mesh(gm); bm.faces.ensure_lookup_table()
seen = set(); hide = set(); ramp_z0 = None
R0, R1 = X(301.4) - 0.05, X(304.2) + 0.05
S1, S2 = X(300.7), X(306.9)
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; isl = []; seen.add(f.index)
    while st:
        q = st.pop(); isl.append(q)
        for e in q.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    vs = {v for q in isl for v in q.verts}; W = [gw @ v.co for v in vs]
    x0, x1 = min(p.x for p in W), max(p.x for p in W); y0, y1 = min(p.y for p in W), max(p.y for p in W)
    z0, z1 = min(p.z for p in W), max(p.z for p in W)
    ramp = x0 >= R0 and x1 <= R1 and 22.8 <= y0 < 33.3 and y1 <= 33.56 and z1 <= 2.4
    stripe = z1 < 0.12 and x1 - x0 < 0.45 and y1 - y0 > 10 and 15 < y0 and y1 < 35 and \
             min(abs((x0 + x1) / 2 - S1), abs((x0 + x1) / 2 - S2)) < 0.6
    if ramp or stripe:
        hide |= {v.index for v in vs}
        if ramp: ramp_z0 = z0 if ramp_z0 is None else min(ramp_z0, z0)
bm.free()
vg = g.vertex_groups.get('gd_front_hidden') or g.vertex_groups.new(name='gd_front_hidden')
vg.remove(list(range(len(gm.vertices))))
if hide: vg.add(list(hide), 1.0, 'REPLACE')
md = g.modifiers.get('hide_front') or g.modifiers.new('hide_front', 'MASK')
md.vertex_group = 'gd_front_hidden'; md.invert_vertex_group = True
# landing in front of the office: its top face gives the height, front line and the exact paint
GA = {k: gm.attributes[k] for k in KEYS if k in gm.attributes and gm.attributes[k].domain == 'FACE'}
land = None
for p in gm.polygons:
    c = gw @ p.center
    if X(304.5) < c.x < X(311.5) and 33.3 < c.y < 36.1 and 0.6 < c.z < 1.8 and (gw.to_3x3() @ p.normal).normalized().z > 0.9:
        if land is None or c.z > (gw @ gm.polygons[land].center).z: land = p.index
if land is not None:
    zt = (gw @ gm.polygons[land].center).z
    yf = min((gw @ gm.vertices[i].co).y for i in gm.polygons[land].vertices)
else:
    zt, yf = 1.2, 33.4
zg = ramp_z0 if ramp_z0 is not None else 0.0
old = bpy.data.objects.get('office_steps')
if old: bpy.data.objects.remove(old)
sm = bpy.data.meshes.new('office_steps'); bm = bmesh.new()
def box(x0, x1, y0, y1, za, zb, slot=0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, za if v.co.z < 0 else zb))
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = slot
def bar(xc, pa, pb, w, slot):               # sloped rail from (y,z) pa to pb, square-ish section
    vs = [bm.verts.new((xc + dx, p[0], p[1] + dz)) for p in (pa, pb) for dx in (-w / 2, w / 2) for dz in (-w / 2, w / 2)]
    for ids in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in ids]).material_index = slot
sx0, sx1 = X(301.6), X(304.0)
n = max(3, round((zt - zg) / 0.17)); rise = (zt - zg) / n; tread = 0.3
for i in range(n):                          # step i: from the bottom, each a solid block up to the landing
    box(sx0, sx1, yf - (n - i) * tread, yf + 0.02, zg, zg + (i + 1) * rise, 0)
yb = yf - n * tread
for xc in (sx0 + 0.07, sx1 - 0.07):         # handrails: bottom post + sloped rail to the landing posts
    box(xc - 0.03, xc + 0.03, yb + 0.12, yb + 0.18, zg + rise, zg + rise + 0.95, 1)
    bar(xc, (yb + 0.15, zg + rise + 0.95), (yf - 0.02, zt + 0.95), 0.05, 1)
    box(xc - 0.03, xc + 0.03, yf - 0.05, yf + 0.01, zt, zt + 0.95, 1)
bm.to_mesh(sm); bm.free()
if land is not None and 'Col' in GA:
    sm.materials.append(gm.materials[gm.polygons[land].material_index])
    for k, a in GA.items():
        na = sm.attributes.new(k, a.data_type, 'FACE')
        for p in sm.polygons:
            rail = p.material_index == 1
            if k == 'Col': na.data[p.index].color = (0.55, 0.56, 0.58, 1) if rail else tuple(a.data[land].color)
            elif k == 'metal': na.data[p.index].value = 0.8 if rail else a.data[land].value
            elif k == 'rough': na.data[p.index].value = 0.3 if rail else a.data[land].value
            else: na.data[p.index].value = 0.0 if rail else a.data[land].value
    for p in sm.polygons: p.material_index = 0
else:
    m0 = bpy.data.materials.get('GD_steps') or bpy.data.materials.new('GD_steps'); m0.use_nodes = True
    sm.materials.append(m0)
so = bpy.data.objects.new('office_steps', sm); coll_of(g).objects.link(so)

# ================================================================ 2. roof: lighter + HVAC
rl = [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'mesh_47']
assert rl, 'roof model (mesh_47) not found'
r = rl[0]; rm = r.data; rw = r.matrix_world; r3 = rw.to_3x3()
ups = []
for p in rm.polygons:
    if (r3 @ p.normal).normalized().z > 0.9:
        pts = [rw @ rm.vertices[i].co for i in p.vertices]
        ups.append((p.index, sum(q.z for q in pts) / len(pts), pts, p.area))
lv = {}
for i, z, pts, a in ups: lv[round(z, 1)] = lv.get(round(z, 1), 0) + a
zr = max(lv, key=lv.get)
roof = [u for u in ups if abs(u[1] - zr) < 0.12]
obst = [u for u in ups if u[1] > zr + 0.12]
zr = max(u[1] for u in roof)
ca = rm.attributes.get('Col')
if ca and ca.domain == 'FACE' and roof:
    if not r.get('gd_roof_col0'):            # remember the colour before the first run -> runs don't stack
        cnt = {}
        for u in roof:
            k = tuple(round(x, 4) for x in ca.data[u[0]].color); cnt[k] = cnt.get(k, 0) + u[3]
        r['gd_roof_col0'] = list(max(cnt, key=cnt.get))
    c0 = list(r['gd_roof_col0'])
    new = (min(1, c0[0] * LIGHTER), min(1, c0[1] * LIGHTER), min(1, c0[2] * LIGHTER), 1.0)
    for u in roof: ca.data[u[0]].color = new
    rm.update()
# office block (no units on/near it)
wh = [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'mesh_2' and max(o.dimensions) > 50]
ox0 = 1e9
if wh:
    P = [wh[0].matrix_world @ v.co for v in wh[0].data.vertices]; top = max(p.z for p in P)
    ox0 = min(p.x for p in P if p.z > top - 1.5)
from mathutils.geometry import intersect_point_tri_2d
def inside(pt, pts):
    for k in range(1, len(pts) - 1):
        if intersect_point_tri_2d(pt, pts[0].to_2d(), pts[k].to_2d(), pts[k + 1].to_2d()): return True
    return False
def on_roof(x, y):
    pt = Vector((x, y))
    if x > ox0 - 3: return False
    if not any(inside(pt, u[2]) for u in roof): return False
    for u in obst:
        if min(q.x for q in u[2]) - 0.6 < x < max(q.x for q in u[2]) + 0.6 and \
           min(q.y for q in u[2]) - 0.6 < y < max(q.y for q in u[2]) + 0.6: return False
    return True
def fits(cx, cy, hx, hy, m=1.2):
    for fx in (-1, -0.5, 0, 0.5, 1):
        for fy in (-1, -0.5, 0, 0.5, 1):
            if not on_roof(cx + fx * (hx + m), cy + fy * (hy + m)): return False
    return True
xs = [q.x for u in roof for q in u[2]]; ys = [q.y for u in roof for q in u[2]]
bx0, bx1, by0, by1 = min(xs), min(max(xs), ox0 - 3), min(ys), max(ys)
old = bpy.data.objects.get('roof_hvac')
if old: bpy.data.objects.remove(old)
hm = bpy.data.meshes.new('roof_hvac'); bm = bmesh.new()
def cyl(cx, cy, z0, h, rad, slot, seg=20):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=rad, radius2=rad, depth=h,
                                matrix=Matrix.Translation((cx, cy, z0 + h / 2)))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = slot
def pyramid(cx, cy, z0, h, half, slot):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=4, radius1=half * math.sqrt(2), radius2=0.03,
                                depth=h, matrix=Matrix.Translation((cx, cy, z0 + h / 2)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = slot
def ahu(cx, cy, rot):                       # big air-handling unit with 3 fans on top
    L, W, H = 5.2, 2.2, 1.7
    hx, hy = (L / 2, W / 2) if not rot else (W / 2, L / 2)
    box(cx - hx - 0.1, cx + hx + 0.1, cy - hy - 0.1, cy + hy + 0.1, zr, zr + 0.18, 2)       # curb
    box(cx - hx, cx + hx, cy - hy, cy + hy, zr + 0.18, zr + H, 0)
    for k in (-1, 0, 1):
        fx, fy = (cx + k * 1.6, cy) if not rot else (cx, cy + k * 1.6)
        cyl(fx, fy, zr + H, 0.08, 0.72, 2); cyl(fx, fy, zr + H + 0.08, 0.02, 0.62, 1)
def ac(cx, cy, rot):                        # condenser unit with 2 fans
    L, W, H = 2.4, 1.2, 1.0
    hx, hy = (L / 2, W / 2) if not rot else (W / 2, L / 2)
    box(cx - hx, cx + hx, cy - hy, cy + hy, zr, zr + 0.12, 2)
    box(cx - hx + 0.05, cx + hx - 0.05, cy - hy + 0.05, cy + hy - 0.05, zr + 0.12, zr + H, 0)
    for k in (-1, 1):
        fx, fy = (cx + k * 0.58, cy) if not rot else (cx, cy + k * 0.58)
        cyl(fx, fy, zr + H, 0.05, 0.5, 2); cyl(fx, fy, zr + H + 0.05, 0.02, 0.42, 1)
def cap(cx, cy):                            # roof vent with a pyramid cap (like on the Emons roof)
    box(cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5, zr, zr + 0.15, 2)
    box(cx - 0.36, cx + 0.36, cy - 0.36, cy + 0.36, zr + 0.15, zr + 0.55, 0)
    box(cx - 0.55, cx + 0.55, cy - 0.55, cy + 0.55, zr + 0.6, zr + 0.68, 0)
    pyramid(cx, cy, zr + 0.68, 0.28, 0.55, 0)
rnd = random.Random(SEED); placed = []
def place(kind, count, L, W):
    got = 0
    for _ in range(3000):
        if got >= count: break
        rot = rnd.random() < 0.5 if kind != 'cap' else False
        hx, hy = (L / 2, W / 2) if not rot else (W / 2, L / 2)
        cx, cy = rnd.uniform(bx0 + hx, bx1 - hx), rnd.uniform(by0 + hy, by1 - hy)
        if any(abs(cx - px) < hx + qx + 2.5 and abs(cy - py) < hy + qy + 2.5 for px, py, qx, qy in placed): continue
        if not fits(cx, cy, hx, hy): continue
        placed.append((cx, cy, hx, hy)); got += 1
        if kind == 'ahu': ahu(cx, cy, rot)
        elif kind == 'ac': ac(cx, cy, rot)
        else: cap(cx, cy)
    return got
na = place('ahu', N_AHU, 5.4, 2.4); nc = place('ac', N_AC, 2.4, 1.2); nv = place('cap', N_CAP, 1.1, 1.1)
bm.to_mesh(hm); bm.free()
def principled(name, rgb, rough, metal):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m
hm.materials.append(principled('GD_hvac_body', (0.62, 0.63, 0.64), 0.38, 0.35))
hm.materials.append(principled('GD_hvac_grille', (0.02, 0.022, 0.025), 0.55, 0.2))
hm.materials.append(principled('GD_hvac_trim', (0.16, 0.17, 0.18), 0.5, 0.3))
for p in hm.polygons: p.use_smooth = False
ho = bpy.data.objects.new('roof_hvac', hm); coll_of(r).objects.link(ho)
bpy.ops.wm.save_mainfile()
print('[grandar] front: %d vertices hidden (ramp + 2 stripes), %d steps %.2f m high; roof x%.1f lighter, '
      'on it: %d big units, %d AC units, %d vents; saved' % (len(hide), n, zt - zg, LIGHTER, na, nc, nv))
