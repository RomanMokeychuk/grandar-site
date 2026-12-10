# Trailers back to ordinary paint (no metal), wheel rims stay chrome; tractors get a stronger metallic paint.
import bpy
import numpy as np
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
RIMS = np.array([lin(H(h)) for h in ('#c4c8ca', '#9aa1a4', '#d5d9dd')])
NAMES = ['mesh_%d' % i for i in (25, 28, 34, 37, 41, 42, 43, 44, 53, 54, 55, 56)]
n = 0
for me in bpy.data.meshes:
    if me.name not in NAMES or 'Col' not in me.attributes: continue
    k = len(me.polygons); col = np.zeros(k * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)[:, :3]
    rim = (np.abs(col[:, None, :] - RIMS[None]).max(2) < 0.02).any(1); body = (col.max(1) > 0.12) & ~rim
    for nm, v in (('metal', 0.0), ('rough', 0.38), ('coat', 0.35)):
        if nm not in me.attributes: me.attributes.new(nm, 'FLOAT', 'FACE')
        cur = np.zeros(k, np.float32); me.attributes[nm].data.foreach_get('value', cur); cur[body] = v; me.attributes[nm].data.foreach_set('value', cur)
    me.update(); n += 1
print('[grandar] trailers back to plain paint:', n)
m = bpy.data.materials.get('GD_tractor')
if m:
    for x in m.node_tree.nodes:                       # the node that scales the paint mask into Metallic
        if x.type == 'MATH' and x.operation == 'MULTIPLY' and any(l.to_socket.name == 'Metallic' or (l.to_node.type == 'MATH' and l.to_node.operation == 'MAXIMUM') for l in x.outputs[0].links):
            x.inputs[1].default_value = 0.95
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    if not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value = 0.18
    for x in m.node_tree.nodes:
        if x.type == 'MATH' and x.operation == 'MULTIPLY_ADD': x.inputs[2].default_value = 0.18
    print('[grandar] tractors: stronger metallic paint')
