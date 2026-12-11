# STEP 4 of the yard upgrade: 3 flagpoles with GRANDAR-colour flags in front of the office (left of the stairs)
# and slim modern LED street lights along the yard edge, the staff parking and the office side.
# New objects: "gd_flags", "gd_lamps" (delete them to remove). Run again = rebuilt.
FLAGS = [(284.6, 31.3, 'logo'), (286.6, 31.3, 'logo'), (288.6, 31.3, 'logo')]   # white flags with the GD mark only (no name)
LAMPS = [  # (x, y, arm direction deg: 90 = towards the warehouse, -90 = towards the road)
    (252.0, -8.3, 90), (266.0, -8.3, 90), (280.0, -8.3, 90),      # front edge of the yard
    (293.6, 27.6, -90), (299.0, 27.0, -90),                        # staff parking
    (309.6, 30.0, 180), (309.6, 40.5, 180),                        # along the office side
]
import bpy, bmesh, math
from mathutils import Vector, Matrix
sc = bpy.context.scene
assert sc.get('gd_xmap'), 'expects the reshaped layout (reshape.py)'
for nm in ('gd_flags', 'gd_lamps'):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o)
def mat(name, rgb, rough, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        for k in ('Emission', 'Emission Color'):
            if k in b.inputs: b.inputs[k].default_value = (*rgb, 1)
        if 'Emission Strength' in b.inputs: b.inputs['Emission Strength'].default_value = emit
    m.use_backface_culling = False
    return m
g = next((o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.split('.')[0] == 'mesh_0'), None)
col = g.users_collection[0] if g and g.users_collection else sc.collection
def cyl(bm, p0, p1, r0, r1, slot, seg=12):
    d = p1 - p0
    m = Matrix.Translation((p0 + p1) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=d.length, matrix=m)
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = slot; f.smooth = True
def box(bm, c, size, slot, M=Matrix()):
    res = bmesh.ops.create_cube(bm, size=1.0)
    for v in res['verts']: v.co = M @ (Vector(c) + Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = slot
# ---------------- flags
logo = next((im for im in bpy.data.images if 'logo' in im.name.lower() and im.size[0] > 0), None)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
H, FW, FH = 9.0, 2.1, 1.4                       # pole height, flag width / height
MARK_W = 1.05                                   # GD mark width / logo image height (raise if the mark is cut, lower if letters show)
SL = {'gold': 2, 'grey': 3, 'logo': 4 if logo else 2}
for i, (x, y, kind) in enumerate(FLAGS):
    cyl(bm, Vector((x, y, 0)), Vector((x, y, 0.08)), 0.22, 0.22, 1)                  # base plate
    cyl(bm, Vector((x, y, 0.08)), Vector((x, y, H)), 0.06, 0.04, 0)                  # pole
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.08, matrix=Matrix.Translation((x, y, H + 0.05)))
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = 0; f.smooth = True
    NU, NV = 14, 6                                # gently waving flag, flying towards +x
    V = [[bm.verts.new((x + 0.06 + FW * u / NU,
                        y + 0.12 * math.sin(2.6 * u / NU * math.pi + i) * (u / NU),
                        H - 0.15 - FH + FH * v / NV - 0.08 * (u / NU) ** 2)) for v in range(NV + 1)] for u in range(NU + 1)]
    for u in range(NU):
        for v in range(NV):
            f = bm.faces.new((V[u][v], V[u + 1][v], V[u + 1][v + 1], V[u][v + 1])); f.material_index = SL[kind]; f.smooth = True
            for lp, (uu, vv) in zip(f.loops, ((u, v), (u + 1, v), (u + 1, v + 1), (u, v + 1))):
                lp[uvl].uv = (uu / NU, vv / NV)
me = bpy.data.meshes.new('gd_flags'); bm.to_mesh(me); bm.free()
me.materials.append(mat('GD_pole', (0.75, 0.76, 0.78), 0.25, 1.0))
me.materials.append(mat('GD_pole_base', (0.05, 0.05, 0.055), 0.5, 0.3))
me.materials.append(mat('GD_flag_gold', (0.78, 0.55, 0.12), 0.7))
me.materials.append(mat('GD_flag_grey', (0.32, 0.34, 0.36), 0.7))
if logo:                                          # white flag with only the GD mark (the left, square part of the logo image)
    m = mat('GD_flag_logo', (1, 1, 1), 0.7)
    nt = m.node_tree; b = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED')
    for nd in [n for n in nt.nodes if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]: nt.nodes.remove(nd)
    w, h = logo.size; mw = min(1.0, h / w * MARK_W)  # width of the mark in image coordinates
    sh = 0.7; sw = sh * FH / FW                       # mark takes 70 % of the flag height, kept square
    u0 = 0.5 - sw / 2; v0 = (1 - sh) / 2
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (mw / sw, 1 / sh, 1); mp.inputs['Location'].default_value = (-u0 * mw / sw, -v0 / sh, 0)
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = logo; tx.extension = 'CLIP'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = mw   # cut the name off
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.inputs['Color1'].default_value = (0.95, 0.95, 0.93, 1)
    nt.links.new(uvn.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], sep.inputs['Vector']); nt.links.new(sep.outputs['X'], lt.inputs[0])
    nt.links.new(tx.outputs['Alpha'], mul.inputs[0]); nt.links.new(lt.outputs['Value'], mul.inputs[1])
    nt.links.new(mul.outputs['Value'], mix.inputs['Fac']); nt.links.new(tx.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
    me.materials.append(m)
ob = bpy.data.objects.new('gd_flags', me); col.objects.link(ob)
# ---------------- street lights
bm = bmesh.new()
LH = 8.0
for x, y, ang in LAMPS:
    a = math.radians(ang); d = Vector((math.cos(a), math.sin(a), 0))
    p = Vector((x, y, 0))
    cyl(bm, p, p + Vector((0, 0, 0.5)), 0.16, 0.14, 1, 8)                        # foundation collar
    cyl(bm, p + Vector((0, 0, 0.5)), p + Vector((0, 0, LH)), 0.09, 0.055, 0)     # tapered pole
    tip = p + Vector((0, 0, LH)) + d * 1.3 + Vector((0, 0, 0.12))
    cyl(bm, p + Vector((0, 0, LH - 0.05)), tip, 0.04, 0.035, 0, 8)              # arm
    M = Matrix.Translation(tip + d * 0.35) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.radians(-5), 4, 'Y')
    box(bm, (0, 0, 0), (0.85, 0.32, 0.09), 0, M)                                 # LED head
    box(bm, (0, 0, -0.05), (0.75, 0.24, 0.015), 2, M)                            # glowing underside
me = bpy.data.meshes.new('gd_lamps'); bm.to_mesh(me); bm.free()
me.materials.append(mat('GD_lamp_body', (0.32, 0.33, 0.35), 0.35, 0.8))
me.materials.append(mat('GD_lamp_collar', (0.06, 0.06, 0.065), 0.5, 0.3))
me.materials.append(mat('GD_lamp_led', (1.0, 0.95, 0.85), 0.2, 0.0, 2.0))
ob = bpy.data.objects.new('gd_lamps', me); col.objects.link(ob)
bpy.ops.wm.save_mainfile()
print('[grandar] step 4: %d flagpoles (logo flag: %s) and %d street lights; saved' % (len(FLAGS), logo.name if logo else 'no logo image, plain flags', len(LAMPS)))
