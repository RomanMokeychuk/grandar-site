# Backlit wall logo: a warm light hidden between the letters and the wall washes the wall around the letters (halo),
# plus two small spotlights under the canopy edge light the letters from below. Run again to change the numbers.
HALO = 900        # watts of the halo behind the letters (0 = off)
SPOTS = 1200      # watts of each spotlight on the letters (0 = off)
COLOR = (1.0, 0.86, 0.62)
import bpy, math
from mathutils import Vector
for n in ('logo_backlight', 'logo_spot_L', 'logo_spot_R'):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o)
parts = [o for o in bpy.data.objects if o.type == 'CURVE' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith(('GD_logo3d', 'GD_logo_tan', 'GD_logo_teal'))]
P = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
coll = bpy.data.collections.get('GRANDAR') or bpy.context.scene.collection
if P:
    x0, x1 = min(p.x for p in P), max(p.x for p in P); z0, z1 = min(p.z for p in P), max(p.z for p in P); wall = max(p.y for p in P); front = min(p.y for p in P)
    if HALO:
        l = bpy.data.lights.new('logo_backlight', 'AREA'); l.shape = 'RECTANGLE'; l.size = (x1 - x0) * 0.92; l.size_y = (z1 - z0) * 0.8; l.energy = HALO; l.color = COLOR
        o = bpy.data.objects.new('logo_backlight', l); coll.objects.link(o); o.location = ((x0 + x1) / 2, wall - 0.06, (z0 + z1) / 2); o.rotation_euler = (math.radians(90), 0, 0)
        try: o.visible_camera = False
        except Exception: pass
    if SPOTS:
        for nm, fx in (('logo_spot_L', 0.3), ('logo_spot_R', 0.7)):
            l = bpy.data.lights.new(nm, 'SPOT'); l.energy = SPOTS; l.color = COLOR; l.spot_size = math.radians(55); l.spot_blend = 0.6; l.shadow_soft_size = 0.2
            o = bpy.data.objects.new(nm, l); coll.objects.link(o)
            tgt = Vector((x0 + (x1 - x0) * fx, wall, (z0 + z1) / 2)); o.location = Vector((tgt.x, front - 2.2, z0 - 1.2))
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (tgt - o.location).to_track_quat('-Z', 'Y')
    try:
        e = bpy.context.scene.eevee; e.use_bloom = True; e.bloom_threshold = 1.2; e.bloom_intensity = 0.03
    except Exception: pass
    bpy.ops.wm.save_mainfile()
    print('[grandar] logo lighting: halo %d W, spots %d W, saved' % (HALO, SPOTS))
else: print('[grandar] 3D logo not found')
