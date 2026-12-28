# Unity in /build

- **Gate:** unity-mcp answers and the editor isn't in Play mode → use the open editor. Unity closed → batchmode through `tools/claude/unity.sh`, no play test in the editor. A PlayMode test that walks through the changed flow and saves screenshots counts as the play test for what it really did; touch, sound and feel stay "not tested". Unity open without unity-mcp, or the owner is in Play mode → stop, release the lock.
- **Queue:** tell each helper which of these modes applies, and check after each one that Unity isn't in Play mode.
- **Commit** each asset together with its `.meta`. Never `Library/`, `Temp/`, `Logs/`, `UserSettings/`, `*.csproj`, `*.slnx`. Unity can touch settings files by itself during a run: leave out what the ticket didn't change.
- **Never switch branches while Unity is open:** it can regenerate `.meta` GUIDs.
