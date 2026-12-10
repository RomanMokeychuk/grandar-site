# Repaint the split-out 'trees' object: crowns olive green, trunks brown (their colours were lost when they were split)
import bpy, bmesh, random
import numpy as np

def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
ob = bpy.data.objects.get('trees')
if ob:
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    LEAF = [lin(H(h)) for h in ('#6e7d49', '#5c6b3c', '#7d8b52', '#66763f')]; BARK = lin(H('#7a5a46'))
    rnd = random.Random(3); col = np.zeros((len(bm.faces), 3), np.float32); seen = set()
    for f0 in bm.faces:                                   # walk connected islands
        if f0.index in seen: continue
        stack, isl = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); stack.append(g)
        vs = [v.co for f in isl for v in f.verts]
        w = max(max(v.x for v in vs) - min(v.x for v in vs), max(v.y for v in vs) - min(v.y for v in vs))
        h = max(v.z for v in vs) - min(v.z for v in vs)
        c = BARK if (w < 1.2 and h > w * 1.5) or max(v.z for v in vs) < 1.5 and w < 1.2 else rnd.choice(LEAF)
        for f in isl: col[f.index] = c
    bm.free()
    if 'Col' in me.attributes: me.attributes.remove(me.attributes['Col'])
    a = me.attributes.new('Col', 'FLOAT_COLOR', 'FACE')
    a.data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1), np.float32)], 1).ravel())
    for nm, v in (('rough', 0.6), ('coat', 0.0), ('metal', 0.0), ('emit', 0.0)):
        if nm not in me.attributes:
            b = me.attributes.new(nm, 'FLOAT', 'FACE'); b.data.foreach_set('value', np.full(len(col), v, np.float32))
    me.update(); ob.select_set(False)
    print('[grandar] trees repainted:', len(col), 'faces')
