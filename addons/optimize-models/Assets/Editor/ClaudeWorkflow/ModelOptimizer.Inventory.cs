using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ClaudeWorkflow
{
    /// <summary>What is heavy in the open scene, against the triangle targets in targets.json.</summary>
    public static partial class ModelOptimizer
    {
        const float Tolerance = 1.05f;

        class Placed
        {
            public long triangles, shadowTriangles;
            public int renderers;
            public bool hasFarVersion;
            public readonly HashSet<GameObject> copies = new HashSet<GameObject>();
        }

        [MenuItem("Claude/Models/Log Inventory")]
        static void LogInventory() => Debug.Log(Inventory());

        /// <summary>Every target, heaviest in the scene first, then what isn't on the list yet.</summary>
        public static string Inventory()
        {
            var config = ReadConfig();
            var placed = PlacedBySource();
            var rows = config.targets.Select(t => Row(t, placed, config)).OrderByDescending(r => r.total).ToList();
            var listed = new HashSet<string>(config.targets.SelectMany(t => t.sources));
            var unlisted = placed.Where(p => !listed.Contains(p.Key) && p.Value.triangles >= config.unlistedFrom).OrderByDescending(p => p.Value.triangles)
                .Select(p => p.Key + " | total=" + p.Value.triangles + " copies=" + p.Value.copies.Count);

            return string.Join("\n", rows.Select(r => r.name + " | " + r.line + " | " + r.status))
                + "\nAUTO ORDER: " + string.Join(" ", rows.Where(r => r.status == "to do" || r.status == "round 2").Select(r => r.name))
                + "\nNOT ON THE LIST, " + config.unlistedFrom + " or more: " + string.Join("; ", unlisted)
                + "\nSCENE: triangles=" + placed.Values.Sum(p => p.triangles) + " castingShadows=" + placed.Values.Sum(p => p.shadowTriangles)
                + " renderers=" + placed.Values.Sum(p => p.renderers);
        }

        static Dictionary<string, Placed> PlacedBySource()
        {
            var placed = new Dictionary<string, Placed>();
            foreach (var renderer in SceneRenderers())
            {
                string source = SourceOf(renderer);
                if (!placed.TryGetValue(source, out var item)) placed[source] = item = new Placed();
                long triangles = Triangles(renderer.GetComponent<MeshFilter>().sharedMesh);
                item.triangles += triangles;
                if (renderer.shadowCastingMode != ShadowCastingMode.Off) item.shadowTriangles += triangles;
                item.renderers++;
                item.copies.Add(RootOf(renderer));
                item.hasFarVersion |= renderer.GetComponentInParent<LODGroup>() != null;
            }
            return placed;
        }

        static (long total, string name, string line, string status) Row(Target target, Dictionary<string, Placed> placed, Config config)
        {
            var found = target.sources.Where(placed.ContainsKey).Select(s => placed[s]).ToArray();
            int copies = found.Sum(p => p.copies.Count);
            if (copies == 0) return (0, target.name, target.kind + " | target=" + target.triangles + " copies=0", "not in the scene");

            long total = found.Sum(p => p.triangles);
            long each = total / copies;
            return (total, target.name, target.kind + " | each=" + each + " target=" + target.triangles + " copies=" + copies + " total=" + total
                + " ifOnTarget=" + Math.Min(total, (long)target.triangles * copies) + " renderers=" + found.Sum(p => p.renderers)
                + " castingShadows=" + found.Sum(p => p.shadowTriangles) + " farVersion=" + (found.All(p => p.hasFarVersion) ? "yes" : "no"), Status(target, each, config));
        }

        static string Status(Target target, long each, Config config)
        {
            if (each <= target.triangles * Tolerance) return "done";
            if (config.bestPossible.Contains(target.name)) return "done, best possible";
            return AssetDatabase.LoadAssetAtPath<LightModel>(RecordPath(target.name)) != null ? "round 2" : "to do";
        }
    }
}
