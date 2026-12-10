# Names every truck F1..F8 (see the map "shema.png") and takes ALL of them off the yard (hidden, not deleted),
# so they can be placed again later by a scheme. Run once; the file is saved. Nothing is lost: each truck keeps its parts.
import bpy
from mathutils import Vector
sc = bpy.context.scene
FLEET = {   # name: tractor position (x, y) on the original scene
    'F1': (217.0, 21.5), 'F2': (229.4, 21.5), 'F3': (254.2, 19.0), 'F4': (279.0, 21.5),
    'F5': (285.2, 19.0), 'F6': (297.54, 20.08), 'F7': (280.88, 7.65), 'F8': (152.0, 7.7)}
ROLE = {'dock': 'F6', 'reefer': 'F7'}     # trucks that earlier scripts already moved around

# clean up what the traffic scripts added: copies, doors, cut-out wheels (the tractor gets its full mesh back)
for o in [o for o in bpy.data.objects if o.name.endswith('_arrive') or o.get('gd_door') or o.get('gd_wheel')]: bpy.data.objects.remove(o)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get('gd_mesh0') and o['gd_mesh0'] in bpy.data.meshes: o.data = bpy.data.meshes[o['gd_mesh0']]

sc.frame_set(1); bpy.context.view_layer.update()
def parts_at(xy):
    x, y = xy; out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.get('gd_fleet') or max(o.dimensions) > 30: continue
        t = o.matrix_world.translation
        if abs(t.x - x) < 0.35 and y - 0.6 < t.y < y + 6.2 and t.z < 1.0: out.append(o)
    return out
found = {}
for o in bpy.data.objects:                        # trucks moved by earlier scripts are found by their tag
    r = o.get('gd_role')
    if r in ROLE: found.setdefault(ROLE[r], []).append(o)
for name, xy in FLEET.items():
    if name not in found: found[name] = parts_at(xy)
for name, objs in found.items():
    for o in objs:
        o['gd_fleet'] = name
        part = o.get('gd_part') or ('tractor' if (o.data.name.startswith('tractor') or any(m and m.name.startswith('GD_tractor') for m in o.data.materials))
                                    else 'logo' if o.name.startswith('logo') else 'body')
        o.name = '%s_%s' % (name, part)
        if o.animation_data: o.animation_data_clear()
        o.hide_render = True; o.hide_viewport = True
print('[grandar] fleet:', ', '.join('%s=%d parts' % (k, len(v)) for k, v in sorted(found.items())))
missing = [k for k in FLEET if not found.get(k)]
if missing: print('[grandar] not found (maybe already hidden earlier):', missing)
bpy.ops.wm.save_mainfile()
print('[grandar] all trucks taken off the yard (hidden), saved')
