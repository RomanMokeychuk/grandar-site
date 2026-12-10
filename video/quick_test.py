# Short test clip on this Mac: 3 seconds (75 frames), half resolution, EEVEE. Output: grandar_test.mp4 next to the .blend
SECONDS = 3
import bpy, os
sc = bpy.context.scene
sc['full_end'] = sc.get('full_end', sc.frame_end)
sc.frame_start = 1; sc.frame_end = 1 + SECONDS * sc.render.fps - 1
sc.render.resolution_percentage = 50
try: sc.render.engine = 'BLENDER_EEVEE'
except Exception: pass
try: sc.eevee.taa_render_samples = 48
except Exception: pass
ims = sc.render.image_settings
try: ims.media_type = 'VIDEO'
except Exception: pass
ims.file_format = 'FFMPEG'; f = sc.render.ffmpeg; f.format = 'MPEG4'; f.codec = 'H264'; f.constant_rate_factor = 'HIGH'
sc.render.filepath = '//grandar_test.mp4'
print('[grandar] test render: frames 1-%d at 50%% -> %s' % (sc.frame_end, bpy.path.abspath(sc.render.filepath)))
bpy.ops.render.render('INVOKE_DEFAULT', animation=True)
