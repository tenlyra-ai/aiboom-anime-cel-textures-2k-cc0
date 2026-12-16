#!/usr/bin/env python3
"""
Run inside Blender 4.2+ / 5.2+ headless:
  blender --background --factory-startup --python build_blender_asset_library.py -- <out_dir>

Builds:
  - <out_dir>/blender_assets.cats.txt (8 clean RPG biome catalogs under Anime Cel 2K/)
  - <out_dir>/anime_cel_textures_2k.blend (40 Principled BSDF materials marked as Assets with custom previews + relative //textures/ paths)
"""
import json
import sys
import uuid
from pathlib import Path
import bpy

PACK_ROOT = Path("/Users/ilyapetrovi4/Projects/aiboom-assets/packs/anime-cel-textures-2k-v1")
MANIFEST_PATH = PACK_ROOT / "manifest.json"


def deterministic_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"aiboom.ai/anime-cel-textures-2k-cc0/{name}"))


def main():
    argv = sys.argv
    if "--" in argv:
        out_dir = Path(argv[argv.index("--") + 1]).resolve()
    else:
        out_dir = (PACK_ROOT / "blender_asset_library").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_root = out_dir / "textures"
    thumbs_dir = out_dir / "_thumbs_tmp"

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # 1. Write blender_assets.cats.txt
    cat_uuids = {}
    root_uuid = deterministic_uuid("root")
    lines = [
        "VERSION 1",
        "",
        f"{root_uuid}:Anime Cel RPG 2K:Anime Cel RPG 2K",
    ]
    for b in manifest["biomes"]:
        cid = b["id"]
        label = f"0{b['index']} {b['label']}"
        u = deterministic_uuid(cid)
        cat_uuids[cid] = u
        lines.append(f"{u}:Anime Cel RPG 2K/{label}:{label}")
    (out_dir / "blender_assets.cats.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. Clean empty scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    blend_path = out_dir / "anime_cel_textures_2k.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    created = 0
    for m in manifest["materials"]:
        cat = m["category"]
        slug = m["slug"]
        mat_name = f"AC_{m['id']:02d}_{m['name']}"

        albedo_p = tex_root / cat / f"{slug}_albedo.png"
        normal_p = tex_root / cat / f"{slug}_normal.png"
        rough_p = tex_root / cat / f"{slug}_roughness.png"
        if not albedo_p.exists():
            print(f"SKIP missing: {albedo_p}")
            continue

        mat = bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        mat.use_fake_user = True
        nt = mat.node_tree
        nt.nodes.clear()

        out_node = nt.nodes.new("ShaderNodeOutputMaterial")
        out_node.location = (620, 0)

        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        bsdf.inputs["Metallic"].default_value = float(m.get("metallic", 0.0))
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = round(0.25 + float(m.get("gloss_bias", 0.1)) * 0.4, 3)
        nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-860, 0)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-640, 0)
        nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

        # Albedo (sRGB)
        tex_albedo = nt.nodes.new("ShaderNodeTexImage")
        tex_albedo.location = (-360, 280)
        img_a = bpy.data.images.load(str(albedo_p), check_existing=True)
        img_a.colorspace_settings.name = "sRGB"
        img_a.filepath = f"//textures/{cat}/{slug}_albedo.png"
        tex_albedo.image = img_a
        nt.links.new(mapping.outputs["Vector"], tex_albedo.inputs["Vector"])
        nt.links.new(tex_albedo.outputs["Color"], bsdf.inputs["Base Color"])

        # Roughness (Non-Color linear)
        if rough_p.exists():
            tex_rough = nt.nodes.new("ShaderNodeTexImage")
            tex_rough.location = (-360, 0)
            img_r = bpy.data.images.load(str(rough_p), check_existing=True)
            img_r.colorspace_settings.name = "Non-Color"
            img_r.filepath = f"//textures/{cat}/{slug}_roughness.png"
            tex_rough.image = img_r
            nt.links.new(mapping.outputs["Vector"], tex_rough.inputs["Vector"])
            nt.links.new(tex_rough.outputs["Color"], bsdf.inputs["Roughness"])

        # Normal (+Y OpenGL, Non-Color)
        if normal_p.exists():
            tex_norm = nt.nodes.new("ShaderNodeTexImage")
            tex_norm.location = (-360, -280)
            img_n = bpy.data.images.load(str(normal_p), check_existing=True)
            img_n.colorspace_settings.name = "Non-Color"
            img_n.filepath = f"//textures/{cat}/{slug}_normal.png"
            tex_norm.image = img_n
            nt.links.new(mapping.outputs["Vector"], tex_norm.inputs["Vector"])

            norm_map = nt.nodes.new("ShaderNodeNormalMap")
            norm_map.location = (-40, -280)
            norm_map.inputs["Strength"].default_value = 0.85
            nt.links.new(tex_norm.outputs["Color"], norm_map.inputs["Color"])
            nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

        mat.asset_mark()
        ad = mat.asset_data
        ad.catalog_id = cat_uuids[cat]
        ad.author = "aiboom.ai (https://aiboom.ai/?utm_source=pack12_anime_cel)"
        ad.license = "CC0-1.0"
        ad.copyright = "CC0-1.0 Public Domain — Made with aiboom.ai"
        ad.description = (
            f"{m['name']} — Seamless 2K Hand-Painted Anime Cel Material (Albedo + Normal + Roughness). "
            "Made with aiboom.ai — 59 AI models at Wholesale Club pricing ($9/mo, 60–80% off retail, 100% auto-refund on failed generations)."
        )
        for tag in ["Anime", "Cel", "RPG", "Hand-Painted", "2K", "Seamless", "CC0", "aiboom"] + m.get("tags", [])[:4]:
            ad.tags.new(tag)

        thumb_p = thumbs_dir / f"{slug}.png"
        if thumb_p.exists():
            try:
                with bpy.context.temp_override(id=mat):
                    bpy.ops.ed.lib_id_load_custom_preview(filepath=str(thumb_p))
            except Exception as exc:
                print(f"Preview note for {slug}: {exc}")

        created += 1

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)
    print(f"SUCCESS: Built {blend_path} with {created} marked Anime Cel Asset materials!")


if __name__ == "__main__":
    main()
