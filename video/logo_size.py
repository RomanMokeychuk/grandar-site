# Size and position of the 3D wall logo. Values are absolute (relative to the original logo), so you can run this again and again.
SCALE = 1.25      # 1.0 = original size
SHIFT_X = 0.0     # metres along the wall: + right (towards the office), - left
SHIFT_Z = -0.35   # metres up (+) or down (-)
import bpy
from mathutils import Matrix, Vector
parts = [o for o in bpy.data.objects if o.type == 'CURVE' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith(('GD_logo3d', 'GD_logo_tan', 'GD_logo_teal'))]
for o in parts:
    if 'orig' not in o: o['orig'] = [v for row in o.matrix_world for v in row]
O = {o: Matrix([o['orig'][i * 4:i * 4 + 4] for i in range(4)]) for o in parts}
P = [O[o] @ Vector(c) for o in parts for c in o.bound_box]
if P:
    piv = Vector(((min(p.x for p in P) + max(p.x for p in P)) / 2, max(p.y for p in P), min(p.z for p in P)))
    S = Matrix.Translation(piv + Vector((SHIFT_X, 0, SHIFT_Z))) @ Matrix.Diagonal((SCALE, 1, SCALE, 1)) @ Matrix.Translation(-piv)
    for o in parts: o.matrix_world = S @ O[o]
    print('[grandar] logo scale', SCALE, 'shift', SHIFT_X, SHIFT_Z, '- parts:', len(parts))
else: print('[grandar] 3D logo not found')
