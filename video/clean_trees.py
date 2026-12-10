# Removes the leftover wire (loose edges and points) of the old tree crowns, on every tree object
import bpy, bmesh
n = 0
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not (ob.name.startswith(('trees', 'tree_crowns')) or ob.data.name.startswith(('mesh_trees', 'mesh_tree_crowns', 'mesh_0'))): continue
    bm = bmesh.new(); bm.from_mesh(ob.data)
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e: bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    n += len(loose_e); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob.select_set(False)
bpy.ops.wm.save_mainfile()
print('[grandar] removed %d leftover wire edges, saved' % n)
