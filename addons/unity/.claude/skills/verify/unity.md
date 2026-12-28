# Unity checks

Needs the `unity-mcp` connector for an open editor; with the editor closed, `tools/claude/unity.sh` does the work.

## Compile
- **Editor open, unity-mcp answers:** first check it isn't in Play mode (`Unity_RunCommand` → `EditorApplication.isPlaying`). It is → don't refresh or recompile: ask the owner (inside `/build`: stop and release the lock). Then refresh and read the console for errors and warnings in our own assemblies.
- **Editor closed:** `tools/claude/unity.sh compile`.
- **Editor open, no unity-mcp:** ask the owner to check the console or close Unity (inside `/build`: stop and release the lock).

## Tests
Always run the EditMode tests. Run the PlayMode tests too when the change touches a flow the player goes through, or something flows share.
- **Editor open:** not in Play mode and compiled → `EditorApplication.ExecuteMenuItem("Claude/Tests/Run EditMode Tests")`, or `"Claude/Tests/Run PlayMode Tests"`. One at a time: wait until `Logs/claude-tests-EditMode.xml` or `Logs/claude-tests-PlayMode.xml` appears; the menu item deletes the old one first. No file after 10 minutes → "tests not run", never a pass.
- **Editor closed:** `tools/claude/unity.sh test EditMode`, or `test PlayMode ["<category>;<category>"]`. It tries again once when Unity dies without a result, and names the failed tests.

Report passed/failed counts from the results XML. Tests use local or fake backends, never a live one.

## Integration
Scenes in the build settings, Addressables keys, assembly references and `link.xml` still agree with the change.
