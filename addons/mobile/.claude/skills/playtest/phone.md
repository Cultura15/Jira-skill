# Play test on the iPhone

`phone` means the same as `final`. Steps are done by touch; Claude can't drive the phone.
1. `xcrun devicectl list devices`: the iPhone must be available (cable, unlocked, trusted).
2. Install a build only when the owner says so: `tools/claude/iphone.sh --ticket @@PROJECT_KEY@@-n` with the ticket that holds the lock. Unity open → first run **Claude > Build > Export iPhone Project** through unity-mcp (not in Play mode), then add `--no-export`. It stops with the fix when something is missing.
3. The script starts the app and shows its log (also in `Logs/iphone/`). App already installed → `xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OS_ACTIVITY_DT_MODE": "enable"}' --device <id> <bundle-id>` (without the variable, Unity's log stays empty).
4. A picture of the phone: `tools/claude/evidence/capture-screenshot.sh "iPhone Mirroring" <file>`.
5. Fps, memory or load times → write them in the report with the phone model and iOS version, and label the ticket `device-run`. **phone-spec-estimator** reads those tickets.

The logs can hold the certificate name and team id: never attach them to a ticket. The export can change tracked settings files; the script lists them. Don't commit them.
