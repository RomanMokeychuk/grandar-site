# Time of day for the video.
#   MODE = 'day'    -> clean early-afternoon light, office lights off, logo light off
#   MODE = 'sunset' -> the clip starts in the afternoon and slides into a warm golden evening:
#                      the sun goes down, office windows and the logo light up while the trucks move
MODE = 'day'
import bpy, math
from mathutils import Vector
sc = bpy.context.scene; sc.frame_end = min(sc.frame_end, 300); F0, F1 = sc.frame_start, sc.frame_end   # the video is 12 s = 300 frames
sun = bpy.data.objects.get('sun'); world = sc.world
bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None) if world and world.use_nodes else None
wl = bpy.data.materials.get('GD_windowlight'); win = next((n for n in wl.node_tree.nodes if n.type == 'EMISSION'), None) if wl else None
paint = bpy.data.materials.get('GD_paint')
lob = next((n for n in paint.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY' and any(l.to_socket.name == 'Emission Strength' for l in n.outputs[0].links)), None) if paint else None
halo, spots = bpy.data.objects.get('logo_backlight'), [bpy.data.objects.get(n) for n in ('logo_spot_L', 'logo_spot_R')]
az = math.atan2(-0.62, -0.42)
def sun_dir(el): return Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
STATES = {   # elevation, sun energy, sun colour, sky colour, sky strength, windows, lobby, halo W, spots W, exposure
 'day':     (math.radians(34), 6.0, (1.0, 0.86, 0.66), (0.55, 0.66, 0.86), 0.5, 0.25, 0.4, 0, 0, 0.0),   # warm, contrasty sun
 'evening': (math.radians(9), 2.6, (1.0, 0.58, 0.32), (0.42, 0.47, 0.62), 0.4, 5.0, 4.0, 1500, 1400, 0.25),
}
def clear(idb):
    if idb and idb.animation_data: idb.animation_data_clear()
for x in (sun, sun.data if sun else None, world, wl.node_tree if wl else None, paint.node_tree if paint else None, halo, halo.data if halo else None, sc):
    clear(x)
for s in spots:
    if s: clear(s.data)
def apply(st, frame=None):
    el, se, sc_, sky, sks, w, lb, hw, sw, ex = STATES[st]
    def key(owner, path):
        if frame is not None: owner.keyframe_insert(path, frame=frame)
    if sun:
        sun.rotation_mode = 'QUATERNION'; sun.rotation_quaternion = sun_dir(el).to_track_quat('Z', 'Y'); key(sun, 'rotation_quaternion')
        sun.data.energy = se; key(sun.data, 'energy'); sun.data.color = sc_; key(sun.data, 'color')
    if bg:
        bg.inputs['Color'].default_value = (*sky, 1); key(bg.inputs['Color'], 'default_value')
        bg.inputs['Strength'].default_value = sks; key(bg.inputs['Strength'], 'default_value')
    if win: win.inputs['Strength'].default_value = w; key(win.inputs['Strength'], 'default_value')
    if lob: lob.inputs[1].default_value = lb; key(lob.inputs[1], 'default_value')
    if halo: halo.data.energy = hw; key(halo.data, 'energy')
    for s in spots:
        if s: s.data.energy = sw; key(s.data, 'energy')
    sc.view_settings.exposure = ex; key(sc.view_settings, 'exposure')
if sun: sun.data.angle = math.radians(2.5)           # crisp but soft-edged shadows
try: sc.view_settings.look = 'Medium High Contrast'
except Exception: pass
for c in bpy.data.collections:                       # only one set of gardens in the render
    if c.name.startswith('gardens_soft'): c.hide_render = True
if MODE == 'sunset':
    apply('day', F0); apply('day', F0 + int((F1 - F0) * 0.15)); apply('evening', F1)
else:
    apply('day')
bpy.ops.wm.save_mainfile()
print('[grandar] time of day:', MODE, 'frames', F0, '-', F1, '(saved)')
