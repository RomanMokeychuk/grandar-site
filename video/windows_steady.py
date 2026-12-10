# Office windows: no more switching on/off during the clip. All lit panes stay OFF (day) or all ON.
STATE = 'off'    # 'off' or 'on'
import bpy
n = 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    lit = (o.data.name in ('mesh_48', 'mesh_49')) or any(m and m.name.startswith('GD_windowlight') for m in o.data.materials)
    if not lit: continue
    ad = o.animation_data
    if ad and ad.action:
        for fc in [fc for fc in ad.action.fcurves if fc.data_path in ('hide_render', 'hide_viewport')]: ad.action.fcurves.remove(fc)
    hide = STATE == 'off'
    o.hide_render = hide; o.hide_viewport = hide; n += 1
bpy.ops.wm.save_mainfile()
print('[grandar] office window lights:', STATE, '- panes:', n, '(saved)')
