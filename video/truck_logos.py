# Truck and trailer logos in the real GRANDAR colours (tan G, grey-teal D + GRANDAR), a little bigger.
SCALE = 1.3
import bpy, os, subprocess
png = os.path.expanduser('~/Downloads/grandar_logo_brand.png')
subprocess.run(['curl', '-L', '-s', '-o', png, 'https://github.com/RomanMokeychuk/grandar-site/raw/main/video/logo_brand.png?v=%d' % __import__('time').time()], check=True)
img = bpy.data.images.load(png, check_existing=False); img.pack()
mats = [m for m in bpy.data.materials if m.name.startswith('GD_logo_') and m.use_nodes and any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes)]
for m in mats:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = img
n = 0
for me in bpy.data.meshes:
    if not me.materials or not me.materials[0] or me.materials[0] not in mats: continue
    import numpy as np
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    if 'orig' not in me: me['orig'] = co.ravel().tolist()
    o = np.array(me['orig'], np.float32).reshape(-1, 3); out = o.copy()
    for s in range(0, len(o), 6):                       # each side of the body is one quad = 6 vertices
        q = o[s:s + 6]; c = q.mean(0); out[s:s + 6, 0] = c[0] + (q[:, 0] - c[0]) * SCALE; out[s:s + 6, 2] = c[2] + (q[:, 2] - c[2]) * SCALE
    me.vertices.foreach_set('co', out.ravel()); me.update(); n += 1
print('[grandar] truck logos: brand colours on', len(mats), 'materials, size x%.2f on %d meshes' % (SCALE, n))
