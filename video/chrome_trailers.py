# Chrome-metallic paint on every trailer and truck body (tractors keep their own texture).
# Change these two numbers and run again to tune: METAL 0..1 (how metallic), ROUGH 0..1 (0 = mirror, 0.3 = satin)
METAL, ROUGH = 0.92, 0.12
import bpy
import numpy as np
NAMES = ['mesh_%d' % i for i in (25, 28, 34, 37, 41, 42, 43, 44, 53, 54, 55, 56)]
n = 0
for me in bpy.data.meshes:
    if me.name not in NAMES or 'Col' not in me.attributes: continue
    k = len(me.polygons); col = np.zeros(k * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)[:, :3]
    body = col.max(1) > 0.12                      # painted panels; tyres, chassis and rubber stay matte
    for nm, v, dv in (('metal', METAL, 0.0), ('rough', ROUGH, 0.55), ('coat', 1.0, 0.1)):
        if nm not in me.attributes: me.attributes.new(nm, 'FLOAT', 'FACE')
        cur = np.zeros(k, np.float32); me.attributes[nm].data.foreach_get('value', cur)
        cur[body] = v; me.attributes[nm].data.foreach_set('value', cur)
    me.update(); n += 1
print('[grandar] chrome metallic on', n, 'trailer/body meshes')
