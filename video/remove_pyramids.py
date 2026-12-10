# Removes the leftover pointed low-poly crown pieces ("pyramids") that stayed in the ground/world mesh,
# turns any whole crown found there into a soft crown too, then rebuilds the soft crowns.
import bpy, bmesh, os, subprocess, time
import numpy as np
from mathutils import Vector
trees = bpy.data.objects.get('trees')
removed = added = 0
for ob in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in ('tree_crowns',) and 'Col' in o.data.attributes and o.data.attributes['Col'].domain == 'FACE'
           and (o.data.name.startswith(('mesh_0', 'mesh_trees')))]:
    me = ob.data; k = len(me.polygons)
    col = np.zeros(k * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)[:, :3]
    cen = np.zeros(k * 3, np.float32); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
    green = (col[:, 1] > col[:, 0] * 1.05) & (col[:, 1] > col[:, 2] * 1.15) & (cen[:, 2] > 1.3)
    if not green.any(): continue
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set(); drop = []
    for f0 in bm.faces:
        if f0.index in seen or not green[f0.index]: continue
        st, isl = [f0], []; seen.add(f0.index)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen and green[g.index]: seen.add(g.index); st.append(g)
        P = [ob.matrix_world @ v.co for f in isl for v in f.verts]
        lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))); hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
        c = (lo + hi) / 2; drop += isl
        if trees:
            q = list(trees.get('crowns', [])); near = any((Vector(q[i:i + 2]) - c.xy).length < max(q[i + 3], q[i + 4], 1.0) * 0.6 for i in range(0, len(q), 6))
            if not near and max(hi.x - lo.x, hi.y - lo.y) > 1.0:
                trees['crowns'] = q + [c.x, c.y, c.z, hi.x - lo.x, hi.y - lo.y, hi.z - lo.z]; added += 1
    bmesh.ops.delete(bm, geom=drop, context='FACES'); bm.to_mesh(me); bm.free(); me.update(); removed += len(drop)
print('[grandar] removed %d pointed crown faces, %d crowns moved to soft crowns' % (removed, added))
p = os.path.expanduser('~/Downloads/grandar_trees.py')
subprocess.run(['curl', '-L', '-s', '-o', p, 'https://github.com/RomanMokeychuk/grandar-site/raw/main/video/fuller_trees.py?v=%d' % time.time()], check=True)
exec(compile(open(p).read(), p, 'exec'), {'__name__': '__main__'})
