using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace ClaudeWorkflow
{
    /// <summary>Before and after photos from exactly the same places.</summary>
    public static partial class ModelOptimizer
    {
        const int Width = 1600, Height = 900;
        static readonly Vector3 Studio = new Vector3(0f, 1000f, 0f);

        [Serializable] class Shot { public string view, source; public Vector3 centre, from; public float distance; }
        [Serializable] class ShotList { public List<Shot> shots = new List<Shot>(); }

        /// <summary>
        /// Five views of each source alone, high above the scene, and up to three of copies where they stand.
        /// "before" chooses the camera places and stores them for "after".
        /// </summary>
        public static string Shoot(string item, string prefix)
        {
            string folder = FolderOf(item), shotsFile = folder + "shots.json";
            Directory.CreateDirectory(folder);
            if (prefix == "before") File.WriteAllText(shotsFile, JsonUtility.ToJson(new ShotList { shots = ChooseShots(Find(item)) }));
            var shots = JsonUtility.FromJson<ShotList>(File.ReadAllText(shotsFile)).shots;

            var camera = new GameObject("ModelOptimizer camera") { hideFlags = HideFlags.HideAndDontSave }.AddComponent<Camera>();
            var picture = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            GameObject model = null;
            try
            {
                camera.fieldOfView = 35f; camera.nearClipPlane = 0.05f; camera.farClipPlane = 5000f; camera.targetTexture = picture;
                foreach (var shot in shots)
                {
                    if (model != null) UnityEngine.Object.DestroyImmediate(model);
                    if (shot.source != "") model = StudioModel(shot.source);
                    Snap(camera, shot, folder + prefix + "_" + shot.view + ".png");
                }
            }
            finally
            {
                camera.targetTexture = null;
                if (model != null) UnityEngine.Object.DestroyImmediate(model);
                UnityEngine.Object.DestroyImmediate(picture);
                UnityEngine.Object.DestroyImmediate(camera.gameObject);
            }
            return shots.Count + " photos in " + folder;
        }

        static List<Shot> ChooseShots(Target target)
        {
            var shots = new List<Shot>();
            foreach (string source in target.sources)
            {
                var model = StudioModel(source);
                if (model == null) continue;
                var bounds = BoundsOf(model);
                UnityEngine.Object.DestroyImmediate(model);
                float distance = DistanceFor(bounds);
                string start = target.sources.Length > 1 ? source + "_" : "";
                foreach (var (view, from, near) in new[]
                {
                    ("front", new Vector3(0f, .15f, 1f), 1f), ("angle", new Vector3(.8f, .45f, 1f), 1f), ("back", new Vector3(-.6f, .3f, -1f), 1f),
                    ("top", new Vector3(.2f, 1f, .4f), 1f), ("close", new Vector3(.7f, .35f, 1f), .5f),
                })
                    shots.Add(new Shot { view = start + view, source = source, centre = bounds.center, from = from, distance = distance * near });
            }

            var copies = target.sources.SelectMany(Copies).Select(BoundsOf).OrderBy(b => b.center.magnitude).ToArray();
            foreach (int index in new[] { 0, copies.Length / 2, copies.Length - 1 }.Where(i => i >= 0 && i < copies.Length).Distinct())
                shots.Add(new Shot { view = "scene" + index, source = "", centre = copies[index].center, from = new Vector3(.5f, .4f, 1f), distance = DistanceFor(copies[index]) });
            return shots;
        }

        static float DistanceFor(Bounds bounds) => Mathf.Max(bounds.extents.magnitude / Mathf.Sin(17.5f * Mathf.Deg2Rad), .2f);

        static GameObject StudioModel(string source)
        {
            var example = Example(source);
            if (example == null) return null;
            var model = UnityEngine.Object.Instantiate(example, Studio, Quaternion.identity);
            foreach (var t in model.GetComponentsInChildren<Transform>(true)) t.gameObject.hideFlags = HideFlags.HideAndDontSave;
            return model;
        }

        static void Snap(Camera camera, Shot shot, string file)
        {
            camera.transform.position = shot.centre + shot.from.normalized * shot.distance;
            camera.transform.LookAt(shot.centre);
            camera.Render();
            var active = RenderTexture.active;
            RenderTexture.active = camera.targetTexture;
            var pixels = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            pixels.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
            pixels.Apply();
            RenderTexture.active = active;
            File.WriteAllBytes(file, pixels.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(pixels);
        }
    }
}
