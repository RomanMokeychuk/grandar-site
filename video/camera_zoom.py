# Bring the camera closer without breaking its slow drift. Values are absolute (relative to the original camera).
ZOOM = 1.15       # 1.0 = original, 1.25 = 25% closer, 1.5 = much closer
SHIFT_X = 0.0     # frame left/right: +0.05 moves the picture to the left, -0.05 to the right
SHIFT_Y = 0.0     # frame up/down:   +0.05 moves the picture down,   -0.05 up
import bpy
cam = bpy.context.scene.camera
if cam:
    d = cam.data
    if 'orig_lens' not in d: d['orig_lens'] = d.lens; d['orig_sx'] = d.shift_x; d['orig_sy'] = d.shift_y
    d.lens = d['orig_lens'] * ZOOM; d.shift_x = d['orig_sx'] * ZOOM ** 0 + SHIFT_X; d.shift_y = d['orig_sy'] + SHIFT_Y
    print('[grandar] camera lens %.1f mm (zoom x%.2f)' % (d.lens, ZOOM))
