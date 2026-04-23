"""
Milestone 7 Fixup: Re-export Possible Stones as textured GLB
Loads each OBJ, assigns the color.png as diffuse texture, exports as GLB.

Run with:
/Applications/Blender.app/Contents/MacOS/Blender --background --python milestone_7/export_glb.py
"""

import bpy
from mathutils import Vector
import os
import glob as globmod

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for coll in [bpy.data.meshes, bpy.data.materials, bpy.data.images,
                 bpy.data.lights, bpy.data.cameras, bpy.data.worlds]:
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


def process_folder(folder_path):
    folder_name = os.path.basename(folder_path)
    obj_path = os.path.join(folder_path, "possible_stone.obj")
    tex_path = os.path.join(folder_path, "color.png")
    glb_path = os.path.join(folder_path, "possible_stone.glb")

    if not os.path.exists(obj_path):
        print(f"   SKIP {folder_name}: no OBJ")
        return False
    if not os.path.exists(tex_path):
        print(f"   SKIP {folder_name}: no color.png")
        return False

    clear_scene()

    # Import OBJ
    try:
        bpy.ops.wm.obj_import(filepath=obj_path)
    except AttributeError:
        bpy.ops.import_scene.obj(filepath=obj_path)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    if not meshes:
        print(f"   SKIP {folder_name}: no mesh imported")
        return False

    obj = meshes[0]

    # Build a proper material with the color texture
    mat = bpy.data.materials.new(name="PossibleStone")
    mat.use_nodes = True
    tree = mat.node_tree
    for n in list(tree.nodes):
        tree.nodes.remove(n)

    # Texture Image node
    tex_node = tree.nodes.new('ShaderNodeTexImage')
    tex_node.location = (-400, 300)
    img = bpy.data.images.load(tex_path)
    img.colorspace_settings.name = 'sRGB'
    tex_node.image = img

    # Principled BSDF
    principled = tree.nodes.new('ShaderNodeBsdfPrincipled')
    principled.location = (0, 300)
    principled.inputs['Roughness'].default_value = 0.85

    # Output
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location = (400, 300)

    tree.links.new(tex_node.outputs['Color'], principled.inputs['Base Color'])
    tree.links.new(principled.outputs['BSDF'], output.inputs['Surface'])

    # Assign material
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    # Export GLB
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format='GLB',
        export_image_format='AUTO'
    )
    print(f"   ✓ {folder_name} → {os.path.basename(glb_path)}")
    return True


def main():
    print("\n" + "=" * 60)
    print("   RE-EXPORT: OBJ → Textured GLB")
    print("=" * 60)

    folders = sorted(globmod.glob(os.path.join(SCRIPT_DIR, "ps_*")))
    ok = 0
    for folder in folders:
        if os.path.isdir(folder):
            if process_folder(folder):
                ok += 1

    print(f"\n   Done: {ok}/{len(folders)} exported")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
