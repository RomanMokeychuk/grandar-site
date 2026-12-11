# Makes the GRANDAR sign on the office stand out from the dark glass:
#  * the letters and the G-monogram glow softly in their own brand colours;
#  * a light, softly glowing sign board (light-box) sits behind them, a little bigger than the sign.
# Run after logo_to_office.py. Run again to change the numbers.
LETTER_GLOW = 1.6      # glow of the letters (0 = none)
BOARD_GLOW = 0.0       # glow of the board behind (0 = plain board)
BOARD_COLOR = (0.658, 0.330, 0.036)   # office gold #D49B35 (linear)
MARGIN = 0.7           # board is this much bigger than the sign on each side (m)
import bpy
from mathutils import Vector
parts = [o for o in bpy.data.objects if o.type == 'CURVE' and o.data.materials and o.data.materials[0] and
         o.data.materials[0].name.startswith(('GD_logo3d', 'GD_logo_tan', 'GD_logo_teal'))]
assert parts, '3D logo not found'
for m in {o.data.materials[0] for o in parts}:
    m.use_nodes = True
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    col = b.inputs['Base Color'].default_value
    for k in ('Emission', 'Emission Color'):
        if k in b.inputs: b.inputs[k].default_value = (col[0], col[1], col[2], 1)
    if 'Emission Strength' in b.inputs: b.inputs['Emission Strength'].default_value = LETTER_GLOW
# board behind the sign
Q = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
x0, x1 = min(q.x for q in Q) - MARGIN, max(q.x for q in Q) + MARGIN
z0, z1 = min(q.z for q in Q) - MARGIN, max(q.z for q in Q) + MARGIN
yb = max(q.y for q in Q) + 0.02
old = bpy.data.objects.get('logo_board')
if old: bpy.data.objects.remove(old)
me = bpy.data.meshes.new('logo_board')
me.from_pydata([(x0, yb, z0), (x1, yb, z0), (x1, yb + 0.12, z0), (x0, yb + 0.12, z0),
                (x0, yb, z1), (x1, yb, z1), (x1, yb + 0.12, z1), (x0, yb + 0.12, z1)], [],
               [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (0, 3, 2, 1)])
mat = bpy.data.materials.get('GD_logo_board') or bpy.data.materials.new('GD_logo_board'); mat.use_nodes = True
b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (*BOARD_COLOR, 1); b.inputs['Roughness'].default_value = 0.4
if 'Metallic' in b.inputs: b.inputs['Metallic'].default_value = 0.0
for k in ('Emission', 'Emission Color'):
    if k in b.inputs: b.inputs[k].default_value = (*BOARD_COLOR, 1)
if 'Emission Strength' in b.inputs: b.inputs['Emission Strength'].default_value = BOARD_GLOW
me.materials.append(mat)
ob = bpy.data.objects.new('logo_board', me)
(parts[0].users_collection[0] if parts[0].users_collection else bpy.context.scene.collection).objects.link(ob)
bpy.ops.wm.save_mainfile()
print('[grandar] sign glows (letters %.1f, board %.1f), board %.1f x %.1f m; saved' % (LETTER_GLOW, BOARD_GLOW, x1 - x0, z1 - z0))
