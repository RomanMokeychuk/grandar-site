# Gives every tractor back its full model (with all wheels). Earlier traffic scripts cut the front wheels out of a copy.
import bpy
from collections import Counter
tractors = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.endswith('_tractor') or o.name.startswith('tractor_')
            or any(m and m.name.startswith('GD_tractor') for m in o.data.materials)) and not o.get('gd_wheel')]
full = bpy.data.meshes.get('tractor')
if not full:   # the mesh most tractors share is the untouched one
    full = Counter(o.data for o in tractors).most_common(1)[0][0]
fixed = 0
for o in tractors:
    if o.data != full and len(o.data.vertices) < len(full.vertices):
        o.data = full; fixed += 1
    for k in ('gd_mesh0',):
        if k in o: del o[k]
for o in [o for o in bpy.data.objects if o.get('gd_wheel')]: bpy.data.objects.remove(o)
bpy.ops.wm.save_mainfile()
print('[grandar] tractors fixed: %d (full model: %s, %d vertices), saved' % (fixed, full.name, len(full.vertices)))
