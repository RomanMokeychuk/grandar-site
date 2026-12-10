# Fixes from the review: perspective camera + thirds grid, render shows exactly what the viewport shows
# (no hidden duplicate tree sets), logo lifted above the canopy rods. Saves the file.
import bpy
sc = bpy.context.scene
cam = sc.camera
if cam:
    cam.data.type = 'PERSP'
    cam.data.show_composition_thirds = True
    print('[grandar] camera: perspective, lens %.0f mm, thirds grid on' % cam.data.lens)
def walk(lc):
    yield lc
    for c in lc.children: yield from walk(c)
for lc in walk(bpy.context.view_layer.layer_collection):
    c = lc.collection
    if c is sc.collection: continue
    hidden = lc.exclude or lc.hide_viewport or c.hide_viewport
    if c.hide_render != hidden:
        c.hide_render = hidden
        print('[grandar] collection %-20s render %s' % (c.name, 'OFF (hidden in viewport)' if hidden else 'ON'))
import subprocess, os, time
p = os.path.expanduser('~/Downloads/g_logo_size.py')
subprocess.run(['curl', '-L', '-s', '-o', p, 'https://github.com/RomanMokeychuk/grandar-site/raw/main/video/logo_size.py?v=%d' % time.time()], check=True)
exec(compile(open(p).read(), 'logo_size', 'exec'), {'__name__': '__main__'})
bpy.ops.wm.save_mainfile()
print('[grandar] advice fixes done (saved)')
