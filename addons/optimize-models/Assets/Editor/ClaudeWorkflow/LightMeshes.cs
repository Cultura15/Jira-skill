using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEngine;

namespace ClaudeWorkflow
{
    /// <summary>Turns a part of the light model into a mesh that fits exactly where the original mesh was.</summary>
    static class LightMeshes
    {
        const int SampleSize = 150;
        const float AllowedMiss = .03f; // of the part's size
        static readonly Regex BlenderNumber = new Regex(@"\.\d{3}$");

        /// <summary>
        /// The light mesh for parts that share one mesh. Null and a reason when nothing fits.
        /// Blender adds .001 to a name that is already taken, so parts are also tried without that number.
        /// </summary>
        public static Mesh Make(IEnumerable<MeshFilter> originals, MeshFilter[] lightParts, out string problem)
        {
            problem = "no light part";
            foreach (var original in originals)
                foreach (var light in lightParts.Where(l => PlainName(l.name) == PlainName(original.name)).OrderByDescending(l => l.name == original.name))
                {
                    var mesh = Make(original, light, out problem);
                    if (mesh != null) return mesh;
                }
            return null;
        }

        static string PlainName(string name) => BlenderNumber.Replace(name, "");

        static Mesh Make(MeshFilter original, MeshFilter light, out string problem)
        {
            if (original.transform.localToWorldMatrix.determinant < 0) { problem = "mirrored part, not supported"; return null; }
            if (original.sharedMesh.uv2.Length > 0) { problem = "has lightmap UVs, which the light mesh would lose"; return null; }

            var (fit, miss) = BestFit(original, light);
            if (miss > original.sharedMesh.bounds.size.magnitude * AllowedMiss) { problem = "the light part doesn't fit, " + miss.ToString("F3") + " off on average"; return null; }

            var slots = SlotsFor(original, light, out problem);
            if (slots == null) return null;

            var made = Combine(original.sharedMesh, light.sharedMesh, fit, slots);
            CopyVertexColours(original.sharedMesh, made);
            return made;
        }

        /// Blender and Unity turn and scale a model differently: tries every quarter turn and measures corners against the original.
        static (Matrix4x4 fit, float miss) BestFit(MeshFilter original, MeshFilter light)
        {
            var corners = original.sharedMesh.vertices;
            var lightCorners = light.sharedMesh.vertices;
            int step = Mathf.Max(1, lightCorners.Length / SampleSize);
            var sample = lightCorners.Where((_, i) => i % step == 0).ToArray();
            var wanted = original.sharedMesh.bounds;
            float slack = Mathf.Max(wanted.size.magnitude * .1f, 1e-5f);

            var best = (fit: Matrix4x4.identity, miss: float.MaxValue);
            foreach (float scale in new[] { 1f, .01f, 100f })
                for (int turn = 0; turn < 64; turn++)
                {
                    var rotation = Quaternion.Euler(turn % 4 * 90f, turn / 4 % 4 * 90f, turn / 16 * 90f);
                    var fit = original.transform.worldToLocalMatrix * Matrix4x4.TRS(Vector3.zero, rotation, Vector3.one * scale) * light.transform.localToWorldMatrix;
                    var box = GeometryUtility.CalculateBounds(lightCorners, fit);
                    if (Vector3.Distance(box.min, wanted.min) > slack || Vector3.Distance(box.max, wanted.max) > slack) continue; // cheap test before the slow one
                    float miss = sample.Average(p => { var moved = fit.MultiplyPoint3x4(p); return Mathf.Sqrt(corners.Min(c => (c - moved).sqrMagnitude)); });
                    if (miss < best.miss * .99f) best = (fit, miss);
                }
            return best;
        }

        /// For each material of the light part, the place of the same material on the original.
        static int[] SlotsFor(MeshFilter original, MeshFilter light, out string problem)
        {
            problem = null;
            if (original.sharedMesh.subMeshCount == 1) return new int[light.sharedMesh.subMeshCount];

            var names = MaterialNames(original);
            var slots = MaterialNames(light).Take(light.sharedMesh.subMeshCount).Select(n => names.IndexOf(n)).ToArray();
            if (!slots.Contains(-1) && names.Distinct().Count() == names.Count) return slots;
            problem = "materials can't be matched by name: " + string.Join(", ", names) + " / " + string.Join(", ", MaterialNames(light));
            return null;
        }

        static List<string> MaterialNames(MeshFilter part) => part.GetComponent<MeshRenderer>().sharedMaterials
            .Select(m => m == null ? "None" : PlainName(m.name)).ToList();

        static Mesh Combine(Mesh original, Mesh light, Matrix4x4 fit, int[] slots)
        {
            var made = new Mesh { name = original.name + "_Light", indexFormat = light.indexFormat };
            made.CombineMeshes(Enumerable.Range(0, light.subMeshCount).Select(i => new CombineInstance { mesh = light, subMeshIndex = i, transform = fit }).ToArray(), false, true);

            // Same number of submeshes in the same order as the original, so the renderer's materials still belong.
            var triangles = Enumerable.Range(0, original.subMeshCount).Select(_ => new List<int>()).ToArray();
            for (int i = 0; i < slots.Length; i++) triangles[slots[i]].AddRange(made.GetTriangles(i));
            made.subMeshCount = triangles.Length;
            for (int i = 0; i < triangles.Length; i++) made.SetTriangles(triangles[i], i);
            made.RecalculateBounds();
            return made;
        }

        /// Blender drops vertex colours, which some shaders need: taken from the nearest original corner.
        static void CopyVertexColours(Mesh original, Mesh made)
        {
            var colours = original.colors32;
            if (colours.Length == 0) return;
            var corners = original.vertices;
            made.colors32 = made.vertices.Select(v =>
            {
                int nearest = 0;
                for (int i = 1; i < corners.Length; i++) if ((corners[i] - v).sqrMagnitude < (corners[nearest] - v).sqrMagnitude) nearest = i;
                return colours[nearest];
            }).ToArray();
        }
    }
}
