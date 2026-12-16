#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Aiboom.AnimeCelTextures
{
    /// <summary>
    /// One-click generator for all 40 Seamless 2K Hand-Painted Anime Cel Materials (URP Lit / HDRP Lit / Built-In Standard).
    /// Menu: Tools -> aiboom -> Anime Cel Textures -> Generate All 40 Materials
    /// CC0-1.0 Public Domain. Made with aiboom.ai — https://aiboom.ai/?utm_source=pack12_anime_cel
    /// </summary>
    public static class AiboomAnimeCelMaterialBuilder
    {
        private const string BaseFolder = "Assets/AiboomAnimeCelTextures";
        private const string TexturesFolder = BaseFolder + "/Textures";
        private const string MaterialsFolder = BaseFolder + "/Materials";

        [Serializable]
        private class ManifestRoot
        {
            public MaterialEntry[] materials;
        }

        [Serializable]
        private class MaterialEntry
        {
            public int id;
            public string category;
            public string slug;
            public string name;
            public float metallic;
            public float gloss_bias;
        }

        [MenuItem("Tools/aiboom/Anime Cel Textures/Generate All 40 Materials")]
        public static void GenerateAllMaterials()
        {
            string manifestPath = Path.Combine(BaseFolder, "manifest.json");
            if (!File.Exists(manifestPath))
            {
                EditorUtility.DisplayDialog(
                    "aiboom Anime Cel Textures",
                    "Could not find " + manifestPath + ". Extract the 2K texture biome ZIPs and setup files into Assets/AiboomAnimeCelTextures/ first.",
                    "OK"
                );
                return;
            }

            ManifestRoot manifest = JsonUtility.FromJson<ManifestRoot>(File.ReadAllText(manifestPath));
            Shader targetShader = ResolveLitShader(out bool isUrp, out bool isHdrp);
            if (targetShader == null)
            {
                Debug.LogError("[aiboom Anime Cel] Could not locate URP/HDRP/Standard Lit shader.");
                return;
            }

            int created = 0;
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (var entry in manifest.materials)
                {
                    string catTexDir = $"{TexturesFolder}/{entry.category}";
                    ConfigureTextureImporter($"{catTexDir}/{entry.slug}_albedo.png", isNormal: false, sRGB: true);
                    ConfigureTextureImporter($"{catTexDir}/{entry.slug}_normal.png", isNormal: true, sRGB: false);
                    ConfigureTextureImporter($"{catTexDir}/{entry.slug}_roughness.png", isNormal: false, sRGB: false);
                }
            }
            finally
            {
                AssetDatabase.StopAssetEditing();
                AssetDatabase.Refresh();
            }

            foreach (var entry in manifest.materials)
            {
                string catTexDir = $"{TexturesFolder}/{entry.category}";
                string catMatDir = $"{MaterialsFolder}/{entry.category}";
                EnsureFolder(catMatDir);

                Texture2D albedo = AssetDatabase.LoadAssetAtPath<Texture2D>($"{catTexDir}/{entry.slug}_albedo.png");
                Texture2D normal = AssetDatabase.LoadAssetAtPath<Texture2D>($"{catTexDir}/{entry.slug}_normal.png");
                if (albedo == null) continue;

                string matPath = $"{catMatDir}/AC_{entry.id:00}_{entry.slug}.mat";
                Material mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                if (mat == null)
                {
                    mat = new Material(targetShader);
                    AssetDatabase.CreateAsset(mat, matPath);
                }
                else
                {
                    mat.shader = targetShader;
                }

                float smoothness = Mathf.Clamp01(0.12f + entry.gloss_bias * 0.72f);

                if (isUrp)
                {
                    mat.SetTexture("_BaseMap", albedo);
                    if (normal != null)
                    {
                        mat.SetTexture("_BumpMap", normal);
                        mat.EnableKeyword("_NORMALMAP");
                        mat.SetFloat("_BumpScale", 0.85f);
                    }
                    mat.SetFloat("_Metallic", entry.metallic);
                    mat.SetFloat("_Smoothness", smoothness);
                }
                else if (isHdrp)
                {
                    mat.SetTexture("_BaseColorMap", albedo);
                    if (normal != null)
                    {
                        mat.SetTexture("_NormalMap", normal);
                        mat.EnableKeyword("_NORMALMAP");
                    }
                    mat.SetFloat("_Metallic", entry.metallic);
                    mat.SetFloat("_Smoothness", smoothness);
                }
                else
                {
                    mat.SetTexture("_MainTex", albedo);
                    if (normal != null)
                    {
                        mat.SetTexture("_BumpMap", normal);
                        mat.EnableKeyword("_NORMALMAP");
                        mat.SetFloat("_BumpScale", 0.85f);
                    }
                    mat.SetFloat("_Metallic", entry.metallic);
                    mat.SetFloat("_Glossiness", smoothness);
                }

                EditorUtility.SetDirty(mat);
                created++;
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[aiboom Anime Cel] Generated {created}/40 PBR/Cel materials in {MaterialsFolder}.");
        }

        [MenuItem("Tools/aiboom/Anime Cel Textures/Get aiboom Unity SDK (OpenUPM)")]
        public static void OpenUnitySdk()
        {
            Application.OpenURL("https://openupm.com/packages/com.aiboom.studio");
        }

        [MenuItem("Tools/aiboom/Anime Cel Textures/Generate Custom Anime Textures (aiboom.ai)")]
        public static void OpenAiboom()
        {
            Application.OpenURL("https://aiboom.ai/?utm_source=pack12_anime_cel");
        }

        private static Shader ResolveLitShader(out bool isUrp, out bool isHdrp)
        {
            isUrp = false;
            isHdrp = false;
            var rp = GraphicsSettings.currentRenderPipeline;
            if (rp != null)
            {
                string rpName = rp.GetType().Name;
                if (rpName.Contains("Universal"))
                {
                    isUrp = true;
                    return Shader.Find("Universal Render Pipeline/Lit");
                }
                if (rpName.Contains("HD"))
                {
                    isHdrp = true;
                    return Shader.Find("HDRP/Lit");
                }
            }
            return Shader.Find("Standard");
        }

        private static void ConfigureTextureImporter(string assetPath, bool isNormal, bool sRGB)
        {
            TextureImporter ti = AssetImporter.GetAtPath(assetPath) as TextureImporter;
            if (ti == null) return;
            bool changed = false;
            if (isNormal && ti.textureType != TextureImporterType.NormalMap)
            {
                ti.textureType = TextureImporterType.NormalMap;
                changed = true;
            }
            if (!isNormal && ti.sRGBTexture != sRGB)
            {
                ti.sRGBTexture = sRGB;
                changed = true;
            }
            if (ti.wrapMode != TextureWrapMode.Repeat)
            {
                ti.wrapMode = TextureWrapMode.Repeat;
                changed = true;
            }
            if (ti.maxTextureSize < 2048)
            {
                ti.maxTextureSize = 2048;
                changed = true;
            }
            if (changed) ti.SaveAndReimport();
        }

        private static void EnsureFolder(string assetPath)
        {
            string[] parts = assetPath.Split('/');
            string cur = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {
                string next = cur + "/" + parts[i];
                if (!AssetDatabase.IsValidFolder(next))
                {
                    AssetDatabase.CreateFolder(cur, parts[i]);
                }
                cur = next;
            }
        }
    }
}
#endif
