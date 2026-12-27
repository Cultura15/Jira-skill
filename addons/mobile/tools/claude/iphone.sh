#!/usr/bin/env bash
# Builds the app and starts it on the connected iPhone: Unity export, xcodebuild, install, launch with the app log.
# Usage: tools/claude/iphone.sh [--release] [--no-export] [--ticket @@PROJECT_KEY@@-<n>]
#   --release    no Development build
#   --no-export  use the Xcode project already in Builds/iPhone (Unity is open: Claude > Build > Export iPhone Project)
#   --ticket     the ticket that already holds the build lock
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

project=Builds/iPhone
logs=Logs/iphone
kind=Development
do_export=1
ticket=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --release) kind=Release ;;
    --no-export) do_export=0 ;;
    --ticket) [[ $# -ge 2 ]] || { echo "iphone: --ticket needs a ticket key" >&2; exit 64; }; ticket="$2"; shift ;;
    *) sed -n '3,6s/^# //p' "$0" >&2; exit 64 ;;
  esac
  shift
done

stop() { echo "iphone: $1" >&2; exit 1; }

require_unlocked() {
  xcrun devicectl device info lockState --device "$device" --json-output "$tmp/lock.json" >/dev/null 2>&1 || stop "can't reach the iPhone. Unlock it, tap Trust and check Settings > Privacy & Security > Developer Mode."
  ! grep -Eq '"passcodeRequired" *: *true' "$tmp/lock.json" || stop "the iPhone is locked. Unlock it and keep it unlocked."
}

# Content hash and path, so a file that was already modified still shows when the export changes it again.
modified_files() {
  git diff --name-only | while IFS= read -r file; do
    echo "$(git hash-object -- "$file" 2>/dev/null || echo deleted) $file"
  done | sort
}

xcodebuild -version >/dev/null 2>&1 || stop "Xcode is missing. Install it, open it once, then run: sudo xcode-select -s /Applications/Xcode.app"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

xcrun devicectl list devices --json-output "$tmp/devices.json" >/dev/null 2>&1 || stop "can't list the connected phones. Open Xcode once and try again."
# A paired iPhone on the same Wi-Fi is listed too, so ask for the cable.
device=$(python3 -I - "$tmp/devices.json" <<'PY'
import json, sys
for d in json.load(open(sys.argv[1]))["result"]["devices"]:
    link = d["connectionProperties"]
    if d["hardwareProperties"].get("deviceType") == "iPhone" and link.get("pairingState") == "paired" and link.get("transportType") == "wired":
        print(d["identifier"])
        break
PY
)
[[ -n "$device" ]] || stop "no iPhone connected by cable. Plug it in, unlock it and tap Trust."
require_unlocked

identity=$(security find-identity -v -p codesigning | sed -n 's/.*"\(Apple Development: .*\)"/\1/p' | head -1 || true)
[[ -n "$identity" ]] || stop "no valid signing certificate. In Xcode: Settings > Accounts, sign in, then Manage Certificates > + > Apple Development."
# The team id is the certificate's organisational unit. Never print it or write it to a tracked file.
team=$(security find-certificate -c "$identity" -p | openssl x509 -noout -subject -nameopt multiline | sed -n 's/^ *organizationalUnitName *= //p' | head -1 || true)
[[ -n "$team" ]] || stop "can't read the team from the signing certificate."

if [[ $do_export -eq 1 ]]; then
  ! pgrep -x Unity >/dev/null || stop "Unity is open. Run Claude > Build > Export iPhone Project there, then: tools/claude/iphone.sh --no-export"
else
  [[ -d $project/Unity-iPhone.xcodeproj ]] || stop "no Xcode project in $project. Run without --no-export, or Claude > Build > Export iPhone Project in Unity."
  exported=$(cat "$project/export-kind.txt" 2>/dev/null || true)
  [[ -n "$exported" ]] || stop "the last export didn't finish. Run Claude > Build > Export iPhone Project in Unity again."
  [[ "$exported" == "$kind" ]] || stop "the last export is a $exported build, not $kind. Export again from the Claude > Build menu, or change --release."
  echo "Using the $exported Xcode project from $(stat -f '%Sm' -t '%Y-%m-%d %H:%M' "$project/export-kind.txt")."
fi

if [[ -z "$ticket" || "$(tools/claude/lock.sh status)" != "$ticket for "* ]]; then
  code=0; tools/claude/lock.sh acquire iphone-build >/dev/null || code=$?
  [[ $code -ne 2 ]] || stop "the build lock is over 4 hours old, so its session probably died. Check its files, then release it."
  [[ $code -eq 0 ]] || stop "another session is building or testing. Try again when tools/claude/lock.sh status says free."
  trap 'rm -rf "$tmp"; tools/claude/lock.sh release iphone-build >/dev/null' EXIT
fi

mkdir -p "$logs"
stamp=$(date +%Y%m%d-%H%M%S)

if [[ $do_export -eq 1 ]]; then
  modified_files > "$tmp/before"
  echo "Exporting from Unity..."
  unity="/Applications/Unity/Hub/Editor/$(sed -n 's/^m_EditorVersion: //p' ProjectSettings/ProjectVersion.txt)/Unity.app/Contents/MacOS/Unity"
  [[ -x "$unity" ]] || stop "Unity isn't installed at $unity"
  code=0
  "$unity" -batchmode -quit -nographics -projectPath . -buildTarget iOS -executeMethod "ClaudeWorkflow.IosBuild.Export$kind" \
    -logFile "$logs/$stamp-unity.log" || code=$?
  modified_files | comm -13 "$tmp/before" - | cut -d' ' -f2- > "$tmp/changed"
  heading="Tracked files changed by the export"
else
  code=0
  git diff --name-only > "$tmp/changed"
  heading="Modified tracked files, some maybe by the export"
fi
if [[ -s "$tmp/changed" ]]; then
  echo "$heading (not reverted, don't commit them by accident):"
  sed 's/^/  /' "$tmp/changed"
fi
[[ $code -eq 0 ]] || stop "the Unity export failed, see $logs/$stamp-unity.log"

echo "Building with Xcode..."
products="$project/DerivedData/Build/Products/Release-iphoneos"
rm -rf "$products"/*.app
if ! xcodebuild -project "$project/Unity-iPhone.xcodeproj" -scheme Unity-iPhone -configuration Release \
  -destination "generic/platform=iOS" -derivedDataPath "$project/DerivedData" -allowProvisioningUpdates \
  CODE_SIGN_STYLE=Automatic CODE_SIGN_IDENTITY="Apple Development" DEVELOPMENT_TEAM="$team" \
  build > "$logs/$stamp-xcode.log" 2>&1; then
  grep -E "error:" "$logs/$stamp-xcode.log" | sort -u | head -5 | sed -E -e "s/$team/<team>/g" -e 's/Apple Development: [^"]*/<certificate>/g' >&2 || true
  stop "xcodebuild failed, see $logs/$stamp-xcode.log. Signing error: sign in under Xcode > Settings > Accounts."
fi

app=$(find "$products" -maxdepth 1 -name '*.app' | head -1 || true)
[[ -n "$app" ]] || stop "xcodebuild finished without an app, see $logs/$stamp-xcode.log"
bundle=$(plutil -extract CFBundleIdentifier raw "$app/Info.plist")

echo "Installing..."
xcrun devicectl device install app --device "$device" "$app" > "$logs/$stamp-install.log" 2>&1 || stop "the install failed, see $logs/$stamp-install.log"

require_unlocked
echo "Starting the app. Its log follows and is saved to $logs/$stamp-app.log; Ctrl+C stops the app."
# Unity logs to the system log; the variable copies that to the console.
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OS_ACTIVITY_DT_MODE": "enable"}' --device "$device" "$bundle" 2>&1 | tee "$logs/$stamp-app.log"
