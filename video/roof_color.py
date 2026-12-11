# Paints the roofs (warehouse + office) exactly like the small dark canopy that was on the office's side:
# same colour, gloss and coat, copied from that canopy's faces. Skylights, vents and the gold rim stay.
import bpy
wh = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.startswith('mesh_2') and max(o.dimensions) > 50]
assert wh, 'warehouse model not found'
w = wh[0]; me = w.data; mw = w.matrix_world
KEYS = ('Col', 'rough', 'coat', 'metal', 'emit')
A = {k: me.attributes[k] for k in KEYS if k in me.attributes and me.attributes[k].domain == 'FACE'}
# the canopy: dark, flat, horizontal faces of the hidden side portal (or anywhere at the office side if not hidden)
vg = w.vertex_groups.get('gd_portal_hidden')
gi = vg.index if vg else -1
def in_portal(p): return gi >= 0 and all(any(g.group == gi for g in me.vertices[v].groups) for v in p.vertices)
src = None
for p in me.polygons:
    c = A['Col'].data[p.index].color
    if (mw.to_3x3() @ p.normal).normalized().z > 0.9 and max(c[:3]) < 0.08 and in_portal(p):
        src = p.index; break
vals = {k: (tuple(A[k].data[src].color) if k == 'Col' else A[k].data[src].value) for k in A} if src is not None else \
       {'Col': (0.024, 0.027, 0.033, 1.0), 'rough': 0.45, 'coat': 0.2, 'metal': 0.0, 'emit': 0.0}
n = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.name.startswith(('mesh_47', 'mesh_2')): continue
    m = o.data; ca = m.attributes.get('Col')
    if not ca or ca.domain != 'FACE': continue
    om = o.matrix_world; top = max((om @ v.co).z for v in m.vertices)
    for p in m.polygons:
        r, g, b, al = ca.data[p.index].color
        grey = abs(r - g) < 0.06 and abs(g - b) < 0.08 and (r + g + b) / 3 > 0.2
        up = (om.to_3x3() @ p.normal).normalized().z > 0.9
        roof = m.name.startswith('mesh_47') or (om @ p.center).z > top - 0.6
        if grey and up and roof:
            for k in KEYS:
                at = m.attributes.get(k)
                if not at or at.domain != 'FACE' or k not in vals: continue
                if k == 'Col': at.data[p.index].color = vals[k]
                else: at.data[p.index].value = vals[k]
            n += 1
    m.update()
bpy.ops.wm.save_mainfile()
print('[grandar] roofs painted like the side canopy %s (%d faces), colour source: %s; saved'
      % ([round(x, 3) for x in vals['Col'][:3]], n, 'canopy' if src is not None else 'default graphite'))
