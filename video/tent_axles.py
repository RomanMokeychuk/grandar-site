# Moves the 3-axle group of the TENT semi-trailers (F1, F4, F8) back, closer to the rear like on a real trailer.
# The wheels move as a block; the chassis beam in front of them stretches, the bit behind them is squeezed (it is plain beam).
# Safe to run again: each trailer model is changed only once.
SHIFT = 1.8          # metres backwards
import bpy
KX = [-12.47, -9.6, -5.3, -4.0]                 # rear end, wheels start, wheels end, chassis box (trailer's own coordinates)
KY = [-12.47, -9.6 - SHIFT, -5.3 - SHIFT, -4.0]
def remap(x):
    if x <= KX[0] or x >= KX[-1]: return x
    for i in range(3):
        if KX[i] <= x <= KX[i + 1]:
            t = (x - KX[i]) / (KX[i + 1] - KX[i]); return KY[i] + (KY[i + 1] - KY[i]) * t
    return x
meshes = set()
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get('gd_fleet') in ('F1', 'F4', 'F8') and not o.name.endswith(('_tractor', '_logo')):
        if max(o.dimensions) > 12: meshes.add(o.data)
done = 0
for me in meshes:
    if me.get('gd_axles_moved'): continue
    for v in me.vertices:
        w = min(1.0, max(0.0, (1.15 - v.co.z) / 0.2))      # only the low part (wheels, chassis), not the tent body
        if w > 0: v.co.x += (remap(v.co.x) - v.co.x) * w
    me['gd_axles_moved'] = SHIFT; me.update(); done += 1
bpy.ops.wm.save_mainfile()
print('[grandar] tent trailers: axles moved back %.1f m on %d model(s), saved' % (SHIFT, done))
