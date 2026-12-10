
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
