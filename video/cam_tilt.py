# Camera: look a bit more from above (raise the tilt) while keeping the same point in the centre of the frame.
# Run again for more; use a negative number to go back down.
MORE_DEG = 5.0          # degrees higher
import bpy, math
from mathutils import Vector, Matrix
sc = bpy.context.scene; cam = sc.camera
if cam.animation_data: cam.animation_data_clear()
mw = cam.matrix_world.copy(); loc = mw.translation.copy()
fwd = (mw.to_3x3() @ Vector((0, 0, -1))).normalized()
t = -loc.z / fwd.z if fwd.z < -1e-3 else 120.0
pivot = loc + fwd * t                                      # the point on the ground in the middle of the picture
right = (mw.to_3x3() @ Vector((1, 0, 0))).normalized()
R = Matrix.Rotation(math.radians(-MORE_DEG), 4, right)    # orbit upwards around the pivot
new_loc = pivot + (R @ (loc - pivot).to_4d()).to_3d()
e = (pivot - new_loc).to_track_quat('-Z', 'Y').to_euler('XYZ'); e.y = 0.0     # level horizon
cam.rotation_mode = 'XYZ'; cam.location = new_loc; cam.rotation_euler = e
bpy.ops.wm.save_mainfile()
el = math.degrees(math.asin(max(-1, min(1, (new_loc - pivot).normalized().z))))
print('[grandar] camera tilt: now %.1f deg above the ground (was %.1f); saved' % (el, el - MORE_DEG))
