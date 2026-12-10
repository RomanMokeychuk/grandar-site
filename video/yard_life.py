# Life in the yard: workers in hi-vis vests at the docks and by the office, a forklift that drives along the docks
# with a pallet, pallet stacks and safety cones. Run again to rebuild.
PEOPLE = 1.35   # size of workers (1 = real size; a bit bigger reads better from the camera)
CONES = 1.5
import bpy, math, random
from mathutils import Vector
def lin(c): return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def H(s): s = s.lstrip('#'); return (*lin([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)]), 1)
coll = bpy.data.collections.get('yard_life') or bpy.data.collections.new('yard_life')
if coll.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(coll)
for o in list(coll.objects): bpy.data.objects.remove(o)
def mat(name, hexc, rough=0.5, metal=0.0):
    m = bpy.data.materials.get('GDL_' + name) or bpy.data.materials.new('GDL_' + name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = H(hexc); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if name in ('vest', 'vest2', 'cone', 'helmet'):   # hi-vis: a little glow so they pop
        for k in ('Emission', 'Emission Color'):
            if k in b.inputs: b.inputs[k].default_value = H(hexc)
        if 'Emission Strength' in b.inputs: b.inputs['Emission Strength'].default_value = 0.35
    return m
M = {k: mat(k, *v) for k, v in {'vest': ('#f2b705', .5), 'vest2': ('#ef7d1a', .5), 'pants': ('#2c3034', .7), 'skin': ('#d9b48f', .6), 'helmet': ('#f4f3ef', .3),
     'fork': ('#d8a23e', .3, .3), 'dark': ('#24292b', .6), 'pallet': ('#b8946a', .8), 'box': ('#c9a879', .8), 'wrap': ('#e8e9e6', .25), 'cone': ('#ef6a1a', .5), 'white': ('#f4f3ef', .5)}.items()}
def prim(kind, loc, size, m, name='part', parent=None, **kw):
    if kind == 'box': bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    elif kind == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=kw.get('v', 16), radius=1, depth=1, location=loc)
    elif kind == 'sph': bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=loc)
    elif kind == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1, radius2=0.15, depth=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size; o.data.materials.append(M[m])
    if kw.get('rot'): o.rotation_euler = kw['rot']
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o)
    if kind in ('cyl', 'sph'):
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent          # parents are still at the origin while parts are added
    return o
def person(x, y, face=0.0, vest='vest'):
    root = bpy.data.objects.new('worker', None); coll.objects.link(root)
    for s in (-1, 1): prim('cyl', (0, s * .09, .42), (.075, .075, .84), 'pants', 'leg', root)
    prim('cyl', (0, 0, 1.15), (.14, .19, .62), vest, 'body', root)
    prim('sph', (0, 0, 1.6), (.11, .11, .12), 'skin', 'head', root)
    prim('sph', (0, 0, 1.66), (.125, .125, .08), 'helmet', 'helmet', root)
    root.location = (x, y, 0); root.rotation_euler = (0, 0, face); root.scale = (PEOPLE,) * 3
    return root
rnd = random.Random(4)
DOOR = lambda i: 217 + 6.2 * i
# workers under the canopy at free docks, and two by the office entrance
for i, d in enumerate((1, 3, 5, 7, 9)):
    x = DOOR(d) + rnd.uniform(-1, 1)
    person(x - .5, 33.6, math.radians(rnd.uniform(60, 120)), 'vest' if i % 2 else 'vest2')
    if i % 2 == 0: person(x + .6, 33.2, math.radians(rnd.uniform(240, 300)))
person(314.5, 15.5, math.radians(200), 'white'); person(315.3, 16.2, math.radians(160), 'vest')
# pallet stacks and cones at a few docks
for d in (3, 7, 12):
    for k in range(2):
        x = DOOR(d) + (k - .5) * 1.4
        prim('box', (x, 34.0, .07), (1.2, 1.0, .14), 'pallet', 'pallet')
        prim('box', (x, 34.0, .14 + .55), (1.1, .9, 1.1), 'wrap' if k else 'box', 'load')
for d in (1, 5, 9):
    for s in (-1.9, 1.9): prim('cone', (DOOR(d) + s, 31.6, .37 * CONES), (.18 * CONES, .18 * CONES, .74 * CONES), 'cone', 'cone')
# forklift (gold, like the fleet) with a pallet; drives back and forth in front of the docks
fk = bpy.data.objects.new('forklift', None); coll.objects.link(fk)
prim('box', (0, 0, .75), (2.2, 1.15, .9), 'fork', 'fk_body', fk); prim('box', (-.85, 0, 1.05), (.6, 1.1, 1.3), 'dark', 'fk_weight', fk)
prim('box', (.1, 0, 2.15), (1.2, 1.1, .08), 'dark', 'fk_roof', fk)
for sx in (-.45, .65):
    for sy in (-.5, .5): prim('box', (sx, sy, 1.45), (.07, .07, 1.4), 'dark', 'fk_post', fk)
for sy in (-.35, .35): prim('box', (1.2, sy, 1.4), (.1, .1, 2.6), 'dark', 'fk_mast', fk)
for sy in (-.3, .3): prim('box', (1.85, sy, .3), (1.1, .12, .06), 'dark', 'fk_fork', fk)
prim('box', (1.85, 0, .38), (1.2, 1.0, .14), 'pallet', 'fk_pallet', fk); prim('box', (1.85, 0, .45 + .5), (1.05, .9, 1.0), 'wrap', 'fk_load', fk)
for sx in (-.6, .6):
    for sy in (-.55, .55): prim('cyl', (sx, sy, .3), (.3, .3, .22), 'dark', 'fk_wheel', fk, rot=(math.radians(90), 0, 0))
person_on = person(0.1, 0, 0, 'vest'); person_on.parent = fk; person_on.location = (.1, 0, .35); person_on.scale = (1, 1, .8)   # driver keeps real size inside the cab
sc = bpy.context.scene; F0, F1 = sc.frame_start, sc.frame_end
path = [(244.5, 32.2, 0.0), (259.5, 32.2, 0.0)]
fk.rotation_mode = 'XYZ'
for fr, (p, rz) in ((F0, (path[0], 0.0)), ((F0 + F1) // 2 - 10, (path[1], 0.0)), ((F0 + F1) // 2 + 10, (path[1], math.pi)), (F1, (path[0], math.pi))):
    fk.location = p; fk.rotation_euler = (0, 0, rz); fk.keyframe_insert('location', frame=fr); fk.keyframe_insert('rotation_euler', frame=fr)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_mainfile()
print('[grandar] yard life added: workers, forklift, pallets, cones (saved)')
