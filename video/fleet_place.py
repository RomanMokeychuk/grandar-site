# Puts the trucks F1..F8 at the docks R1..R16 (see shema.png). Edit SCHEME and run again; the file is saved.
SCHEME = {'F3': 'R2', 'F2': 'R4', 'F7': 'R5', 'F5': 'R8', 'F1': 'R9', 'F6': 'R11', 'F4': 'R13', 'F8': 'P5'}   # truck: dock R.. or yard spot P..
YARD = {1: 210.0, 2: 228.0, 3: 246.0, 4: 264.0, 5: 282.0, 6: 300.0}   # yard spots P1..P6 (tractor x), row at y = -1, facing the exit
import bpy, math
def dock_x(n): return 217.0 + 6.2 * (n - 1)
groups = {}
for o in bpy.data.objects:
    f = o.get('gd_fleet')
    if f: groups.setdefault(f, []).append(o)
assert groups, 'run fleet_hide.py first (it names the trucks F1..F8)'
used = {}
for name, objs in groups.items():
    spot = SCHEME.get(name)
    if spot is None:
        for o in objs: o.hide_render = True; o.hide_viewport = True
        continue
    assert spot not in used, '%s is given to %s and %s' % (spot, used[spot], name)
    used[spot] = name; n = int(spot[1:]); yard = spot.startswith('P')
    tr = next((o for o in objs if o.name.endswith('_tractor')), None)
    drawbar = any(o.name.endswith('_body') and o.data.name.startswith(('mesh_41', 'mesh_42', 'mesh_43', 'mesh_44')) for o in objs) or \
              any(abs(o.matrix_world.translation.y - tr.matrix_world.translation.y) > 3 for o in objs if tr)
    x = YARD[n] if yard else dock_x(n)
    for o in objs:
        if o.animation_data: o.animation_data_clear()
        o.rotation_mode = 'XYZ'
        if yard:        # parked in the yard row, facing the exit (+x)
            if drawbar:
                d = o.matrix_world.translation - tr.matrix_world.translation      # keep the drawbar layout, turn it to +x
                o.location = (x - d.y, -1.0 + d.x, o.location.z) if o is not tr else (x, -1.0, o.location.z)
                o.rotation_euler = (0.0, 0.0, 0.0)
            else:
                o.location = (x, -1.0, o.location.z); o.rotation_euler = (0.0, 0.0, 0.0)
        elif drawbar:     # truck + trailer: keep how the parts sit relative to each other, just slide along the wall
            o.location.x += x - tr.matrix_world.translation.x if o is not tr else 0
        else:           # tractor + semi-trailer: back against the dock, facing the yard
            o.location = (x, 21.5, o.location.z); o.rotation_euler = (0.0, 0.0, -math.pi / 2)
        o.hide_render = False; o.hide_viewport = False
    if drawbar and tr and not yard: tr.location.x = x
    print('[grandar] %s -> %s%s' % (name, spot, ' (drawbar)' if drawbar else ''))
bpy.ops.wm.save_mainfile()
print('[grandar] trucks placed, saved')
