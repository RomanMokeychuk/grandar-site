# Render an uploaded GRANDAR .blend in Colab: Cycles on the GPU, video out.
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = dict(a.split('=', 1) for a in A if '=' in a)
sc = bpy.data.scenes.get(opt.get('scene', 'Scene')) or bpy.context.scene   # scene 1 = 'Scene', scene 2 = 'GRANDAR 2'
if bpy.context.window: bpy.context.window.scene = sc
print('[grandar] scene:', sc.name, 'frames', sc.frame_start, '-', sc.frame_end)
sc.render.engine = 'CYCLES'; c = sc.cycles
c.samples = int(opt.get('samples', 32)); c.use_denoising = True
for k, v in (('use_adaptive_sampling', True), ('adaptive_threshold', 0.04), ('max_bounces', 4), ('diffuse_bounces', 2), ('glossy_bounces', 2), ('transmission_bounces', 2), ('transparent_max_bounces', 4), ('caustics_reflective', False), ('caustics_refractive', False), ('use_light_tree', True)):
    try: setattr(c, k, v)
    except Exception: pass
sc.render.use_persistent_data = True
for k, v in (('denoiser', 'OPENIMAGEDENOISE'), ('denoising_use_gpu', True), ('preview_denoiser', 'OPENIMAGEDENOISE'), ('use_preview_denoising', False)):   # OptiX denoiser fails on Colab drivers
    try: setattr(c, k, v)
    except Exception: pass
pr = bpy.context.preferences.addons['cycles'].preferences
for dt in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = dt; pr.get_devices()
        if any(d.type == dt for d in pr.devices):
            for d in pr.devices: d.use = d.type == dt
            c.device = 'GPU'; print('[grandar] GPU', dt); break
    except Exception: pass
vs = sc.view_settings; vs.exposure = float(opt.get('exposure', 0.45))   # brighter picture (0 = as set in Blender)
print('[grandar] exposure', vs.exposure, 'look', vs.look)
rx = int(opt.get('res', 1920)); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, rx * 9 // 16, 100
if 'frames' in opt: a, b = opt['frames'].split('-'); sc.frame_start, sc.frame_end = int(a), int(b)
ims = sc.render.image_settings
try: ims.media_type = 'VIDEO'
except Exception: pass
ims.file_format = 'FFMPEG'; f = sc.render.ffmpeg; f.format = 'MPEG4'; f.codec = 'H264'; f.constant_rate_factor = 'PERC_LOSSLESS'; f.ffmpeg_preset = 'BEST'; f.gopsize = 25
sc.render.filepath = opt.get('out', '/content/grandar_hero.mp4')
missing = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))]
if missing: print('[grandar] WARNING missing textures (pack them in Blender: File > External Data > Pack Resources):', missing)
if opt.get('still'):
    sc.frame_set(int(opt['still'])); ims.file_format = 'PNG'; sc.render.filepath = '/content/preview.png'; bpy.ops.render.render(write_still=True, scene=sc.name)
else:
    bpy.ops.render.render(animation=True, scene=sc.name)
print('[grandar] done')
