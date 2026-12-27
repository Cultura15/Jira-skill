#!/bin/bash
# Screenshot of ONE app window, for evidence. Never the whole screen: other windows can hold private things.
#   tools/claude/evidence/capture-screenshot.sh list                             windows you can capture
#   tools/claude/evidence/capture-screenshot.sh "iPhone Mirroring" out.png       the app's biggest window
# The app itself is best captured with its own or the browser tool (see .claude/skills/done/evidence.md).
# The first time, macOS asks for Screen Recording permission: the owner allows it in System Settings.
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,6p' "$0"; exit 1; }

windows() {
  swift - <<'SWIFT'
import CoreGraphics
let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
for window in all where window[kCGWindowLayer as String] as? Int == 0 {
    guard let id = window[kCGWindowNumber as String] as? Int, let app = window[kCGWindowOwnerName as String] as? String,
          let bounds = window[kCGWindowBounds as String] as? [String: Double], let w = bounds["Width"], let h = bounds["Height"], w > 100, h > 100 else { continue }
    print("\(Int(w * h))\t\(id)\t\(app)\t\(Int(w))x\(Int(h))")
}
SWIFT
}

if [ "$1" = list ]; then windows | sort -rn | cut -f3,4; exit; fi
[ $# -eq 2 ] || { echo "Say where to save it: $0 \"$1\" out.png" >&2; exit 1; }
id=$(windows | sort -rn | awk -F'\t' -v app="$1" '$3 == app && !found { print $2; found = 1 }')
[ -n "$id" ] || { echo "No open window of \"$1\". See: $0 list" >&2; exit 1; }
mkdir -p "$(dirname "$2")"
screencapture -x -o -l "$id" "$2" 2>/dev/null || true
[ -s "$2" ] || { echo "Nothing captured. Allow Screen Recording for this app in System Settings > Privacy & Security." >&2; exit 1; }
echo "$2"
