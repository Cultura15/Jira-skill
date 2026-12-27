using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ClaudeWorkflow
{
    /// <summary>
    /// The Unity half of /optimize-model. An item is a line in tools/claude/models/targets.json.
    /// Order: Measure + Shoot("before") → UseLight → Measure + Shoot("after"). Undo puts the original meshes back.
    /// Only meshes are swapped, so colliders, positions, materials and hand-made scene changes stay as they are.
    /// </summary>
    public static partial class ModelOptimizer
    {
        const string ConfigPath = "tools/claude/models/targets.json";
        const string ReportDir = "docs/optimization/";

        [Serializable] class Target { public string name, kind; public string[] sources; public int triangles; }
        [Serializable] class Config { public string scene, lightFolder; public string[] ownedFolders, bestPossible; public int unlistedFrom; public Target[] targets; }

        static Config ReadConfig() => JsonUtility.FromJson<Config>(File.ReadAllText(ConfigPath));

        static Target Find(string item) => ReadConfig().targets.FirstOrDefault(t => t.name == item)
            ?? throw new ArgumentException(item + " is not in " + ConfigPath);

        static string FolderOf(string item) => ReportDir + item.ToLowerInvariant() + "/";

        public static string Measure(string item)
        {
            var target = Find(item);
            var text = new StringBuilder();
            foreach (string source in target.sources)
            {
                var example = Example(source);
                if (example == null) { text.AppendLine(source + ": not found in the owned folders or the open scene"); continue; }
                var filters = Drawn(example);
                var meshes = filters.Select(f => f.sharedMesh).Distinct().ToArray();
                text.AppendLine(source + ": triangles=" + filters.Sum(f => Triangles(f.sharedMesh)) + " vertices=" + filters.Sum(f => f.sharedMesh.vertexCount)
                    + " renderers=" + filters.Length + " meshKB=" + meshes.Sum(Bytes) / 1024
                    + " materials=" + filters.SelectMany(f => f.GetComponent<MeshRenderer>().sharedMaterials).Where(m => m != null).Distinct().Count()
                    + " shadowCasters=" + filters.Count(f => f.GetComponent<MeshRenderer>().shadowCastingMode != ShadowCastingMode.Off)
                    + " size=" + BoundsOf(example).size.ToString("F3") + " copies=" + Copies(source).Count);
                foreach (var f in filters)
                    text.AppendLine("  " + f.name + " triangles=" + Triangles(f.sharedMesh) + " mesh=" + AssetDatabase.GetAssetPath(f.sharedMesh));
                int skinned = example.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length;
                if (skinned > 0) text.AppendLine("  " + skinned + " skinned meshes are not measured or changed");
            }
            return text.ToString();
        }

        /// <summary>
        /// Swaps the meshes that come from <paramref name="modelPath"/> for the parts with the same name in the light model.
        /// A prefab in an owned folder is changed itself; anything else only on its copies in the open scene.
        /// </summary>
        public static string UseLight(string item, string modelPath, string lightPath)
        {
            var target = Find(item);
            var importer = AssetImporter.GetAtPath(lightPath) as ModelImporter;
            if (importer == null) return "STOP: no model at " + lightPath;
            importer.importAnimation = false;
            importer.SaveAndReimport();
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
            if (model == null) return "STOP: no model at " + modelPath;

            var notes = new List<string>();
            var made = new List<LightModel.Pair>();
            var lightParts = Drawn(AssetDatabase.LoadAssetAtPath<GameObject>(lightPath));
            foreach (var parts in Drawn(model).GroupBy(f => f.sharedMesh))
            {
                var mesh = LightMeshes.Make(parts, lightParts, out string problem);
                if (mesh == null) notes.Add(parts.First().name + ": " + problem);
                else made.Add(new LightModel.Pair { original = parts.Key, light = mesh });
            }
            if (made.Count == 0) return "STOP: no part fits, nothing changed\n" + string.Join("\n", notes);

            var record = OpenRecord(item);
            foreach (var pair in made) Store(record, pair.original, pair.light);
            EditorUtility.SetDirty(record);
            AssetDatabase.SaveAssets();

            int swapped = Swap(target, mesh => record.pairs.FirstOrDefault(p => p.original == mesh)?.light);
            return (notes.Count == 0 ? "OK: " : "PARTLY: ") + made.Count + " meshes made, " + swapped + " renderers use them"
                + (notes.Count == 0 ? "" : ". These keep their heavy mesh:\n" + string.Join("\n", notes));
        }

        public static string Undo(string item)
        {
            var record = AssetDatabase.LoadAssetAtPath<LightModel>(RecordPath(item));
            if (record == null) return "Nothing to undo for " + item;
            int swapped = Swap(Find(item), mesh => record.pairs.FirstOrDefault(p => p.light == mesh)?.original);
            AssetDatabase.DeleteAsset(RecordPath(item));
            return "OK: " + swapped + " renderers use the original meshes again";
        }

        static string RecordPath(string item) => ReadConfig().lightFolder + "/" + item + "_Light.asset";

        static LightModel OpenRecord(string item)
        {
            string path = RecordPath(item);
            var record = AssetDatabase.LoadAssetAtPath<LightModel>(path);
            if (record != null) return record;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            AssetDatabase.Refresh();
            record = ScriptableObject.CreateInstance<LightModel>();
            AssetDatabase.CreateAsset(record, path);
            return record;
        }

        static void Store(LightModel record, Mesh original, Mesh made)
        {
            var pair = record.pairs.FirstOrDefault(p => p.original == original);
            if (pair == null)
            {
                AssetDatabase.AddObjectToAsset(made, record);
                record.pairs.Add(new LightModel.Pair { original = original, light = made });
                return;
            }
            // Refilled, not CopySerialized: that leaves the old shape on the graphics card.
            pair.light.Clear();
            pair.light.indexFormat = made.indexFormat;
            pair.light.CombineMeshes(Enumerable.Range(0, made.subMeshCount).Select(i => new CombineInstance { mesh = made, subMeshIndex = i, transform = Matrix4x4.identity }).ToArray(), false, false);
            pair.light.RecalculateBounds();
            EditorUtility.SetDirty(pair.light);
            UnityEngine.Object.DestroyImmediate(made);
        }

        static int Swap(Target target, Func<Mesh, Mesh> replacement)
        {
            int count = 0;
            foreach (string source in target.sources)
            {
                string prefabPath = OwnedPrefab(source);
                if (prefabPath != null)
                {
                    var contents = PrefabUtility.LoadPrefabContents(prefabPath);
                    count += SwapIn(contents, replacement);
                    PrefabUtility.SaveAsPrefabAsset(contents, prefabPath);
                    PrefabUtility.UnloadPrefabContents(contents);
                    continue;
                }
                foreach (var copy in Copies(source)) count += SwapIn(copy, replacement);
                EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
                EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
            }
            return count;
        }

        static int SwapIn(GameObject root, Func<Mesh, Mesh> replacement)
        {
            int count = 0;
            foreach (var filter in Drawn(root))
            {
                var mesh = replacement(filter.sharedMesh);
                if (mesh == null) continue;
                filter.sharedMesh = mesh;
                count++;
            }
            return count;
        }

        static string OwnedPrefab(string source) => AssetDatabase.FindAssets("t:Prefab " + source, ReadConfig().ownedFolders)
            .Select(AssetDatabase.GUIDToAssetPath).FirstOrDefault(p => p.EndsWith(".prefab") && Path.GetFileNameWithoutExtension(p) == source);

        static GameObject Example(string source)
        {
            string path = OwnedPrefab(source);
            return path != null ? AssetDatabase.LoadAssetAtPath<GameObject>(path) : Copies(source).FirstOrDefault();
        }

        static List<GameObject> Copies(string source) => SceneRenderers().Where(r => SourceOf(r) == source).Select(RootOf).Distinct().ToList();

        static IEnumerable<MeshRenderer> SceneRenderers() => SceneManager.GetActiveScene().GetRootGameObjects()
            .SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true))
            .Where(r => r.enabled && r.gameObject.activeInHierarchy && r.TryGetComponent<MeshFilter>(out var f) && f.sharedMesh != null);

        /// File name of the prefab or model a scene object comes from, or of its mesh when it has none.
        static string SourceOf(MeshRenderer renderer)
        {
            var root = PrefabUtility.GetOutermostPrefabInstanceRoot(renderer.gameObject);
            return Path.GetFileNameWithoutExtension(root != null ? PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(root)
                : AssetDatabase.GetAssetPath(renderer.GetComponent<MeshFilter>().sharedMesh));
        }

        static GameObject RootOf(MeshRenderer renderer)
        {
            var root = PrefabUtility.GetOutermostPrefabInstanceRoot(renderer.gameObject);
            return root != null ? root : renderer.gameObject;
        }

        static MeshFilter[] Drawn(GameObject root) => root.GetComponentsInChildren<MeshFilter>(true)
            .Where(f => f.sharedMesh != null && f.GetComponent<MeshRenderer>() != null).ToArray();

        static Bounds BoundsOf(GameObject root)
        {
            var corners = Drawn(root).SelectMany(f => f.sharedMesh.vertices.Select(f.transform.TransformPoint)).ToArray();
            var bounds = new Bounds(corners.Length > 0 ? corners[0] : root.transform.position, Vector3.zero);
            foreach (var corner in corners) bounds.Encapsulate(corner);
            return bounds;
        }

        internal static long Triangles(Mesh mesh)
        {
            long sum = 0;
            for (int i = 0; i < mesh.subMeshCount; i++) sum += (long)mesh.GetIndexCount(i) / 3;
            return sum;
        }

        static long Bytes(Mesh mesh)
        {
            long sum = Triangles(mesh) * 3 * (mesh.indexFormat == IndexFormat.UInt16 ? 2 : 4);
            for (int i = 0; i < mesh.vertexBufferCount; i++) sum += (long)mesh.GetVertexBufferStride(i) * mesh.vertexCount;
            return sum;
        }
    }
}
