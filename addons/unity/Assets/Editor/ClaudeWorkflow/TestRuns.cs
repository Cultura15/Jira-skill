using System.IO;
using UnityEditor;
using UnityEditor.TestTools.TestRunner.Api;
using UnityEngine;

namespace ClaudeWorkflow
{
    /// <summary>
    /// Runs the tests in the open editor and writes the results to <c>Logs/claude-tests-&lt;mode&gt;.xml</c>, for /verify.
    /// Registered on every load because entering Play mode reloads the domain and drops callbacks.
    /// </summary>
    [InitializeOnLoad]
    static class TestRuns
    {
        const string ModeKey = "ClaudeWorkflow.Tests.Mode"; // SessionState: survives the Play domain reload

        static TestRuns() => TestRunnerApi.RegisterTestCallback(new ResultFile());

        [MenuItem("Claude/Tests/Run EditMode Tests")]
        static void RunEditMode() => Run(TestMode.EditMode);

        [MenuItem("Claude/Tests/Run PlayMode Tests")]
        static void RunPlayMode() => Run(TestMode.PlayMode);

        static void Run(TestMode mode)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                Debug.LogWarning("Stop Play mode before running the tests.");
                return;
            }
            Directory.CreateDirectory("Logs");
            File.Delete(PathFor(mode.ToString()));
            SessionState.SetString(ModeKey, mode.ToString());
            ScriptableObject.CreateInstance<TestRunnerApi>().Execute(new ExecutionSettings(new Filter { testMode = mode }));
        }

        static string PathFor(string mode) => Path.GetFullPath($"Logs/claude-tests-{mode}.xml");

        sealed class ResultFile : ICallbacks
        {
            public void RunFinished(ITestResultAdaptor result)
            {
                var mode = SessionState.GetString(ModeKey, "");
                if (mode == "") return; // started from the Test Runner window
                SessionState.EraseString(ModeKey);
                TestRunnerApi.SaveResultToFile(result, PathFor(mode));
            }

            public void RunStarted(ITestAdaptor tests) { }
            public void TestStarted(ITestAdaptor test) { }
            public void TestFinished(ITestResultAdaptor result) { }
        }
    }
}
