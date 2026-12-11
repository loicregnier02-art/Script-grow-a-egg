"""Example v8: RELL Seas-style weapon set - katana, cutlass, greatsword, shadow blade, flintlock.
Run: blender -b --factory-startup -P example_weapons.py -- out/weapons          (QUICK=1 env: shapes only, no bake)
Each weapon -> its own MeshPart FBX + 512 colour map (Tool.Handle), then a lineup preview."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rbx_blender import *
from rbx_weapons import *

reset(); OUT = out_dir(); QUICK = os.environ.get('QUICK')
m = weapon_mats()
SET = [('Katana', lambda: katana('Katana', m)), ('Cutlass', lambda: cutlass('Cutlass', m)),
       ('Greatsword', lambda: greatsword('Greatsword', m)), ('ShadowBlade', lambda: dark_blade('ShadowBlade')),
       ('Flintlock', lambda: flintlock('Flintlock', m, 1.0))]
done = []
for i, (nm, fn) in enumerate(SET):
    parts = [p for p in fn() if p]
    if QUICK:
        for p in parts:
            if nm == 'Flintlock':
                p.matrix_world = Matrix.Rotation(1.5708, 4, 'Z') @ p.matrix_world
            p.location.x += i * 2.6
        continue
    w = finalize(parts, nm, max_tris=6000)
    bake_painted(w, os.path.join(OUT, f'{nm}_color.png'), size=512)
    export_fbx([w], os.path.join(OUT, f'{nm}.fbx'))
    if nm == 'Flintlock':
        w.rotation_euler.z = 1.5708                      # lineup only (the FBX is already exported barrel -Y)
    w.location.x = i * 2.6; done.append(w)
bpy.context.view_layer.update()
preview(os.path.join(OUT, 'Weapons_' + ('quick' if QUICK else 'preview')), views=((8, 6), (-25, 12)), res=(1200, 700))
