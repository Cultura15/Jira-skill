# Play test in the Unity Editor (replaces section 2)

Needs Unity open and unity-mcp answering. Not there → alone: every play step is **not tested**; with the owner: read the steps out and let them play.
1. Already in Play mode → it's the owner's: ask, or alone, stop. Never recompile during Play.
2. Start from the app's first scene, clear the console, enter Play mode, then set `Application.runInBackground = true` (runtime only, don't save it): otherwise the game pauses when Unity isn't the front window.
3. Drive with `Unity_RunCommand`, in small scripts that first check `EditorApplication.isPlaying`: find UI elements by `name` and send real pointer events; move the player through the input system. Don't call the feature's own methods to get past a broken button. Wait for a state with a time limit, not a fixed sleep.
4. After each step check the state and the console, and take a screenshot:
   ```csharp
   System.IO.Directory.CreateDirectory("Logs/playtests/<folder>");
   ScreenCapture.CaptureScreenshot("Logs/playtests/<folder>/03-settings.png");
   ```
   The file appears one frame later: wait for it in a short loop. Nothing is written outside Play mode. For marks, log the `worldBound` of the UI Toolkit elements in the same call: picture pixels = `worldBound` × picture width ÷ panel width.
5. Leave Play mode at the end, also after a failure. Coordinating several tickets → check it after each helper.
