# Wall logo in the real GRANDAR colours: G in warm tan, D and the word GRANDAR in grey-teal (satin, slightly metallic)
TAN, TEAL = '#c4a57c', '#7e9596'
import bpy
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def mat(name, hexc, metal, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*lin(H(hexc)), 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for nm in ('Coat Weight', 'Clearcoat'):
        if nm in b.inputs: b.inputs[nm].default_value = 0.6
    return m
tan, teal = mat('GD_logo_tan', TAN, 0.6, 0.28), mat('GD_logo_teal', TEAL, 0.25, 0.32)
parts = [o for o in bpy.data.objects if o.type == 'CURVE' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith(('GD_logo3d', 'GD_logo_tan', 'GD_logo_teal'))]
def bb(o):
    P = [o.matrix_world @ __import__('mathutils').Vector(c) for c in o.bound_box]; xs = [p.x for p in P]
    return min(xs), max(xs)
if len(parts) >= 3:
    parts.sort(key=lambda o: bb(o)[1] - bb(o)[0])          # widest = the word
    word = parts[-1]; mono = sorted(parts[:-1], key=lambda o: sum(bb(o)) / 2)
    for o, m in ((mono[0], tan), (word, teal), *[(x, teal) for x in mono[1:]]):
        o.data.materials.clear(); o.data.materials.append(m)
    print('[grandar] logo recoloured: G tan, D + GRANDAR grey-teal')
else:
    print('[grandar] 3D logo not found, found', len(parts), 'parts')
