# Makes the roofs (warehouse roof and the office roof) a little darker. Each run = one more step.
FACTOR = 0.9          # 0.9 = 10% darker per run
import bpy
n = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.name.startswith(('mesh_47', 'mesh_2')): continue
    me = o.data; a = me.attributes.get('Col')
    if not a or a.domain != 'FACE': continue
    mw = o.matrix_world; nrm = mw.to_3x3()
    top = max((mw @ v.co).z for v in me.vertices)
    for p in me.polygons:
        r, g, b, al = a.data[p.index].color
        grey = abs(r - g) < 0.06 and abs(g - b) < 0.08 and (r + g + b) / 3 > 0.25
        up = (nrm @ p.normal).normalized().z > 0.9
        roof = me.name.startswith('mesh_47') or (mw @ p.center).z > top - 0.6      # whole roof model / office top
        if grey and up and roof:
            a.data[p.index].color = (r * FACTOR, g * FACTOR, b * FACTOR, al); n += 1
    me.update()
bpy.ops.wm.save_mainfile()
print('[grandar] roofs darker x%.2f (%d faces); saved' % (FACTOR, n))
