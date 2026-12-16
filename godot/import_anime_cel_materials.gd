@tool
extends EditorScript
## Godot 4.x One-Click Material Builder for 40 Seamless 2K Hand-Painted Anime Cel Textures (CC0-1.0)
## Usage:
##   1. Extract textures/<biome>/* and manifest.json into res://addons/aiboom_anime_cel/
##   2. Open this script in Godot's Script Editor and run File -> Run (Ctrl+Shift+X / Cmd+Shift+X)
##   3. All 40 StandardMaterial3D (.tres) resources with Albedo, OpenGL +Y Normal & Roughness maps are created!
##
## Made with aiboom.ai — https://aiboom.ai/?utm_source=pack12_anime_cel

const BASE_DIR := "res://addons/aiboom_anime_cel"
const TEX_DIR := BASE_DIR + "/textures"
const MAT_DIR := BASE_DIR + "/materials"

func _run() -> void:
	var manifest_path := BASE_DIR + "/manifest.json"
	if not FileAccess.file_exists(manifest_path):
		push_error("[aiboom Anime Cel] Missing " + manifest_path)
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	if typeof(data) != TYPE_DICTIONARY or not data.has("materials"):
		push_error("[aiboom Anime Cel] Invalid manifest.json")
		return

	var created := 0
	for m in data["materials"]:
		var cat: String = m["category"]
		var slug: String = m["slug"]
		var id_str := "%02d" % int(m["id"])

		var a_path := "%s/%s/%s_albedo.png" % [TEX_DIR, cat, slug]
		var n_path := "%s/%s/%s_normal.png" % [TEX_DIR, cat, slug]
		var r_path := "%s/%s/%s_roughness.png" % [TEX_DIR, cat, slug]
		if not ResourceLoader.exists(a_path):
			continue

		var out_cat := "%s/%s" % [MAT_DIR, cat]
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out_cat))

		var mat := StandardMaterial3D.new()
		mat.albedo_texture = load(a_path)
		if ResourceLoader.exists(n_path):
			mat.normal_enabled = true
			mat.normal_texture = load(n_path)
			mat.normal_scale = 0.85
		if ResourceLoader.exists(r_path):
			mat.roughness_texture = load(r_path)
			mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
		mat.metallic = float(m.get("metallic", 0.0))
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		# Tip: uncomment next line for hard-stepped anime toon diffuse shading in Godot 4!
		# mat.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON

		var res_path := "%s/AC_%s_%s.tres" % [out_cat, id_str, slug]
		var err := ResourceSaver.save(mat, res_path)
		if err == OK:
			created += 1

	print("[aiboom Anime Cel] Built %d/40 StandardMaterial3D resources in %s" % [created, MAT_DIR])
