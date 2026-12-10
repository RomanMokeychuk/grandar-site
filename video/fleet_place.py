# Puts the trucks F1..F8 at the docks R1..R16 (see shema.png). Edit SCHEME and run again; the file is saved.
SCHEME = {'F3': 2, 'F2': 4, 'F7': 5, 'F8': 7, 'F5': 8, 'F1': 9, 'F4': 14, 'F6': 12}   # truck: dock number
import bpy, math
def dock_x(n): return 217.0 + 6.2 * (n - 1)
groups = {}
for o in bpy.data.objects:
    f = o.get('gd_fleet')
    if f: groups.setdefault(f, []).append(o)
assert groups, 'run fleet_hide.py first (it names the trucks F1..F8)'
used = {}
for name, objs in groups.items():
    n = SCHEME.get(name)
    if n is None:
        for o in objs: o.hide_render = True; o.hide_viewport = True
        continue
    assert n not in used, 'dock R%d is given to %s and %s' % (n, used[n], name)
    used[n] = name
    tr = next((o for o in objs if o.name.endswith('_tractor')), None)
    drawbar = any(o.name.endswith('_body') and o.data.name.startswith(('mesh_41', 'mesh_42', 'mesh_43', 'mesh_44')) for o in objs) or \
              any(abs(o.matrix_world.translation.y - tr.matrix_world.translation.y) > 3 for o in objs if tr)
    x = dock_x(n)
    for o in objs:
        if o.animation_data: o.animation_data_clear()
        o.rotation_mode = 'XYZ'
        if drawbar:     # truck + trailer: keep how the parts sit relative to each other, just slide along the wall
            o.location.x += x - tr.matrix_world.translation.x if o is not tr else 0
        else:           # tractor + semi-trailer: back against the dock, facing the yard
            o.location = (x, 21.5, o.location.z); o.rotation_euler = (0.0, 0.0, -math.pi / 2)
        o.hide_render = False; o.hide_viewport = False
    if drawbar and tr: tr.location.x = x
    print('[grandar] %s -> R%d%s' % (name, n, ' (drawbar)' if drawbar else ''))
bpy.ops.wm.save_mainfile()
print('[grandar] trucks placed at the docks, saved')
