"""
Milestone 7: Possible Stones — Skin-Swapped + Noise Deformation
Takes the M6 mixed stones (body of one stone + baked skin of another)
and applies M1-style combined noise deformation to the geometry,
creating "impossible" geological forms that never existed in nature.

The baked UV texture warps naturally with the geometry — this is intentional,
as the skin stretches and distorts like a geological process would.

Run with:
/Applications/Blender.app/Contents/MacOS/Blender --background --python milestone_7/possible_stones.py
"""

import bpy
import bmesh
from mathutils import Vector, noise
import math
import os
import random
import struct

# ============================================================================
# CONFIGURATION
# ============================================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
M6_DIR = os.path.join(PROJECT_DIR, "milestone_6")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "milestone_7")

CANDIDATES_PER_MIX = 3
BAKE_RES = 4096

# The 11 M6 mix folders (body_stone x skin_stone)
MIX_FOLDERS = [
    "mix_01_scoria_x_calcite",
    "mix_02_calcite_x_scoria",
    "mix_03_kurkar_x_flint",
    "mix_04_limestone_x_patflint",
    "mix_05_patflint_x_kurkar",
    "mix_06_flintjlm_x_scoria",
    "mix_07_flintgolan_x_calcite",
    "mix_08_talahmar_x_kurkar",
    "mix_09_scoria_x_talahmar",
    "mix_10_calcite_x_flintjlm",
    "mix_11_kurkar_x_flintgolan",
]


# ============================================================================
# SCENE HELPERS
# ============================================================================

def clear_scene():
    """Remove all objects and orphan data from the scene."""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for coll in [bpy.data.meshes, bpy.data.materials, bpy.data.images,
                 bpy.data.lights, bpy.data.cameras, bpy.data.worlds]:
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


def import_glb(filepath):
    """Import a GLB and return the mesh object."""
    existing = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    meshes = [o for o in bpy.data.objects if o not in existing and o.type == 'MESH']
    if not meshes:
        raise ValueError(f"No mesh in {filepath}")
    if len(meshes) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
    return meshes[0]


def duplicate_object(obj):
    """Create a deep copy of an object and its mesh data."""
    new_obj = obj.copy()
    new_obj.data = obj.data.copy()
    # Deep-copy materials so noise candidates don't interfere
    for i, mat in enumerate(obj.data.materials):
        if mat:
            new_obj.data.materials[i] = mat.copy()
    bpy.context.collection.objects.link(new_obj)
    return new_obj


def get_mesh_bounds(obj):
    """Return (dimensions_vector, center_vector) of the mesh bounding box."""
    bbox_corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(v.x for v in bbox_corners),
                 min(v.y for v in bbox_corners),
                 min(v.z for v in bbox_corners)))
    mx = Vector((max(v.x for v in bbox_corners),
                 max(v.y for v in bbox_corners),
                 max(v.z for v in bbox_corners)))
    return mx - mn, (mn + mx) / 2


# ============================================================================
# NOISE FUNCTIONS (ported from M1, moderate intensity)
# ============================================================================

def apply_perlin_noise(obj, frequency, amplitude, seed):
    """Displace vertices along normals using Perlin noise."""
    random.seed(seed)
    offset = Vector((random.uniform(0, 1000),
                     random.uniform(0, 1000),
                     random.uniform(0, 1000)))
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()

    for vert in bm.verts:
        world_pos = obj.matrix_world @ vert.co
        noise_pos = (world_pos + offset) * frequency
        noise_value = noise.noise(noise_pos)
        normal = vert.normal.normalized()
        vert.co += normal * noise_value * amplitude

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def apply_fractal_noise(obj, octaves, persistence, lacunarity,
                        base_frequency, amplitude, seed):
    """Displace vertices using fractal Brownian motion."""
    random.seed(seed)
    offset = Vector((random.uniform(0, 1000),
                     random.uniform(0, 1000),
                     random.uniform(0, 1000)))
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()

    for vert in bm.verts:
        world_pos = obj.matrix_world @ vert.co
        total_noise = 0.0
        freq = base_frequency
        amp = 1.0
        max_amp = 0.0

        for _ in range(octaves):
            noise_pos = (world_pos + offset) * freq
            total_noise += noise.noise(noise_pos) * amp
            max_amp += amp
            freq *= lacunarity
            amp *= persistence

        total_noise /= max_amp
        normal = vert.normal.normalized()
        vert.co += normal * total_noise * amplitude

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def apply_geometric_deform(obj, twist_angle, bend_factor, scale_factors, seed):
    """Apply twist, bend, and non-uniform scale to geometry."""
    random.seed(seed)
    dimensions, center = get_mesh_bounds(obj)
    height = dimensions.z

    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()

    for vert in bm.verts:
        co = vert.co.copy()

        # Twist around Z
        if height > 0:
            twist_amount = (co.z - center.z) / height * twist_angle
            cos_t = math.cos(twist_amount)
            sin_t = math.sin(twist_amount)
            new_x = co.x * cos_t - co.y * sin_t
            new_y = co.x * sin_t + co.y * cos_t
            co.x = new_x
            co.y = new_y

        # Bend along X
        if height > 0 and bend_factor != 0:
            bend_amount = (co.z - center.z) / height * bend_factor
            co.x += bend_amount * dimensions.x

        # Non-uniform scale relative to center
        co.x = center.x + (co.x - center.x) * scale_factors[0]
        co.y = center.y + (co.y - center.y) * scale_factors[1]
        co.z = center.z + (co.z - center.z) * scale_factors[2]

        vert.co = co

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def apply_combined_noise_moderate(obj, seed):
    """
    Apply layered combined noise at MODERATE intensity.
    Geometric twist/bend → fractal fBm → fine perlin detail.
    The stone stays recognizable but gains impossible surface character.
    """
    random.seed(seed)
    dimensions, _ = get_mesh_bounds(obj)
    base_size = max(dimensions)

    # Layer 1: Subtle geometric deformation
    twist = random.uniform(-0.08, 0.08)
    bend = random.uniform(-0.04, 0.04)
    scale = [random.uniform(0.92, 1.08) for _ in range(3)]
    apply_geometric_deform(obj, twist, bend, scale, seed)

    # Layer 2: Fractal noise for base variation
    apply_fractal_noise(
        obj,
        octaves=3,
        persistence=0.5,
        lacunarity=2.0,
        base_frequency=random.uniform(3, 5) / base_size,
        amplitude=base_size * random.uniform(0.03, 0.06),
        seed=seed + 1000
    )

    # Layer 3: Fine perlin detail
    apply_perlin_noise(
        obj,
        frequency=random.uniform(8, 12) / base_size,
        amplitude=base_size * random.uniform(0.008, 0.02),
        seed=seed + 2000
    )


# ============================================================================
# QUALITY METRIC
# ============================================================================

def displacement_quality(original_verts, deformed_obj):
    """
    Score a deformation by how evenly distributed the displacement is.
    Lower score = better (fewer extreme outlier spikes).
    Returns the ratio of max displacement to mean displacement.
    """
    mesh = deformed_obj.data
    if len(mesh.vertices) != len(original_verts):
        return float('inf')

    displacements = []
    for i, vert in enumerate(mesh.vertices):
        d = (vert.co - original_verts[i]).length
        displacements.append(d)

    if not displacements:
        return float('inf')

    mean_d = sum(displacements) / len(displacements)
    max_d = max(displacements)

    if mean_d < 1e-8:
        return 0.0

    return max_d / mean_d


def store_vertex_positions(obj):
    """Snapshot all vertex positions for quality comparison."""
    return [v.co.copy() for v in obj.data.vertices]


# ============================================================================
# EXPORT
# ============================================================================

def export_obj(obj, filepath):
    """Export object as OBJ with MTL."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    try:
        bpy.ops.wm.obj_export(filepath=filepath, export_selected_objects=True)
    except AttributeError:
        bpy.ops.export_scene.obj(filepath=filepath, use_selection=True)
    print(f"      Exported OBJ: {filepath}")


def copy_texture(src_dir, dst_dir, filename="color.png"):
    """Copy the baked color texture from M6 to M7 output."""
    import shutil
    src = os.path.join(src_dir, "mixed_color.png")
    dst = os.path.join(dst_dir, filename)
    if os.path.exists(src):
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"      Copied texture: {dst}")
        return dst
    else:
        print(f"      WARNING: Source texture not found: {src}")
        return None


# ============================================================================
# RENDERING
# ============================================================================

def render_preview(obj, filepath):
    """Render a preview of the stone with 3-point lighting."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64
    scene.cycles.device = 'CPU'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False

    dims, center = get_mesh_bounds(obj)
    size = dims.length

    # World background
    world = bpy.data.worlds.new("StoneWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs['Color'].default_value = (0.85, 0.85, 0.85, 1.0)
    bg.inputs['Strength'].default_value = 2.0

    # Camera
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cam_obj.location = center + Vector((size * 0.9, -size * 0.9, size * 0.6))
    direction = center - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    # 3-point lighting
    cleanup = [cam_obj]
    light_specs = [
        ("Key",  Vector((size, -size * 0.5, size * 1.2)), 1500, size * 2.5),
        ("Fill", Vector((-size * 0.8, -size, size * 0.5)), 800, size * 3),
        ("Back", Vector((-size * 0.3, size, size * 0.8)), 600, size * 2),
    ]
    for name, offset, energy, light_size in light_specs:
        ld = bpy.data.lights.new(name, 'AREA')
        ld.energy = energy
        ld.size = light_size
        lo = bpy.data.objects.new(name, ld)
        lo.location = center + offset
        bpy.context.collection.objects.link(lo)
        cleanup.append(lo)

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"      Rendered: {filepath}")

    for lo in cleanup:
        bpy.data.objects.remove(lo, do_unlink=True)


# ============================================================================
# CONTACT SHEET
# ============================================================================

def make_contact_sheet(image_paths, output_path, cols=4, thumb_w=480, thumb_h=270):
    """Combine preview images into a grid contact sheet using Blender's compositor."""
    try:
        from PIL import Image
        _make_contact_sheet_pil(image_paths, output_path, cols, thumb_w, thumb_h)
        return
    except ImportError:
        pass

    # Fallback: use bpy image compositing
    _make_contact_sheet_bpy(image_paths, output_path, cols, thumb_w, thumb_h)


def _make_contact_sheet_pil(image_paths, output_path, cols, thumb_w, thumb_h):
    """PIL-based contact sheet (if available)."""
    from PIL import Image
    rows = math.ceil(len(image_paths) / cols)
    sheet = Image.new('RGB', (cols * thumb_w, rows * thumb_h), (30, 30, 30))

    for i, path in enumerate(image_paths):
        if not os.path.exists(path):
            continue
        img = Image.open(path)
        img.thumbnail((thumb_w, thumb_h), Image.LANCZOS)
        x = (i % cols) * thumb_w + (thumb_w - img.width) // 2
        y = (i // cols) * thumb_h + (thumb_h - img.height) // 2
        sheet.paste(img, (x, y))

    sheet.save(output_path)
    print(f"   Contact sheet (PIL): {output_path}")


def _make_contact_sheet_bpy(image_paths, output_path, cols, thumb_w, thumb_h):
    """
    Fallback contact sheet using Blender image API.
    Loads each preview, downscales, and composites onto a single image.
    """
    rows = math.ceil(len(image_paths) / cols)
    w = cols * thumb_w
    h = rows * thumb_h

    sheet = bpy.data.images.new("ContactSheet", w, h, alpha=False)
    # Fill with dark gray
    pixels = [0.12, 0.12, 0.12, 1.0] * (w * h)

    for i, path in enumerate(image_paths):
        if not os.path.exists(path):
            continue
        img = bpy.data.images.load(path)
        iw, ih = img.size
        # Compute scale to fit thumbnail
        scale = min(thumb_w / iw, thumb_h / ih)
        tw = int(iw * scale)
        th = int(ih * scale)

        col = i % cols
        row = i // cols
        ox = col * thumb_w + (thumb_w - tw) // 2
        oy = h - (row + 1) * thumb_h + (thumb_h - th) // 2  # flip Y

        src_pixels = list(img.pixels)
        for py in range(th):
            for px in range(tw):
                # Sample from source (nearest neighbor)
                sx = int(px / scale)
                sy = int(py / scale)
                if sx >= iw:
                    sx = iw - 1
                if sy >= ih:
                    sy = ih - 1
                si = (sy * iw + sx) * 4
                di = ((oy + py) * w + (ox + px)) * 4
                if 0 <= ox + px < w and 0 <= oy + py < h and si + 3 < len(src_pixels):
                    pixels[di] = src_pixels[si]
                    pixels[di + 1] = src_pixels[si + 1]
                    pixels[di + 2] = src_pixels[si + 2]
                    pixels[di + 3] = 1.0

        bpy.data.images.remove(img)

    sheet.pixels = pixels
    sheet.filepath_raw = output_path
    sheet.file_format = 'PNG'
    sheet.save()
    bpy.data.images.remove(sheet)
    print(f"   Contact sheet (bpy): {output_path}")


# ============================================================================
# MAIN PIPELINE
# ============================================================================

def process_mix(mix_folder):
    """Process one M6 mix: load, deform with best candidate, export."""
    m6_dir = os.path.join(M6_DIR, mix_folder)
    glb_path = os.path.join(m6_dir, "mixed.glb")

    if not os.path.exists(glb_path):
        print(f"   SKIP: {glb_path} not found")
        return None

    ps_name = mix_folder.replace("mix_", "ps_")
    out_dir = os.path.join(OUTPUT_DIR, ps_name)

    header = mix_folder.replace("mix_", "").replace("_", " ").title()
    print(f"\n{'=' * 60}")
    print(f"  {header}")
    print(f"{'=' * 60}")

    clear_scene()

    # Import M6 mixed stone
    print("   [1/5] Importing M6 mixed stone ...")
    original = import_glb(glb_path)
    original.name = "Original"
    print(f"      Verts: {len(original.data.vertices):,}  "
          f"Faces: {len(original.data.polygons):,}")

    # Store original positions for quality comparison
    orig_verts = store_vertex_positions(original)

    # Generate candidates and pick best
    print(f"   [2/5] Generating {CANDIDATES_PER_MIX} candidates ...")
    best_obj = None
    best_score = float('inf')
    best_seed = None

    base_seed = hash(mix_folder) % (2**31)

    for c in range(CANDIDATES_PER_MIX):
        candidate = duplicate_object(original)
        candidate.name = f"Candidate_{c}"
        seed = base_seed + c * 7919  # spread seeds apart

        apply_combined_noise_moderate(candidate, seed)

        score = displacement_quality(orig_verts, candidate)
        print(f"      Candidate {c+1}: seed={seed}, quality={score:.2f}")

        if score < best_score:
            # Remove previous best
            if best_obj is not None:
                bpy.data.objects.remove(best_obj, do_unlink=True)
            best_obj = candidate
            best_score = score
            best_seed = seed
        else:
            bpy.data.objects.remove(candidate, do_unlink=True)

    print(f"      → Winner: seed={best_seed}, quality={best_score:.2f}")

    # Remove the undeformed original
    bpy.data.objects.remove(original, do_unlink=True)
    best_obj.name = "PossibleStone"

    # Copy texture from M6
    print("   [3/5] Copying texture ...")
    tex_path = copy_texture(m6_dir, out_dir)

    # Export OBJ
    print("   [4/5] Exporting OBJ ...")
    obj_path = os.path.join(out_dir, "possible_stone.obj")
    export_obj(best_obj, obj_path)

    # Render preview
    print("   [5/5] Rendering preview ...")
    preview_path = os.path.join(out_dir, "preview.png")
    render_preview(best_obj, preview_path)

    print(f"   ✓ {ps_name} complete")
    return preview_path


def main():
    print("\n" + "=" * 60)
    print("   MILESTONE 7 — POSSIBLE STONES")
    print("   M6 Skin-Swap + M1 Combined Noise")
    print("=" * 60)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    preview_paths = []
    results = []

    for mix_folder in MIX_FOLDERS:
        ps_name = mix_folder.replace("mix_", "ps_")
        out_dir = os.path.join(OUTPUT_DIR, ps_name)
        preview = os.path.join(out_dir, "preview.png")

        if os.path.exists(preview):
            print(f"\n   ⏭  {ps_name} already exists, skipping")
            preview_paths.append(preview)
            results.append((ps_name, "SKIPPED"))
            continue

        try:
            p = process_mix(mix_folder)
            if p:
                preview_paths.append(p)
                results.append((ps_name, "OK"))
            else:
                results.append((ps_name, "SKIP (no input)"))
        except Exception as e:
            print(f"\n   ✗ ERROR in {mix_folder}: {e}")
            import traceback
            traceback.print_exc()
            results.append((ps_name, f"FAIL: {e}"))

    # Contact sheet
    if preview_paths:
        print("\n   Generating contact sheet ...")
        cs_path = os.path.join(OUTPUT_DIR, "contact_sheet.png")
        make_contact_sheet(preview_paths, cs_path)

    # Summary
    print("\n" + "=" * 60)
    print("   SUMMARY")
    print("=" * 60)
    for name, status in results:
        print(f"   {name}: {status}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
