import bpy
# usage: blender -b --factory-startup --python export.py -- <project>/<character>.blend   -> writes <character>.glb and .fbx next to it
import sys, os
BLEND = sys.argv[sys.argv.index("--") + 1]; OUT = os.path.splitext(BLEND)[0]
bpy.ops.wm.open_mainfile(filepath=BLEND)
bpy.ops.object.select_all(action='DESELECT')
if "Icosphere" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["Icosphere"])  # rig helper, not part of the character
for ob in bpy.data.objects:
    if ob.type in ("MESH", "ARMATURE") and ob.name != "Icosphere" and not ob.hide_render: ob.select_set(True)
# Preview is emission-only (unlit); Roblox reads base colour, so feed the emission's colour/texture into a Principled for the export (file not saved).
for m in bpy.data.materials:
    if not (m.use_nodes and m.users): continue
    nt = m.node_tree; out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    em = next((n for n in nt.nodes if n.type == 'EMISSION'), None)
    if not (out and em): continue
    bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) or nt.nodes.new("ShaderNodeBsdfPrincipled")
    c = em.inputs["Color"]
    if c.is_linked: nt.links.new(c.links[0].from_socket, bs.inputs["Base Color"])
    else: bs.inputs["Base Color"].default_value = c.default_value
    bs.inputs["Roughness"].default_value = 1.0; bs.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bs.outputs[0], out.inputs["Surface"])
# Roblox reads only the first UV channel: keep just SheetUV.
for ob in bpy.data.objects:
    if ob.type == 'MESH' and "SheetUV" in ob.data.uv_layers:
        for uvl in [u for u in ob.data.uv_layers if u.name != "SheetUV"]: ob.data.uv_layers.remove(uvl)
        assert ob.data.uv_layers[0].name == "SheetUV"
bpy.context.view_layer.objects.active = bpy.data.objects["Object_4"]
bpy.ops.export_scene.gltf(filepath=OUT + ".glb", use_selection=True, export_apply=True)
bpy.ops.export_scene.fbx(filepath=OUT + ".fbx", use_selection=True, use_mesh_modifiers=True, path_mode='COPY', embed_textures=True, add_leaf_bones=False)
print("EXPORTED", [o.name for o in bpy.context.selected_objects])
