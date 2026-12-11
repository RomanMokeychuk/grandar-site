# Hides the curved white walkway (and its kerb lines) that runs from the office front down to the road.
# The yard asphalt is already underneath, so the place simply becomes asphalt.
# Reversible: mask modifier "hide_walk" on the ground model (delete it to bring the walkway back).
import bpy
g = next((o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.split('.')[0] == 'mesh_0'), None)
assert g, 'ground model (mesh_0) not found'
me = g.data; mw = g.matrix_world
col = me.attributes.get('Col')
assert col and col.domain == 'FACE', 'face colours not found'
hide = set(); nf = 0
for p in me.polygons:
    c = mw @ p.center
    if 0.025 < c.z < 0.06 and 299.5 < c.x < 334.5 and -4.5 < c.y < 26.8 and min(col.data[p.index].color[:3]) > 0.6:
        hide.update(p.vertices); nf += 1
vg = g.vertex_groups.get('gd_walk_hidden') or g.vertex_groups.new(name='gd_walk_hidden')
vg.remove(list(range(len(me.vertices))))
if hide: vg.add(list(hide), 1.0, 'REPLACE')
md = g.modifiers.get('hide_walk') or g.modifiers.new('hide_walk', 'MASK')
md.vertex_group = 'gd_walk_hidden'; md.invert_vertex_group = True
bpy.ops.wm.save_mainfile()
print('[grandar] walkway hidden: %d faces; saved' % nf)
