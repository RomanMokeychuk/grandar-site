# Mirror-chrome wheel rims: on trailers (rim/hub faces) and on the textured tractors (light-grey parts low on the truck: rims, tanks, steps)
import bpy
import numpy as np
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
RIMS = np.array([lin(H(h)) for h in ('#c4c8ca', '#9aa1a4', '#d5d9dd')])
n = 0
for me in bpy.data.meshes:
    if 'Col' not in me.attributes or me.attributes['Col'].domain != 'FACE': continue
    k = len(me.polygons); col = np.zeros(k * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)[:, :3]
    rim = (np.abs(col[:, None, :] - RIMS[None]).max(2) < 0.02).any(1)
    if not rim.any() or me.name.startswith(('mesh_0', 'mesh_2', 'mesh_47', 'mesh_trees', 'mesh_gardens')): continue
    for nm, v in (('metal', 1.0), ('rough', 0.05), ('coat', 1.0)):
        if nm not in me.attributes: me.attributes.new(nm, 'FLOAT', 'FACE')
        cur = np.zeros(k, np.float32); me.attributes[nm].data.foreach_get('value', cur); cur[rim] = v; me.attributes[nm].data.foreach_set('value', cur)
    me.update(); n += 1
print('[grandar] chrome rims on', n, 'meshes')

m = bpy.data.materials.get('GD_tractor')
if m and not m.node_tree.nodes.get('chrome_mask'):
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); hsv = next(x for x in N if x.type == 'SEPARATE_COLOR')
    tc = N.new('ShaderNodeTexCoord'); xyz = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], xyz.inputs[0])
    def mr(src, a, b_, lo=0.0, hi=1.0):
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = a, b_
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = lo, hi; L.new(src, r.inputs['Value']); return r.outputs['Result']
    def mul(a, b_):
        x = N.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; L.new(a, x.inputs[0]); L.new(b_, x.inputs[1]); return x.outputs[0]
    low = mr(xyz.outputs['Z'], 0.95, 1.15, 1.0, 0.0)            # wheel height and below
    grey = mr(hsv.outputs[1], 0.06, 0.2, 1.0, 0.0)               # not coloured
    lit = mr(hsv.outputs[2], 0.06, 0.18, 0.0, 1.0)               # not black rubber
    cm = mul(mul(low, grey), lit); cm.node.name = 'chrome_mask'
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    old = b.inputs['Metallic'].links[0].from_socket if b.inputs['Metallic'].is_linked else None
    if old: L.new(old, mx.inputs[0])
    else: mx.inputs[0].default_value = b.inputs['Metallic'].default_value
    L.new(cm, mx.inputs[1]); L.new(mx.outputs[0], b.inputs['Metallic'])
    ro = N.new('ShaderNodeMath'); ro.operation = 'MULTIPLY_ADD'; L.new(cm, ro.inputs[0]); ro.inputs[1].default_value = -0.25; ro.inputs[2].default_value = 0.3
    L.new(ro.outputs[0], b.inputs['Roughness'])
    print('[grandar] chrome on tractor wheels')
