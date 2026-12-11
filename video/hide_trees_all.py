# Removes EVERY tree and bush from the picture (also the garden beds and all figures of people): trunks and crowns that sit inside the ground model, inside the garden beds
# and in the separate tree objects. Reversible: it only adds a "hide_trees" Mask modifier (delete it to bring them back).
import bpy, bmesh
def col_of(me):
    a = me.attributes.get('Col')
    if not a or a.domain != 'FACE': return None
    c = [0.0] * (len(me.polygons) * 4); a.data.foreach_get('color', c)
    return [(c[i * 4], c[i * 4 + 1], c[i * 4 + 2]) for i in range(len(me.polygons))]
def is_tree_colour(r, g, b):
    brown = r > g > b and 0.06 < r < 0.42 and r - b > 0.04 and g > b * 1.1   # bark (not the gold paint)
    green = g > r * 1.05 and g > b * 1.15                                  # foliage
    return brown or green
total = 0
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    n, d = o.name, o.data.name
    if n.startswith(('trees', 'tree_crowns', 'obj_0t', 'gardens', 'obj_50_')) or \
       d.startswith(('mesh_trees', 'mesh_tree_crowns', 'mesh_0t', 'mesh_gardens', 'mesh_50')):
        o.hide_render = True; o.hide_viewport = True; continue
    if not d.startswith('mesh_0'): continue
    me = o.data; cols = col_of(me)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    seen = set(); hide_v = set(); small = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; isl = []; seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        vs = {v for q in isl for v in q.verts}
        xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
        foot = max(max(xs) - min(xs), max(ys) - min(ys)); top = max(zs); h = top - min(zs)
        if foot < 1.2 and top < 2.4: small.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs), top, vs))
        if foot > 6.0 or top < 0.04: continue                                # ground and roads stay; trees AND small bushes go
        person = foot < 1.2 and 1.3 < h < 2.3                                 # a standing figure, any colour
        if cols and not person:
            r = sum(cols[q.index][0] for q in isl) / len(isl); g_ = sum(cols[q.index][1] for q in isl) / len(isl); b = sum(cols[q.index][2] for q in isl) / len(isl)
            if not is_tree_colour(r, g_, b): continue
        elif not person and o.active_material and not any(k in o.active_material.name.lower() for k in ('foliage', 'leaf', 'tree', 'bark', 'garden')):
            continue
        hide_v |= {v.index for v in vs}
    # figures made of several pieces (legs, body, head): group small pieces standing on one spot
    groups = []
    for it in small:
        for g in groups:
            if abs(g[0] - it[0]) < 0.6 and abs(g[1] - it[1]) < 0.6: g[2].append(it); break
        else: groups.append([it[0], it[1], [it]])
    for gx, gy, items in groups:
        lo = min(i[2] for i in items); hi = max(i[3] for i in items)
        if lo < 0.3 and 1.3 < hi - lo < 2.3 and len(items) >= 1:
            for i in items: hide_v |= {v.index for v in i[4]}
    bm.free()
    if not hide_v: continue
    vg = o.vertex_groups.get('gd_trees_hidden') or o.vertex_groups.new(name='gd_trees_hidden')
    vg.remove(list(range(len(me.vertices)))); vg.add(list(hide_v), 1.0, 'REPLACE')
    md = o.modifiers.get('hide_trees') or o.modifiers.new('hide_trees', 'MASK')
    md.vertex_group = 'gd_trees_hidden'; md.invert_vertex_group = True
    try:
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_move_to_index(modifier='hide_trees', index=0)
    except Exception: pass
    total += len(hide_v)
    print('[grandar] %s: hid %d tree vertices' % (o.name, len(hide_v)))
for o in bpy.data.objects:                     # any separate object that is the size of a standing person
    if o.type == 'MESH' and not o.get('gd_fleet') and not o.hide_render:
        d = o.dimensions
        if max(d.x, d.y) < 1.2 and 1.3 < d.z < 2.3:
            o.hide_render = True; o.hide_viewport = True; print('[grandar] hid figure:', o.name)
for o in bpy.data.objects:                     # every figure of a person (old site figures and the box-made workers)
    p = o
    while p:
        if p.name.startswith(('worker', 'forklift')): o.hide_render = True; o.hide_viewport = True; break
        p = p.parent
bpy.ops.wm.save_mainfile()
print('[grandar] all trees, bushes, garden beds and people hidden (%d vertices), saved' % total)
