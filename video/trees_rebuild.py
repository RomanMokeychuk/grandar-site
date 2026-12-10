# Clean rebuild of all trees: one tidy, full crown on top of every trunk (main ball + soft side clusters),
# all earlier crown attempts and leftover pointed pieces are removed. Safe to run again.
SIZE = 1.0         # crown size multiplier
import bpy, bmesh, random, math
import numpy as np
from mathutils import Vector, noise
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
old = bpy.data.objects.get('tree_crowns')
if old: bpy.data.objects.remove(old)
trunks = []
for ob in [o for o in bpy.data.objects if o.type == 'MESH' and 'Col' in o.data.attributes and o.data.attributes['Col'].domain == 'FACE' and o.data.name.startswith(('mesh_0', 'mesh_trees'))]:
    me = ob.data; k = len(me.polygons)
    col = np.zeros(k * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)[:, :3]
    cen = np.zeros(k * 3, np.float32); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
    green = (col[:, 1] > col[:, 0] * 1.05) & (col[:, 1] > col[:, 2] * 1.15) & (cen[:, 2] > 1.2)      # any leftover crown pieces
    brown = (col[:, 0] > col[:, 1] * 1.12) & (col[:, 1] > col[:, 2] * 1.05) & (col.max(1) < 0.4)     # bark
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set()
    for f0 in bm.faces:
        if f0.index in seen or not brown[f0.index]: continue
        st, isl = [f0], []; seen.add(f0.index)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen and brown[g.index]: seen.add(g.index); st.append(g)
        P = [ob.matrix_world @ v.co for f in isl for v in f.verts]
        lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))); hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
        if hi.z - lo.z > 0.9 and max(hi.x - lo.x, hi.y - lo.y) < 3.5 and lo.z < 0.6: trunks.append((lo, hi))
    drop = [f for f in bm.faces if green[f.index]]
    if drop: bmesh.ops.delete(bm, geom=drop, context='FACES')
    loose = [e for e in bm.edges if not e.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='EDGES')
    bm.to_mesh(me); bm.free(); me.update()
# merge trunk pieces of the same tree (branches can be separate islands)
trees = []
for lo, hi in sorted(trunks, key=lambda t: t[0].z):
    c = (lo + hi) / 2
    for t in trees:
        if (t['c'].xy - c.xy).length < 1.5: t['lo'] = Vector(map(min, t['lo'], lo)); t['hi'] = Vector(map(max, t['hi'], hi)); break
    else: trees.append({'c': c, 'lo': lo.copy(), 'hi': hi.copy()})
rnd = random.Random(5); out = bmesh.new(); FOCUS = Vector((290, 30))
def ball(c, r, sub):
    vs = bmesh.ops.create_icosphere(out, subdivisions=sub, radius=r)['verts']; s = Vector((rnd.random() * 90, rnd.random() * 90, rnd.random() * 90))
    for v in vs: v.co = c + v.co * (1 + noise.noise(v.co * (1.1 / r) + s) * 0.09)
for t in trees:
    lo, hi = t['lo'], t['hi']; h = hi.z - lo.z; base = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z))
    r = max(1.3, min(3.4, h * 0.5)) * SIZE; near = (base.xy - FOCUS).length < 140; sub = 3 if near else 2
    c = base + Vector((0, 0, r * 0.45)); ball(c, r * 0.82, sub)
    n = 5 if near else 3; a0 = rnd.random() * 6.283
    for i in range(n):
        a = a0 + i * 6.283 / n + rnd.uniform(-.3, .3)
        ball(c + Vector((math.cos(a) * r * .5, math.sin(a) * r * .5, rnd.uniform(-.35, .1) * r)), r * rnd.uniform(.5, .6), sub - 1)
    ball(c + Vector((rnd.uniform(-.2, .2) * r, rnd.uniform(-.2, .2) * r, r * .5)), r * .5, sub - 1)
cm = bpy.data.meshes.new('mesh_tree_crowns'); out.to_mesh(cm); out.free()
cm.polygons.foreach_set('use_smooth', [True] * len(cm.polygons)); cm.update()
m = bpy.data.materials.get('GD_foliage')
if not m:
    m = bpy.data.materials.new('GD_foliage'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], o.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); ramp = nt.nodes.new('ShaderNodeValToRGB'); E = ramp.color_ramp.elements
    E[0].color = (*lin(H('#56683a')), 1); E[1].color = (*lin(H('#93a463')), 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.75
cm.materials.append(m)
coll = bpy.data.collections.get('GRANDAR') or bpy.context.scene.collection
ob = bpy.data.objects.new('tree_crowns', cm); coll.objects.link(ob)
md = ob.modifiers.new('smooth', 'SUBSURF'); md.levels = 0; md.render_levels = 1
src = bpy.data.objects.get('trees')
if src and 'crowns' in src: del src['crowns']
bpy.ops.wm.save_mainfile()
print('[grandar] trees rebuilt: %d trees, %d faces, saved' % (len(trees), len(cm.polygons)))
