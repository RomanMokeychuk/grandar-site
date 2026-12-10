# Takes away (hides, does not delete) for now: all people, the forklift and the trees.
# Pallets, cones, flower beds and hedges stay. To bring something back set SHOW = True and run again.
SHOW = False
import bpy
def tree(o):
    n, d = o.name, (o.data.name if o.data else '')
    return n.startswith(('trees', 'tree_crowns', 'obj_0t')) or d.startswith(('mesh_trees', 'mesh_tree_crowns', 'mesh_0t'))
def person_or_forklift(o):
    p = o
    while p:
        if p.name.startswith(('worker', 'forklift')): return True
        p = p.parent
    return o.type == 'MESH' and o.data.name == 'mesh_50'          # old figures from the site scene
n = {'trees': 0, 'people/forklift': 0}
for o in bpy.data.objects:
    k = 'trees' if tree(o) else 'people/forklift' if person_or_forklift(o) else None
    if not k: continue
    o.hide_render = not SHOW; o.hide_viewport = not SHOW; n[k] += 1
bpy.ops.wm.save_mainfile()
print('[grandar] %s: %d tree objects, %d people/forklift parts; saved' % ('shown' if SHOW else 'hidden', n['trees'], n['people/forklift']))
