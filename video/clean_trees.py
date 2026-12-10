# Removes the leftover wire (loose edges and points) of the old tree crowns
import bpy, bmesh
n = 0
for name in ('trees', 'tree_crowns'):
    ob = bpy.data.objects.get(name)
    if not ob: continue
    bm = bmesh.new(); bm.from_mesh(ob.data)
    loose_e = [e for e in bm.edges if not e.link_faces]; bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
    loose_v = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    n += len(loose_e); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob.select_set(False)
bpy.ops.wm.save_mainfile()
print('[grandar] removed %d leftover wire edges, saved' % n)
