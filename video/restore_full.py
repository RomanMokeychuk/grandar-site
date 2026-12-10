# Back to full video settings after a test: 300 frames, 100% resolution, output grandar_hero.mp4
import bpy
sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = 300; sc.render.resolution_percentage = 100
try: sc.eevee.taa_render_samples = 160
except Exception: pass
sc.render.filepath = '//grandar_hero.mp4'; bpy.ops.wm.save_mainfile(); print('[grandar] full settings restored, saved')
