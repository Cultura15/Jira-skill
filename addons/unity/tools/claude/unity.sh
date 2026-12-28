#!/usr/bin/env bash
# Compiles or tests this project with the editor closed. macOS, and Git Bash on Windows.
# Usage: tools/claude/unity.sh compile | test EditMode | test PlayMode ["<category>;<category>"]
# Another install folder: set UNITY_EDITOR to the full path of the Unity program.
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

version=$(sed -n 's/^m_EditorVersion: //p' ProjectSettings/ProjectVersion.txt | tr -d '\r')
case "$(uname -s)" in
  Darwin) default="/Applications/Unity/Hub/Editor/$version/Unity.app/Contents/MacOS/Unity" ;;
  *) default="/c/Program Files/Unity/Hub/Editor/$version/Editor/Unity.exe" ;;
esac
unity="${UNITY_EDITOR:-$default}"
[[ -x "$unity" ]] || { echo "unity: Unity $version isn't at $unity" >&2; exit 1; }
mkdir -p Logs

case "${1:-}" in
  compile)
    log=Logs/claude-compile.log
    code=0; "$unity" -batchmode -quit -nographics -projectPath . -logFile "$log" || code=$?
    grep -E "error CS|warning CS|Compilation failed|another Unity instance" "$log" | sort -u || true
    echo "compile: exit $code, log $log"
    exit "$code" ;;
  test)
    mode="${2:-}"
    [[ "$mode" == EditMode || "$mode" == PlayMode ]] || { echo "unity: test EditMode or PlayMode" >&2; exit 64; }
    results="Logs/claude-tests-$mode.xml" log="Logs/claude-tests-$mode.log"
    options=(-batchmode -projectPath . -runTests -testPlatform "$mode" -testResults "$PWD/$results" -logFile "$log")
    [[ "$mode" == PlayMode ]] || options+=(-nographics)
    [[ -z "${3:-}" ]] || options+=(-testCategory "$3")
    for try in 1 2; do   # Unity sometimes dies before it writes a result
      rm -f "$results" "$log"
      code=0; "$unity" "${options[@]}" || code=$?
      [[ ! -s "$results" ]] || break
      if grep -q "another Unity instance" "$log" 2>/dev/null; then
        echo "unity: the project is open in Unity: close it, or run the tests in the editor" >&2; exit 3
      fi
      if grep -E "error CS" "$log" 2>/dev/null | sort -u; then exit 1; fi
      echo "unity: no results, try $try" >&2
    done
    [[ -s "$results" ]] || { echo "unity: tests did not run, see $log" >&2; exit 1; }
    grep -o '<test-run [^>]*' "$results" | grep -oE ' (total|passed|failed|skipped)="[0-9]+"' | tr -d '\n' || true
    echo " exit $code, $results"
    grep -oE '<test-case [^>]*result="Failed"' "$results" | grep -oE ' fullname="[^"]*"' || true
    exit "$code" ;;
  *) sed -n '3,4s/^# //p' "$0" >&2; exit 64 ;;
esac
