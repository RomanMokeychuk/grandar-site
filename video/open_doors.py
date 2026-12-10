# Opens the rear doors of ONE parked trailer.
# How: in Blender click the trailer body (not the tractor), then run this script.
# The rear end is found automatically (the end farther from the tractor). Old doors on other trailers are removed,
# so only one trailer is open. To remove all doors: set REMOVE_ONLY = True.
END = 0          # 0 = auto; 1 or -1 to force an end
REMOVE_ONLY = False
OPEN_DEG = 100   # how wide the doors are open
import bpy, math
from mathutils import Vector
o = bpy.context.active_object
for x in [x for x in bpy.data.objects if x.get('gd_door')]: bpy.data.objects.remove(x)
if REMOVE_ONLY: raise SystemExit(print('[grandar] all doors removed'))
assert o and o.type == 'MESH', 'Select the trailer body first'
def wbox(x):
    P = [x.matrix_world @ Vector(v) for v in x.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
if min(o.dimensions) < 0.3:   # clicked a flat logo panel: take the trailer body around it
    c = sum(wbox(o), Vector()) / 2
    cand = [x for x in bpy.context.visible_objects if x.type == 'MESH' and x is not o and 1 < max(x.dimensions) < 30 and min(x.dimensions) > 0.5
            and all(wbox(x)[0][i] - .3 <= c[i] <= wbox(x)[1][i] + .3 for i in range(3))]
    assert cand, 'Could not find the trailer - click the trailer body'
    o = max(cand, key=lambda x: x.dimensions.x * x.dimensions.y * x.dimensions.z)
    print('[grandar] using', o.name)
assert max(o.dimensions) < 30, 'This is not a trailer (%s) - click the trailer body itself' % o.name
bb = [Vector(v) for v in o.bound_box]
mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
size = mx - mn
ax = 0 if size.x >= size.y else 1; side = 1 - ax          # long axis and the cross axis (local)
if END == 0:   # auto 1: the wheels sit at the rear of a trailer (the front rests on the tractor)
    low = [v.co[ax] for v in o.data.vertices if v.co.z < mn.z + size.z * 0.18]
    if low and (max(low) - min(low)) < size[ax] * 0.6:
        END = 1 if sum(low) / len(low) > (mn[ax] + mx[ax]) / 2 else -1
if END == 0:   # auto 2: rear = the end farther from the nearest tractor
    tr = [x for x in bpy.data.objects if x.type == 'MESH' and x is not o and any(m and m.name.startswith('GD_tractor') for m in x.data.materials)]
    def ctr(x): return x.matrix_world @ (sum((Vector(v) for v in x.bound_box), Vector()) / 8)
    ends = []
    for e in (mx[ax], mn[ax]):
        p = (mn + mx) / 2; p[ax] = e; ends.append(o.matrix_world @ p)
    if tr:
        near = min(tr, key=lambda x: (ctr(x) - (ends[0] + ends[1]) / 2).length)
        END = 1 if (ends[0] - ctr(near)).length > (ends[1] - ctr(near)).length else -1
    else: END = 1
endc = mx[ax] if END > 0 else mn[ax]
z0 = mn.z + size.z * 0.28; z1 = mx.z - size.z * 0.03       # doors cover the box, not the wheels
h = z1 - z0; w = size[side] / 2
def mat(name, rgb, rough=0.4):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return m
door_m = o.active_material or mat('GDL_door', (.85, .84, .8))
dark = mat('GDL_inside', (.025, .025, .028), .8)
box_m = bpy.data.materials.get('GDL_box') or mat('GDL_box', (.55, .4, .25), .8)
def add(name, center, dims, m):
    bpy.ops.mesh.primitive_cube_add(size=1)
    d = bpy.context.active_object; d.name = name; d['gd_door'] = 1
    d.data.materials.append(m)
    sx = [0, 0, 0]; sx[ax] = dims[0]; sx[side] = dims[1]; sx[2] = dims[2]
    d.scale = sx
    d.parent = o; d.matrix_parent_inverse.identity(); d.location = center
    for c in list(d.users_collection): c.objects.unlink(d)
    o.users_collection[0].objects.link(d)
    return d
out = END * 0.012
# dark opening (the inside of the trailer)
c = Vector((0, 0, 0)); c[ax] = endc + out; c[side] = (mn[side] + mx[side]) / 2; c.z = (z0 + z1) / 2
add('door_inside', c, (0.01, size[side] * 0.94, h * 0.97), dark)
# a few boxes visible inside
for k, (sy, sz) in enumerate(((-.25, 0), (.25, 0), (-.25, .5), (.2, .48))):
    c = Vector((0, 0, 0)); c[ax] = endc - END * 0.45; c[side] = (mn[side] + mx[side]) / 2 + sy * size[side]; c.z = z0 + 0.3 + sz * h * 0.6
    add('door_box', c, (0.8, size[side] * 0.42, h * 0.3), box_m)
# two door leaves, hinged at the outer corners, swung open
for s in (-1, 1):
    hinge = Vector((0, 0, 0)); hinge[ax] = endc + out * 2; hinge[side] = mx[side] if s > 0 else mn[side]; hinge.z = (z0 + z1) / 2
    bpy.ops.mesh.primitive_cube_add(size=1)
    d = bpy.context.active_object; d.name = 'door_leaf'; d['gd_door'] = 1; d.data.materials.append(door_m)
    sc = [0, 0, 0]; sc[ax] = 0.05; sc[side] = w; sc[2] = h
    for v in d.data.vertices:
        v.co.x *= sc[0]; v.co.y *= sc[1]; v.co.z *= sc[2]
        v.co[side] -= s * w * 0.5          # leaf extends inward from the hinge
    d.parent = o; d.matrix_parent_inverse.identity(); d.location = hinge
    ang = math.radians(OPEN_DEG) * s * END * (1 if ax == 0 else -1)
    d.rotation_euler[2] = ang
    for c in list(d.users_collection): c.objects.unlink(d)
    o.users_collection[0].objects.link(d)
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
print('[grandar] rear doors opened on', o.name, '(END=%d). Check with F12; if they are at the front, set END=-1.' % END)
