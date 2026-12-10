# Fuller, more natural trees: every low-poly crown is replaced by a lumpy cluster of foliage balls
# with a leafy material (colour variation, soft light through the leaves, fine bump). Trunks stay.
FULL = 1.15        # crown size multiplier (1.0 = same as before)
DETAIL = 2         # 2 = light (good for an old Mac), 3 = nicer but heavy
import bpy, bmesh, random, math
import numpy as np
from mathutils import Vector, noise
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
src = bpy.data.objects.get('trees')
if not src: raise SystemExit('[grandar] no "trees" object - run extras.py first')
if bpy.data.objects.get('tree_crowns'): bpy.data.objects.remove(bpy.data.objects['tree_crowns'])
me = src.data
col = np.zeros(len(me.polygons) * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)[:, :3]
leafy = col[:, 1] > col[:, 2] * 1.25                  # green faces (bark is brown: red > green)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen, crowns, drop = set(), [], []
for f0 in bm.faces:
    if f0.index in seen or not leafy[f0.index]: continue
    st, isl = [f0], []; seen.add(f0.index)
    while st:
        f = st.pop(); isl.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen and leafy[g.index]: seen.add(g.index); st.append(g)
    P = [v.co for f in isl for v in f.verts]
    lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))); hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
    cc = (lo + hi) / 2
    if (Vector((cc.x, cc.y, 0)) - Vector((300, 40, 0))).length > 260: continue   # very far trees keep their old crowns
    crowns.append((cc, hi - lo)); drop += isl
bmesh.ops.delete(bm, geom=drop, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
if 'crowns' in src:                                   # crowns replaced on earlier runs + any found now
    q = list(src['crowns']); crowns = [(Vector(q[i:i + 3]), Vector(q[i + 3:i + 6])) for i in range(0, len(q), 6)] + crowns
src['crowns'] = [x for c, sz in crowns for x in (*c, *sz)]
# foliage clusters
rnd = random.Random(11); out = bmesh.new()
def ball(c, r, sub):
    vs = bmesh.ops.create_icosphere(out, subdivisions=sub, radius=r)['verts']
    seed = Vector((rnd.random() * 50, rnd.random() * 50, rnd.random() * 50))
    for v in vs:
        k = noise.noise(v.co * (1.2 / max(r, .3)) + seed) * 0.13 + noise.noise(v.co * (3 / max(r, .3)) + seed) * 0.03
        v.co = c + v.co * (1 + k)
FOCUS = Vector((300, 40, 0))     # only trees around the warehouse yard (what the camera sees) get new crowns
for c, s in crowns:
    r = max(s.x, s.y, s.z * .8) / 2 * FULL
    far = (Vector((c.x, c.y, 0)) - FOCUS).length > 130
    if r < 0.25: continue
    c = c.copy(); c.z += r * 0.1
    ball(c, r * 0.8, 1 if far else DETAIL)
    for i in range(0 if far else (4 if r > 1 else 2)):
        a = rnd.random() * 6.283; el = rnd.uniform(-0.2, 0.7)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))) * r * 0.55
        ball(c + d, r * rnd.uniform(0.5, 0.62), max(1, DETAIL - 1))
cm = bpy.data.meshes.new('mesh_tree_crowns'); out.to_mesh(cm); out.free()
cm.polygons.foreach_set('use_smooth', [True] * len(cm.polygons)); cm.update()
# leafy material: noise-mixed greens, a little light through the leaves, fine bump
m = bpy.data.materials.get('GD_foliage') or bpy.data.materials.new('GD_foliage'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], o.inputs['Surface'])
tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3
nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
ramp = nt.nodes.new('ShaderNodeValToRGB'); E = ramp.color_ramp.elements
E[0].color = (*lin(H('#56683a')), 1); E[1].color = (*lin(H('#93a463')), 1); E.new(0.5).color = (*lin(H('#73854a')), 1)
nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.75
for nm, v in (('Subsurface Weight', 0.15), ('Subsurface', 0.06)):
    if nm in b.inputs: b.inputs[nm].default_value = v
if 'Subsurface Color' in b.inputs: b.inputs['Subsurface Color'].default_value = (*lin(H('#9fb060')), 1)
if 'Subsurface Radius' in b.inputs: b.inputs['Subsurface Radius'].default_value = (0.3, 0.4, 0.1)
lz = nt.nodes.new('ShaderNodeTexNoise'); lz.inputs['Scale'].default_value = 5; lz.inputs['Detail'].default_value = 2
nt.links.new(tc.outputs['Object'], lz.inputs['Vector'])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; nt.links.new(lz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
cm.materials.append(m)
ob = bpy.data.objects.new('tree_crowns', cm); (src.users_collection[0]).objects.link(ob); ob.matrix_world = src.matrix_world.copy()
md = ob.modifiers.new('smooth', 'SUBSURF'); md.levels = 0; md.render_levels = 1
bpy.ops.wm.save_mainfile()
print('[grandar] fuller trees: %d crowns, %d faces' % (len(crowns), len(cm.polygons)))
