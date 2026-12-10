"""Aperçu géométrique rapide (Workbench, quelques secondes) avant le build complet (bakes ~10 min).
QUICK=1 blender -b -P knight.py -- OUT  ->  OUT/<name>_quick.png (face, 3/4, profil, dos, 3/4 dos)."""
import math, os
import bpy
from mathutils import Vector


def quick_view(ch, out_png, colors, res=420, views=(0, 35, 90, 180, 215), extra=None):
    zoom = os.environ.get('QZOOM')  # 'scale,z' : gros plan
    zs, zz = (float(v) for v in zoom.split(',')) if zoom else (9.2, 3.6)
    for part, piece, objs in ch.pieces:
        for o in objs:
            m = o.active_material
            key = m.name.split('.')[0] if m else ''
            o.color = (*colors.get(key, (0.6, 0.6, 0.6)), 1)
    S = bpy.context.scene; S.render.engine = 'BLENDER_WORKBENCH'
    sh = S.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True
    sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.show_object_outline = True
    S.render.resolution_x, S.render.resolution_y = res, int(res * 1.45); S.render.film_transparent = False
    S.world = S.world or bpy.data.worlds.new('w')
    cam = bpy.data.objects.new('qcam', bpy.data.cameras.new('qcam')); S.collection.objects.link(cam); S.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = zs
    tiles = []
    for i, yaw in enumerate(views):
        a = math.radians(yaw); d = 20
        cam.location = (math.sin(a) * d, -math.cos(a) * d, zz)
        cam.rotation_euler = (math.radians(90), 0, a)
        p = out_png.replace('.png', f'_{i}.png'); S.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
    try:
        from PIL import Image
        ims = [Image.open(t) for t in tiles]; W = Image.new('RGB', (sum(i.width for i in ims), ims[0].height))
        x = 0
        for im in ims:
            W.paste(im, (x, 0)); x += im.width
        W.save(out_png)
        for t in tiles:
            os.remove(t)
    except ImportError:
        pass
    return out_png


def hexrgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
