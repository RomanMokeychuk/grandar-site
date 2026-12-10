# Emons-like framing: the dock wall runs diagonally, the logo sits upper-middle, the office fills the right edge,
# trucks in the foreground. The camera slowly pushes in during the 12-second clip. Tune the numbers and run again.
TARGET = (288.0, 28.0, 4.0)   # point the camera looks at (x along the wall, y towards the yard, z height)
DIST = 118.0                  # distance in metres (smaller = closer)
YAW = 46.0                    # degrees: bigger = more from the office side
PITCH = 30.0                  # degrees above the horizon (bigger = more from above, smaller = lower camera)
FOV = 20.6                    # vertical field of view in degrees (smaller = more zoom)
SHIFT_X = -0.21               # frame offset: leaves room for the text card on the left of the site
PUSH = 0.05                   # slow push-in over the clip (0 = static camera)
import bpy, math
from mathutils import Vector
sc = bpy.context.scene; cam = sc.camera
if cam:
    if cam.animation_data: cam.animation_data_clear()
    d = cam.data; d.sensor_fit = 'VERTICAL'; d.angle_y = math.radians(FOV); d.shift_x = SHIFT_X; d.shift_y = 0
    t = Vector(TARGET); cam.rotation_mode = 'XYZ'
    for fr, k in ((sc.frame_start, 0.0), (sc.frame_end, 1.0)):
        y = math.radians(YAW + 2.0 * k); p = math.radians(PITCH); r = DIST * (1 + PUSH / 2 - PUSH * k)
        cam.location = t + Vector((r * math.sin(y) * math.cos(p), -r * math.cos(y) * math.cos(p), r * math.sin(p)))
        e = (t - cam.location).to_track_quat('-Z', 'Y').to_euler('XYZ'); e.y = 0.0     # Y = 0: horizon perfectly level
        cam.rotation_euler = e
        cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_euler', frame=fr)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'SINE'
    bpy.ops.wm.save_mainfile()
    print('[grandar] camera set (Emons framing), saved')
