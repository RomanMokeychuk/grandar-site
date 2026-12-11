# Warehouse shorter, office wider. Works on the ORIGINAL layout (restore it first, see the chat).
#  1) removes the strip with the two empty bays R6+R7 (12.4 m) from the warehouse; everything to the east slides left
#     (trucks at the docks too, so each truck stays at its own dock);
#  2) stretches the office block (glass front, gold frame, roof) wider by OFFICE_PLUS metres.
# The numbers are stored in the scene, the truck scripts use them. Runs only once.
CUT = (244.9, 257.3)            # bay edges around R6, R7 (both empty)
OFFICE = (296.0, 317.7)         # office block on the original layout
OFFICE_PLUS = 8.0               # how much wider the office gets
import bpy
from mathutils import Vector
sc = bpy.context.scene
assert not sc.get('gd_xmap') and not sc.get('gd_squeeze'), 'already reshaped - restore the previous file first'
X1, X2 = CUT; D = X2 - X1; O1, O2 = OFFICE[0] - D, OFFICE[1] - D; S = (O2 - O1 + OFFICE_PLUS) / (O2 - O1)
def xmap(x):
    x = x if x <= X1 else (X1 if x < X2 else x - D)
    return x if x <= O1 else (O1 + (x - O1) * S if x <= O2 else x + OFFICE_PLUS)
n_sq = n_mv = 0
for o in bpy.data.objects:
    if o.type == 'CAMERA' or o.parent: continue
    mw = o.matrix_world
    if o.type == 'MESH' and o.data.users == 1 and len(o.data.vertices) and not o.get('gd_fleet'):
        P = [mw @ v.co for v in o.data.vertices]
        if max(p.x for p in P) <= X1: continue
        if min(p.x for p in P) >= X2 and max(p.x for p in P) <= O1 + D:      # rigid piece between cut and office
            o.location.x -= D; n_mv += 1; continue
        inv = mw.inverted()
        for v, p in zip(o.data.vertices, P): v.co = inv @ Vector((xmap(p.x), p.y, p.z))
        o.data.update(); n_sq += 1
    else:                                   # trucks, lights, curves (3D logo), shared meshes: move by their position
        x = mw.translation.x; nx = xmap(x)
        if abs(nx - x) > 1e-4: o.location.x += nx - x; n_mv += 1
sc['gd_xmap'] = [X1, X2, O1, O2, OFFICE_PLUS]
bpy.ops.wm.save_mainfile()
print('[grandar] warehouse -%.1f m, office +%.1f m: %d reshaped, %d moved; saved' % (D, OFFICE_PLUS, n_sq, n_mv))
