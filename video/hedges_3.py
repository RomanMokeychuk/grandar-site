# Clipped hedges (like boxwood / privet in front of modern offices) + 2 topiary balls in graphite planters
# at the foot of the entrance stairs. Replaces the old trees and lawn (gd_trees_1 / gd_lawn_1 are removed).
#  - low hedge along the front of the entrance landing, right of the stairs
#  - hedge along the office side wall
# New object: "gd_hedges" (delete it to remove). Run again = rebuilt.
SEED = 5
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
sc = bpy.context.scene
assert sc.get('gd_xmap'), 'expects the reshaped layout (reshape.py)'
for nm in ('gd_hedges', 'gd_trees_1', 'gd_lawn_1'):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o)
rnd = random.Random(SEED)
HEDGES = [  # (x0, x1, y0, y1, height)
    (295.6, 305.3, 32.62, 33.36, 0.85),     # in front of the landing, right of the stairs
    (306.2, 307.05, 33.7, 68.2, 1.1),       # along the whole office side wall
    (284.0, 289.8, 34.6, 35.35, 0.85),      # along the office front, left of the stairs
    (308.6, 322.0, 28.4, 29.2, 0.9),        # front edge of the plaza right of the office
    (283.0, 290.0, 26.1, 26.8, 0.7),        # behind the 4-bay parking
]
TOPIARY = [  # (x, y, kind 'ball'/'cone', in a planter?)
    (290.55, 30.75, 'ball', True), (295.2, 30.75, 'ball', True),            # foot of the stairs
    # in front of the side hedge, along the whole office
    (308.1, 35.6, 'cone', False),
    (308.1, 38.8, 'ball', False),
    (308.1, 42.0, 'cone', False),
    (308.1, 45.2, 'ball', False),
    (308.1, 48.4, 'cone', False),
    (308.1, 51.6, 'ball', False),
    (308.1, 54.8, 'cone', False),
    (308.1, 58.0, 'ball', False),
    (308.1, 61.2, 'cone', False),
    (308.1, 64.4, 'ball', False),
    (308.1, 67.6, 'cone', False),
    (311.0, 30.4, 'ball', False), (314.5, 30.4, 'cone', False),            # behind the plaza hedge
    (318.0, 30.4, 'ball', False), (321.0, 30.4, 'cone', False),
    (284.2, 27.6, 'ball', True), (288.8, 27.6, 'ball', True),              # behind the 4-bay parking
]
bm = bmesh.new()
def rounded_box(cx, cy, z0, sx, sy, sz, r, slot, cuts=18, jitter=0.0):
    """subdivided cube pushed into a rounded box, with a little leafy unevenness"""
    tb = bmesh.new()                         # built in its own bmesh, then appended to the main one
    bmesh.ops.create_cube(tb, size=1.0)
    bmesh.ops.subdivide_edges(tb, edges=tb.edges[:], cuts=cuts, use_grid_fill=True)
    allv = tb.verts[:]
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    core = Vector((max(0, hx - r), max(0, hy - r), max(0, hz - r)))
    for v in allv:
        q = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        c = Vector((max(-core.x, min(core.x, q.x)), max(-core.y, min(core.y, q.y)), max(-core.z, min(core.z, q.z))))
        d = q - c
        n = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))
        p = c + n * (r + rnd.uniform(-jitter, jitter))
        v.co = Vector((cx, cy, z0 + hz)) + p
    for f in tb.faces: f.material_index = slot
    tmp = bpy.data.meshes.new('gd_tmp'); tb.to_mesh(tmp); tb.free()
    bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
def hedge(x0, x1, y0, y1, h):
    along_x = (x1 - x0) >= (y1 - y0)
    L = (x1 - x0) if along_x else (y1 - y0); W = (y1 - y0) if along_x else (x1 - x0)
    n = max(1, round(L / 1.25)); step = L / n
    for i in range(n):                       # trimmed modules, slightly overlapping, tiny height variation
        c = (x0 if along_x else y0) + step * (i + 0.5)
        hh = h * rnd.uniform(0.97, 1.03)
        if along_x: rounded_box(c, (y0 + y1) / 2, 0.0, step + 0.12, W, hh, 0.16, 0)
        else:       rounded_box((x0 + x1) / 2, c, 0.0, W, step + 0.12, hh, 0.16, 0)
def topiary(x, y, kind, planter):
    z = 0.0
    if planter:
        rounded_box(x, y, 0.0, 0.85, 0.85, 0.55, 0.03, 1, cuts=2, jitter=0.0)        # graphite planter
        rounded_box(x, y, 0.5, 0.72, 0.72, 0.06, 0.01, 2, cuts=2, jitter=0.0)        # soil
        z = 0.52
    tb = bmesh.new()                         # built in its own bmesh, then appended
    if kind == 'ball':
        bmesh.ops.create_icosphere(tb, subdivisions=4, radius=0.5, matrix=Matrix.Translation((x, y, z + 0.5)))
    else:                                    # clipped cone
        h = 1.6
        bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=40, radius1=0.5, radius2=0.04, depth=h,
                              matrix=Matrix.Translation((x, y, z + h / 2)))
        side = [e for e in tb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5]
        bmesh.ops.subdivide_edges(tb, edges=side, cuts=20)
    for f in tb.faces: f.material_index = 0
    tmp = bpy.data.meshes.new('gd_tmp'); tb.to_mesh(tmp); tb.free()
    bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
for hdg in HEDGES: hedge(*hdg)
for t in TOPIARY: topiary(*t)
me = bpy.data.meshes.new('gd_hedges'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = p.material_index == 0
def hedge_mat():                             # leafy look: noise-driven colour + bump
    m = bpy.data.materials.get('GD_hedge') or bpy.data.materials.new('GD_hedge'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    ramp = nt.nodes.new('ShaderNodeValToRGB'); bump = nt.nodes.new('ShaderNodeBump')
    nz.inputs['Scale'].default_value = 60.0; nz.inputs['Detail'].default_value = 8.0
    ramp.color_ramp.elements[0].color = (0.012, 0.045, 0.01, 1); ramp.color_ramp.elements[1].color = (0.07, 0.19, 0.035, 1)
    bump.inputs['Strength'].default_value = 0.6; bump.inputs['Distance'].default_value = 0.05
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.15
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 0.85
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color1']); nt.links.new(ao.outputs['AO'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.8
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m
me.materials.append(hedge_mat())
me.materials.append(mat('GD_planter', (0.035, 0.037, 0.04), 0.45, 0.3))
me.materials.append(mat('GD_soil', (0.05, 0.03, 0.02), 0.95))
g = next((o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.split('.')[0] == 'mesh_0'), None)
col = g.users_collection[0] if g and g.users_collection else sc.collection
ob = bpy.data.objects.new('gd_hedges', me); col.objects.link(ob)
tex = bpy.data.textures.get('GD_leaves') or bpy.data.textures.new('GD_leaves', 'CLOUDS')
tex.noise_scale = 0.07; tex.noise_depth = 3; tex.noise_basis = 'VORONOI_F1'
dm = ob.modifiers.new('leafy', 'DISPLACE'); dm.texture = tex; dm.texture_coords = 'LOCAL'
dm.strength = 0.09; dm.mid_level = 0.6; dm.vertex_group = 'gd_leafy'
vg = ob.vertex_groups.new(name='gd_leafy')     # only the greenery bumps, not the planters
vg.add([i for p in me.polygons if p.material_index == 0 for i in p.vertices], 1.0, 'REPLACE')
bpy.ops.wm.save_mainfile()
print('[grandar] clipped hedges: %d rows + %d topiaries; saved' % (len(HEDGES), len(TOPIARY)))
