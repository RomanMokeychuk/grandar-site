# Camera stays exactly where it is and only turns its view up (positive) or down (negative). Horizon stays level.
UP_DEG = 3.0
import bpy, math
sc = bpy.context.scene; cam = sc.camera
if cam.animation_data: cam.animation_data_clear()
cam.rotation_mode = 'XYZ'
e = cam.rotation_euler.copy(); e.x += math.radians(UP_DEG); e.y = 0.0
cam.rotation_euler = e
bpy.ops.wm.save_mainfile()
print('[grandar] camera turned %+.1f deg (now looks %.1f deg below the horizon); saved' % (UP_DEG, 90 - math.degrees(e.x)))
