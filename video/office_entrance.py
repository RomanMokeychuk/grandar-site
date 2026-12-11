# Office: removes the side entrance (gold portal, dark canopy, side door, bollards) and puts a new entrance door
# in the front glass facade, above the stairs/ramp. Reversible: the old portal is only hidden (Mask modifier
# "hide_portal" on the warehouse), the new door is the object "office_door". Run again to move the door.
DOOR_AT = 0.27        # where along the front glass the door is (0 = left edge, 1 = right edge)
DOOR_W, DOOR_H = 3.2, 3.3
import bpy, bmesh
from mathutils import Vector
wh = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.startswith('mesh_2') and max(o.dimensions) > 50]
assert wh, 'warehouse model not found'
w = wh[0]; me = w.data; mw = w.matrix_world
P = [mw @ v.co for v in me.vertices]
top = max(p.z for p in P)
office = [p for p in P if p.z > top - 1.5]
ox0, ox1 = min(p.x for p in office), max(p.x for p in office)
# ---- 1. hide the side portal: small low pieces standing at / beyond the office's side wall
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
seen = set(); hide = set()
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; isl = []; seen.add(f.index)
    while st:
        g = st.pop(); isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    vs = {v for q in isl for v in q.verts}; W = [mw @ v.co for v in vs]
    if min(p.x for p in W) > ox1 - 1.6 and max(p.z for p in W) < 7.2 and max(p.y for p in W) - min(p.y for p in W) < 9.0 \
       and max(p.x for p in W) - min(p.x for p in W) < 9.0:
        hide |= {v.index for v in vs}
bm.free()
vg = w.vertex_groups.get('gd_portal_hidden') or w.vertex_groups.new(name='gd_portal_hidden')
vg.remove(list(range(len(me.vertices))))
if hide: vg.add(list(hide), 1.0, 'REPLACE')
md = w.modifiers.get('hide_portal') or w.modifiers.new('hide_portal', 'MASK')
md.vertex_group = 'gd_portal_hidden'; md.invert_vertex_group = True
try:
    with bpy.context.temp_override(object=w, active_object=w):
        bpy.ops.object.modifier_move_to_index(modifier='hide_portal', index=0)
except Exception: pass
# ---- 2. the front glass of the office (the face towards the yard)
low = [p for p in P if ox0 + 0.5 < p.x < ox1 - 0.5 and p.z < 8]
fy = min(p.y for p in low)                                            # front face line
glass = [p for p in low if abs(p.y - fy) < 0.4]
gx0, gx1 = min(p.x for p in glass), max(p.x for p in glass)
cx = gx0 + (gx1 - gx0) * DOOR_AT
# ground level at the door (top of the steps/landing in front of it), from the ground model
ground = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.startswith('mesh_0') and max(o.dimensions) > 50]
z0 = 0.0
if ground:
    g = ground[0]; gm = g.matrix_world
    zs = [(gm @ v.co).z for v in g.data.vertices if abs((gm @ v.co).x - cx) < 1.6 and fy - 3.0 < (gm @ v.co).y < fy + 0.2]
    zs = [z for z in zs if z < 2.0]
    if zs: z0 = max(zs)
# ---- 3. build the door: gold frame + dark glass leaves with a centre line + small gold canopy + handles
old = bpy.data.objects.get('office_door')
if old: bpy.data.objects.remove(old)
dm = bpy.data.meshes.new('office_door'); bm = bmesh.new()
mat_slots = []
def box(x0, x1, y0, y1, za, zb, slot):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, za if v.co.z < 0 else zb))
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = slot
y = fy - 0.02; hw = DOOR_W / 2; fr = 0.22
box(cx - hw - fr, cx - hw, y - 0.25, y, z0, z0 + DOOR_H + fr, 0)          # left post
box(cx + hw, cx + hw + fr, y - 0.25, y, z0, z0 + DOOR_H + fr, 0)          # right post
box(cx - hw - fr, cx + hw + fr, y - 0.25, y, z0 + DOOR_H, z0 + DOOR_H + fr, 0)   # lintel
box(cx - hw - 0.6, cx + hw + 0.6, y - 1.4, y, z0 + DOOR_H + fr, z0 + DOOR_H + fr + 0.18, 0)   # canopy
box(cx - hw, cx + hw, y - 0.12, y - 0.06, z0, z0 + DOOR_H, 1)            # glass leaves
box(cx - 0.03, cx + 0.03, y - 0.16, y - 0.05, z0, z0 + DOOR_H, 0)         # centre line
for s in (-1, 1): box(cx + s * 0.12 - 0.02, cx + s * 0.12 + 0.02, y - 0.22, y - 0.12, z0 + 0.9, z0 + 1.9, 2)   # handles
bm.to_mesh(dm); bm.free()
# materials: gold = exactly the office paint; glass = dark glossy; handles = steel
def principled(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
A = {k: me.attributes[k] for k in ('Col', 'rough', 'coat', 'metal', 'emit') if k in me.attributes and me.attributes[k].domain == 'FACE'}
gold_idx = None
if 'Col' in A:
    best = {}
    for p in me.polygons:
        if (mw @ p.center).z > top - 3.0:
            c = tuple(round(x, 3) for x in A['Col'].data[p.index].color[:3])
            if c[0] > c[2] * 2: best.setdefault(c, []).append(p.index)
    if best: gold_idx = max(best.values(), key=len)[0]
if gold_idx is not None:
    dm.materials.append(me.materials[me.polygons[gold_idx].material_index])
    for k, a in A.items():
        na = dm.attributes.new(k, a.data_type, 'FACE')
        for p in dm.polygons:
            src = a.data[gold_idx]
            if k == 'Col':
                na.data[p.index].color = src.color if p.material_index == 0 else ((0.02, 0.03, 0.04, 1) if p.material_index == 1 else (0.6, 0.6, 0.6, 1))
            else:
                na.data[p.index].value = src.value if p.material_index == 0 else (0.05 if k == 'rough' else (0.9 if k == 'metal' and p.material_index == 2 else 0.0))
    for p in dm.polygons: p.material_index = 0         # one material, colours per face
else:
    dm.materials.append(principled('GD_door_gold', (0.658, 0.33, 0.036), 0.4))
    dm.materials.append(principled('GD_door_glass', (0.02, 0.03, 0.045), 0.05))
    dm.materials.append(principled('GD_door_steel', (0.6, 0.6, 0.6), 0.25, 1.0))
ob = bpy.data.objects.new('office_door', dm)
(w.users_collection[0] if w.users_collection else bpy.context.scene.collection).objects.link(ob)
bpy.ops.wm.save_mainfile()
print('[grandar] side portal hidden (%d vertices); new entrance door at x %.1f, floor %.2f m, in the front glass %.1f..%.1f; saved'
      % (len(hide), cx, z0, gx0, gx1))
