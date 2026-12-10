# Adds a rear axle under the body of every drawbar (jumbo) truck; it follows the truck's animation.
import bpy, math
import numpy as np
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return [int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]
RUB, RIM, HUB, DK = lin(H('#1d2224')), lin(H('#c4c8ca')), lin(H('#9aa1a4')), lin(H('#24292b'))
V, F, C = [], [], []
def cyl(cx, cz, y0, y1, r, col, n=18):           # Blender coords: wheel axis along Y
    b = len(V)
    for i in range(n):
        a = i / n * 2 * math.pi; x, z = cx + r * math.cos(a), cz + r * math.sin(a); V.append((x, y0, z)); V.append((x, y1, z))
    for i in range(n):
        j = (i + 1) % n; F.append((b + 2 * i, b + 2 * j, b + 2 * j + 1, b + 2 * i + 1)); C.append(col)
    F.append(tuple(b + 2 * i for i in range(n))[::-1]); C.append(col); F.append(tuple(b + 2 * i + 1 for i in range(n))); C.append(col)
def box(x0, x1, y0, y1, z0, z1, col):
    b = len(V); V.extend([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)])
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): F.append(tuple(b + k for k in f)); C.append(col)
X = 1.7                                            # axle position along the truck (site units = metres)
for s in (-1, 1):
    y0, y1 = s * 0.84, s * 1.2                     # tyre from the frame outwards
    cyl(X, 0.52, y0, y1, 0.52, RUB); cyl(X, 0.52, y1, y1 + s * 0.02, 0.3, RIM); cyl(X, 0.52, y1 + s * 0.02, y1 + s * 0.05, 0.1, HUB, 10)
box(X - 0.09, X + 0.09, -0.9, 0.9, 0.43, 0.61, DK)            # axle beam
box(X - 0.7, X + 0.7, -1.27, -1.2, 0.95, 1.25, DK); box(X - 0.7, X + 0.7, 1.2, 1.27, 0.95, 1.25, DK)   # mudguards
me = bpy.data.meshes.get('jumbo_axle')
if not me:
    me = bpy.data.meshes.new('jumbo_axle'); me.from_pydata(V, [], F)
    a = me.attributes.new('Col', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.array([c + [1] for c in C], np.float32).ravel())
    for nm, v in (('rough', .5), ('coat', 0.), ('metal', 0.), ('emit', 0.)):
        b = me.attributes.new(nm, 'FLOAT', 'FACE'); b.data.foreach_set('value', np.full(len(F), v, np.float32))
    m = bpy.data.materials.get('GD_paint')
    if m: me.materials.append(m)
    me.update()
n = 0
for ob in list(bpy.data.objects):
    if ob.type == 'MESH' and ob.data.name in ('mesh_41', 'mesh_43') and not any(c.name.startswith('jumbo_axle') for c in ob.children):
        ch = bpy.data.objects.new('jumbo_axle', me); (ob.users_collection[0] if ob.users_collection else bpy.context.scene.collection).objects.link(ch)
        ch.parent = ob; ch.matrix_parent_inverse.identity(); n += 1
print('[grandar] axles added to', n, 'drawbar trucks')
