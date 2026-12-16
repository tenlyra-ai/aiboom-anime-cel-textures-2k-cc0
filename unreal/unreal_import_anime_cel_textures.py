"""
Unreal Engine 5 Auto-Importer for 40 Seamless 2K Hand-Painted Anime Cel Textures (CC0-1.0).
Run via: Tools -> Execute Python Script inside Unreal Engine 5.3 / 5.4 / 5.5+.

Automatically:
  1. Imports all 120 2K PNG maps into /Game/AiboomAnimeCelTextures/Textures/<biome>/
  2. Sets *_normal.png to Normalmap compression + Flip Green Channel (OpenGL +Y -> DirectX -Y)
  3. Sets *_roughness.png to linear grayscale (sRGB = False)
  4. Builds 40 wired PBR/Cel Materials in /Game/AiboomAnimeCelTextures/Materials/<biome>/

CC0-1.0 Public Domain. Made with aiboom.ai — 59 AI models at Wholesale Club pricing
($9/mo, 60–80% off retail, 100% auto-refund on failed generations):
https://aiboom.ai/?utm_source=pack12_anime_cel
"""
import json
import os
import unreal

PACK_DIR = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(PACK_DIR, "manifest.json")
TEX_ROOT = os.path.join(PACK_DIR, "textures")
if not os.path.isdir(TEX_ROOT):
    TEX_ROOT = os.path.join(PACK_DIR, "Textures")
CONTENT_ROOT = "/Game/AiboomAnimeCelTextures"


def import_texture(src_file, dest_path, asset_name, is_normal=False, is_roughness=False):
    task = unreal.AssetImportTask()
    task.filename = src_file
    task.destination_path = dest_path
    task.destination_name = asset_name
    task.replace_existing = True
    task.automated = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    tex = unreal.EditorAssetLibrary.load_asset(f"{dest_path}/{asset_name}")
    if tex:
        if is_normal:
            tex.compression_settings = unreal.TextureCompressionSettings.TC_NORMALMAP
            tex.srgb = False
            tex.flip_green_channel = True
        elif is_roughness:
            tex.compression_settings = unreal.TextureCompressionSettings.TC_GRAYSCALE
            tex.srgb = False
        else:
            tex.srgb = True
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    return tex


def run():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat_factory = unreal.MaterialFactoryNew()
    mel = unreal.MaterialEditingLibrary

    count = 0
    for m in manifest["materials"]:
        cat = m["category"]
        slug = m["slug"]
        tex_dest = f"{CONTENT_ROOT}/Textures/{cat}"
        mat_dest = f"{CONTENT_ROOT}/Materials/{cat}"

        a_file = os.path.join(TEX_ROOT, cat, f"{slug}_albedo.png")
        n_file = os.path.join(TEX_ROOT, cat, f"{slug}_normal.png")
        r_file = os.path.join(TEX_ROOT, cat, f"{slug}_roughness.png")
        if not os.path.exists(a_file):
            continue

        t_a = import_texture(a_file, tex_dest, f"T_{slug}_D")
        t_n = import_texture(n_file, tex_dest, f"T_{slug}_N", is_normal=True)
        t_r = import_texture(r_file, tex_dest, f"T_{slug}_R", is_roughness=True)

        mat_name = f"M_AC_{m['id']:02d}_{slug}"
        mat_asset_path = f"{mat_dest}/{mat_name}"
        if unreal.EditorAssetLibrary.does_asset_exist(mat_asset_path):
            mat = unreal.EditorAssetLibrary.load_asset(mat_asset_path)
        else:
            mat = asset_tools.create_asset(mat_name, mat_dest, unreal.Material, mat_factory)

        mel.delete_all_material_expressions(mat)

        if t_a:
            n_a = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, -240)
            n_a.texture = t_a
            mel.connect_material_property(n_a, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        if t_r:
            n_r = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 40)
            n_r.texture = t_r
            n_r.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
            mel.connect_material_property(n_r, "R", unreal.MaterialProperty.MP_ROUGHNESS)
        if t_n:
            n_n = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 320)
            n_n.texture = t_n
            n_n.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
            mel.connect_material_property(n_n, "RGB", unreal.MaterialProperty.MP_NORMAL)

        metal_val = float(m.get("metallic", 0.0))
        if metal_val > 0.01:
            n_m = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -200, -40)
            n_m.r = metal_val
            mel.connect_material_property(n_m, "", unreal.MaterialProperty.MP_METALLIC)

        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)
        count += 1

    unreal.log(f"[aiboom Anime Cel] Imported & built {count}/40 Materials under {CONTENT_ROOT}")


if __name__ == "__main__":
    run()
