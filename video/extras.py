# GRANDAR scene extras: run inside the open Blender scene (keeps your own edits).
#  1) tree crowns, trunks and bushes become their own object, smoothed and subdivided
#  2) gardens by the office: planters with flowers, small round trees, a clipped hedge and a flower strip along the path
import bpy, bmesh, random, math
import numpy as np

def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
WX, WZ = 262, -26
P = lambda x, z: (x, -z)          # site coordinates (x, z) -> Blender (x, y)
paint = bpy.data.materials.get('GD_paint')
coll = bpy.data.collections.get('GRANDAR') or bpy.context.scene.collection

def face_colors(me):
    a = me.attributes.get('Col')
    if not a or a.domain != 'FACE': return None
    c = np.zeros(len(me.polygons) * 4, np.float32); a.data.foreach_get('color', c); return c.reshape(-1, 4)[:, :3]

# ---------------------------------------------------------------- 1) trees: split out, smooth, subdivide
TREE_HEX = ['#6e7d49', '#5c6b3c', '#7d8b52', '#66763f', '#7a5a46', '#5f7040', '#2e9c84', '#35a88e', '#278a75', '#3fb096', '#8a7a66']
if not bpy.data.objects.get('trees') and not bpy.data.meshes.get('mesh_0t'):
    world = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.startswith('mesh_0') and o.data.name != 'mesh_0t']
    if world:
        src = world[0]; me = src.data; fc = face_colors(me)
        if fc is not None:
            T = np.array([lin(H(h)) for h in TREE_HEX])
            sel = (np.abs(fc[:, None, :] - T[None]).max(2) < 0.01).any(1)
            co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            ls = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', ls)
            lt = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', lt)
            lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
            idx = np.nonzero(sel)[0]; faces = [lv[ls[i]:ls[i] + lt[i]].tolist() for i in idx]
            used = sorted({v for f in faces for v in f}); remap = {v: k for k, v in enumerate(used)}
            tm = bpy.data.meshes.new('mesh_trees'); tm.from_pydata(co[used].tolist(), [], [[remap[v] for v in f] for f in faces])
            colors = fc[sel]
            a = tm.attributes.new('Col', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.concatenate([colors, np.ones((len(colors), 1))], 1).astype(np.float32).ravel())
            for nm in ('rough', 'coat', 'metal', 'emit'):
                b = tm.attributes.new(nm, 'FLOAT', 'FACE'); b.data.foreach_set('value', np.full(len(colors), 0.6 if nm == 'rough' else 0.0, np.float32))
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            if paint: tm.materials.append(paint)
            # remove the tree faces from the world mesh
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if sel[f.index]], context='FACES_ONLY')
            bm.to_mesh(me); bm.free(); me.update()
            ob = bpy.data.objects.new('trees', tm); coll.objects.link(ob); ob.matrix_world = src.matrix_world.copy()
            tm.polygons.foreach_set('use_smooth', [True] * len(tm.polygons)); tm.update()
            md = ob.modifiers.new('smooth', 'SUBSURF'); md.levels = 1; md.render_levels = 2
            print('[grandar] trees split and smoothed:', len(tm.polygons), 'faces')

# ---------------------------------------------------------------- 2) gardens
if not bpy.data.objects.get('gardens'):
    rnd = random.Random(7)
    FL = [H(h) for h in ('#f2c84b', '#f6f3ea', '#e9a23b', '#f4e4a6', '#e8b4a0')]
    SOIL, PLN, HED, LEAF, BARK = H('#5e4e3e'), H('#d9d4c8'), H('#5f7040'), [H('#6e7d49'), H('#7d8b52'), H('#66763f')], H('#7a5a46')
    hard, soft = bmesh.new(), bmesh.new(); CH, CS = [], []
    def box(bm, cl, x, z, w, d, y0, h, c):
        r = bmesh.ops.create_cube(bm, size=1.0)['verts']
        for v in r: v.co.x = x + v.co.x * w; v.co.y = -z + v.co.y * d; v.co.z = y0 + (v.co.z + 0.5) * h
        cl.extend([c] * 6)
    def ball(x, z, y, r, c):
        g = bmesh.ops.create_icosphere(soft, subdivisions=1, radius=r)['verts']
        for v in g: v.co.x += x; v.co.y += -z; v.co.z += y
        CS.extend([c] * 20)
    def tree(x, z, h):
        box(soft, CS, x, z, .28, .28, 0, h * .55, BARK)
        c = rnd.choice(LEAF); ball(x, z, h * .62, h * .3, c); ball(x + .5, z + .3, h * .5, h * .2, c)
    def bed(x, z, w, d):
        box(hard, CH, x, z, w, d, 0, .5, PLN)
        for _ in range(round(w * d * 4)):
            fx, fz = x + (rnd.random() - .5) * (w - .5), z + (rnd.random() - .5) * (d - .5)
            box(soft, CS, fx, fz, .26, .26, .5, .2 + rnd.random() * .2, HED if rnd.random() < .35 else rnd.choice(FL))
    for k in range(5):
        bed(WX + 58 + k * 7, WZ - 41.5, 4.6, 2.4)
        if k % 2 == 0: tree(WX + 58 + k * 7, WZ - 41.5, 4.4 + rnd.random() * 1.2)
    for k in range(4):
        bed(WX + 90, WZ - 54 + k * 6.5, 2.4, 4.6); tree(WX + 90, WZ - 54 + k * 6.5 + 3.2, 4 + rnd.random())
    ccx, ccz = WX + 46, WZ - 10 + 40
    q = lambda r, a: (ccx + r * math.sin(a), ccz - r * math.cos(a))
    for i in range(46):
        x, z = q(31.2, (i + .5) / 46 * math.pi / 2); box(soft, CS, x, z, 1.25, 1.25, 0, .95, HED)
    for i in range(160):
        x, z = q(32.6 + rnd.random() * 1.6, rnd.random() * math.pi / 2); box(soft, CS, x, z, .3, .3, 0, .25 + rnd.random() * .25, HED if rnd.random() < .3 else rnd.choice(FL))
    for i in range(6):
        x, z = q(35.5, (i + .5) / 6 * math.pi / 2); tree(x, z, 5 + rnd.random() * 2)
    for name, bm, cl, sub in (('gardens', hard, CH, 0), ('gardens_soft', soft, CS, 2)):
        me = bpy.data.meshes.new('mesh_' + name); bm.to_mesh(me); bm.free()
        cl = np.array([lin(c) for c in cl], np.float32)[:len(me.polygons)]
        a = me.attributes.new('Col', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.concatenate([cl, np.ones((len(cl), 1), np.float32)], 1).ravel())
        for nm in ('rough', 'coat', 'metal', 'emit'):
            b = me.attributes.new(nm, 'FLOAT', 'FACE'); b.data.foreach_set('value', np.full(len(cl), 0.55 if nm == 'rough' else 0.0, np.float32))
        if paint: me.materials.append(paint)
        ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
        if sub:
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()
            md = ob.modifiers.new('smooth', 'SUBSURF'); md.levels = 1; md.render_levels = sub
        else:
            md = ob.modifiers.new('bevel', 'BEVEL'); md.width = 0.05; md.segments = 2
    print('[grandar] gardens added')
print('[grandar] extras done')
