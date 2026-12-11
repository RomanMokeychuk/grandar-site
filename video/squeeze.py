# Shortens the warehouse: removes the two last dock bays (R15, R16) so the office moves 12.4 m closer to the trucks.
# Everything east of the cut (office, walkway, exit driveway, gardens, road) slides left; the warehouse wall, canopy,
# roof, markings and ground close up seamlessly (the removed strip is plain repeating wall). Runs only once.
X1, X2 = 300.7, 313.1            # strip to remove (bay edges); width 12.4 m = two docks
import bpy
from mathutils import Vector
sc = bpy.context.scene
assert not sc.get('gd_squeeze'), 'already shortened by %.1f m' % sc['gd_squeeze']
D = X2 - X1
def nx(x): return x if x <= X1 else (X1 if x < X2 else x - D)
moved = squeezed = hidden = 0
for o in bpy.data.objects:
    if o.get('gd_fleet') or o.type == 'CAMERA' or o.parent: continue
    mw = o.matrix_world
    if o.type == 'MESH' and o.data.users == 1 and len(o.data.vertices):
        P = [mw @ v.co for v in o.data.vertices]
        if min(p.x for p in P) >= X2:                     # whole thing east of the cut: just slide it
            o.location.x -= D; moved += 1; continue
        if max(p.x for p in P) <= X1: continue
        inv = mw.inverted()
        for v, p in zip(o.data.vertices, P):
            if p.x > X1: v.co = inv @ Vector((nx(p.x), p.y, p.z))
        o.data.update(); squeezed += 1
    else:                                                 # lights, curves, shared meshes: by their position
        x = mw.translation.x
        if x >= X2: o.location.x -= D; moved += 1
        elif x > X1: o.hide_render = True; o.hide_viewport = True; hidden += 1
sc['gd_squeeze'] = D
bpy.ops.wm.save_mainfile()
print('[grandar] warehouse shortened by %.1f m: %d squeezed, %d moved, %d hidden; saved' % (D, squeezed, moved, hidden))
