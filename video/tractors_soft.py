# Softer tractors: champagne gold instead of deep gold, light metallic. Tune the 3 values and run again.
GOLD = '#d2b277'      # cab colour for the gold tractors (e.g. '#c9a35a' deeper, '#ddc69a' lighter)
METAL = 0.35          # 0 = plain paint, 1 = full metal
ROUGH = 0.3           # 0.1 glossy mirror ... 0.4 soft satin
import bpy
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
g = lin(H(GOLD)); n = 0
for ob in bpy.data.objects:
    if ob.name.startswith('tractor_'):
        r, gg, b, _ = ob.color
        if r > gg * 1.15 and gg > b * 1.3: ob.color = (*g, 1.0); n += 1     # only the gold ones
m = bpy.data.materials.get('GD_tractor')
if m:
    for x in m.node_tree.nodes:
        if x.type == 'MATH' and x.operation == 'MULTIPLY' and any(l.to_socket.name == 'Metallic' or (l.to_node.type == 'MATH' and l.to_node.operation == 'MAXIMUM') for l in x.outputs[0].links):
            x.inputs[1].default_value = METAL
        if x.type == 'MATH' and x.operation == 'MULTIPLY_ADD': x.inputs[2].default_value = ROUGH
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    if not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value = ROUGH
print('[grandar] tractors softened:', n, 'gold cabs ->', GOLD)
