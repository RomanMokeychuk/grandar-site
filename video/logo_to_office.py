# Moves the 3D GRANDAR logo (sign + letters) and its lights from the warehouse wall onto the office front,
# centred, near the top; scaled down if the office is narrower than the sign. Runs on whatever layout the file has.
FILL = 0.82        # sign width as a share of the office width (max)
TOP_GAP = 1.0      # metres between the office top and the sign
import bpy
from mathutils import Vector, Matrix
parts = [o for o in bpy.data.objects if o.type == 'CURVE' and o.data.materials and o.data.materials[0] and
         o.data.materials[0].name.startswith(('GD_logo3d', 'GD_logo_tan', 'GD_logo_teal'))]
assert parts, '3D logo not found'
lights = [o for o in bpy.data.objects if o.name.startswith(('logo_backlight', 'logo_spot'))]
# the office = the part of the warehouse model that is taller than the hall
wh = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.startswith('mesh_2') and max(o.dimensions) > 50]
assert wh, 'warehouse model not found'
P = [w.matrix_world @ v.co for w in wh for v in w.data.vertices]
top_all = max(p.z for p in P)
office = [p for p in P if p.z > top_all - 1.5]                    # only the office reaches this high
ox0, ox1 = min(p.x for p in office), max(p.x for p in office); otop = max(p.z for p in office)
front = [p.y for p in P if ox0 + 1 < p.x < ox1 - 1 and 4 < p.z < otop - 1]
oy = min(front)                                                   # office front face (towards the yard)
# current sign box
Q = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
lx0, lx1 = min(q.x for q in Q), max(q.x for q in Q); lz0, lz1 = min(q.z for q in Q), max(q.z for q in Q)
back = max(q.y for q in Q)
s = min(1.0, FILL * (ox1 - ox0) / (lx1 - lx0))
pivot = Vector(((lx0 + lx1) / 2, back, (lz0 + lz1) / 2))
h = (lz1 - lz0) * s
target = Vector(((ox0 + ox1) / 2, oy - 0.03, otop - TOP_GAP - h / 2))
T = Matrix.Translation(target) @ Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation(-pivot)
for o in parts + lights:
    o.matrix_world = T @ o.matrix_world
    if 'orig' in o: del o['orig']                                 # logo_size.py must not undo this
bpy.ops.wm.save_mainfile()
print('[grandar] logo moved to the office front (x %.1f..%.1f, top %.1f m), scale %.2f, %d lights; saved' % (ox0, ox1, otop, s, len(lights)))
