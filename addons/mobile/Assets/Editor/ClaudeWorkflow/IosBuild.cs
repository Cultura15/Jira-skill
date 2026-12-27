using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace ClaudeWorkflow
{
    /// <summary>Exports the Xcode project that <c>tools/claude/iphone.sh</c> builds and installs.</summary>
    public static class IosBuild
    {
        const string OutputPath = "Builds/iPhone";

        // Only there after a finished export, so iphone.sh never installs an older project after a failed one.
        const string KindPath = OutputPath + "/export-kind.txt";

        [MenuItem("Claude/Build/Export iPhone Project")]
        public static void ExportDevelopment() => Export(BuildOptions.Development);

        [MenuItem("Claude/Build/Export iPhone Project (Release)")]
        public static void ExportRelease() => Export(BuildOptions.None);

        // A throw makes batchmode exit with an error code.
        static void Export(BuildOptions options)
        {
            if (File.Exists(KindPath)) File.Delete(KindPath);
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new BuildFailedException("Stop Play mode first.");
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.iOS)
                throw new BuildFailedException("Switch the platform to iOS first (File > Build Profiles).");

            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
                locationPathName = OutputPath,
                target = BuildTarget.iOS,
                options = options,
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new BuildFailedException("iPhone export failed: " + report.summary.totalErrors + " errors, see the console.");

            var kind = options == BuildOptions.Development ? "Development" : "Release";
            File.WriteAllText(KindPath, kind);
            Debug.Log("" + kind + " Xcode project written to " + OutputPath + " in " + report.summary.totalTime.TotalMinutes.ToString("0.0") + " min.");
        }
    }
}
