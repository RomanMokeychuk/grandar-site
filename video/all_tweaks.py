# Re-applies all our tweaks to the open scene in one go (safe to run again):
# drawbar axle, chrome rims, trailer paint, soft gold tractors, brand-colour wall logo (bigger), truck logos, camera zoom
import subprocess, os, time
names = ['jumbo_axle', 'chrome_wheels', 'trailers_paint', 'tractors_soft', 'logo_colors', 'logo_size', 'truck_logos', 'camera_zoom']
for n in names:
    p = os.path.expanduser('~/Downloads/grandar_%s.py' % n)
    subprocess.run(['curl', '-L', '-s', '-o', p, 'https://github.com/RomanMokeychuk/grandar-site/raw/main/video/%s.py?v=%d' % (n, time.time())], check=True)
    exec(compile(open(p).read(), p, 'exec'), {'__name__': '__main__'})
import bpy
bpy.ops.wm.save_mainfile()
print('[grandar] ALL TWEAKS APPLIED AND SAVED')
