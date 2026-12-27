#!/usr/bin/env bash
# Supabase CLI against the project in .env.local only (see .claude/rules/supabase.md).
# Usage: tools/claude/supabase.sh status | push [--dry-run] [--seed] | functions [name] | secrets | bootstrap   [--yes]
# --yes answers the CLI prompts for hosted changes (needed when no terminal is attached). Use it only after the owner said OK.
set -euo pipefail

die() { echo "supabase.sh: $*" >&2; exit 1; }

root=$(git rev-parse --show-toplevel)
cd "$root"

[ "$(git branch --show-current)" = "@@WORKING_BRANCH@@" ] || die "run this on the @@WORKING_BRANCH@@ branch only."

env_file=.env.local
[ -f "$env_file" ] || die "$env_file not found. Create it with SUPABASE_PROJECT_REF and SUPABASE_URL, and keep it out of git."

# KEY=value lines; comments and blanks skipped; surrounding quotes removed. Values are never printed.
env_value() {
  local line
  line=$(grep -E "^[[:space:]]*(export[[:space:]]+)?$1=" "$2" | tail -n 1 || true)
  line=${line#*=}
  line=${line%$'\r'}
  line=${line%\"}; line=${line#\"}; line=${line%\'}; line=${line#\'}
  printf '%s' "$line"
}

ref=$(env_value SUPABASE_PROJECT_REF "$env_file")
url=$(env_value SUPABASE_URL "$env_file")
[ -n "$ref" ] || die "SUPABASE_PROJECT_REF is empty in $env_file."
[[ "$url" == "https://$ref.supabase.co"* ]] || die "SUPABASE_URL does not match SUPABASE_PROJECT_REF in $env_file."

if command -v supabase >/dev/null 2>&1; then cli=(supabase); else cli=(npx --no-install supabase); fi

# Optional: the project may live in another Supabase account than the CLI's own login.
access_token=$(env_value SUPABASE_ACCESS_TOKEN "$env_file")
[ -n "$access_token" ] && export SUPABASE_ACCESS_TOKEN="$access_token"

# Every command names the project ref with --remote=<ref>, so the folder's CLI link is never used or changed.
remote=(--remote="$ref")
args_in=()
for a in "$@"; do
  if [ "$a" = "--yes" ]; then remote+=(--yes); else args_in+=("$a"); fi
done
set -- ${args_in[@]+"${args_in[@]}"}
secret_file=""
trap '[ -n "$secret_file" ] && rm -f "$secret_file"; true' EXIT

# Optional: without it the CLI goes through the Management API with its login. Read from the env so it never appears in argv.
export_db_password() {
  local password
  password=$(env_value SUPABASE_DB_PASSWORD "$env_file")
  [ -n "$password" ] && export SUPABASE_DB_PASSWORD="$password"
  return 0
}

cmd_status() { export_db_password; "${cli[@]}" migration list "${remote[@]}"; }

cmd_push() {
  local args=(db push "${remote[@]}")
  for a in "$@"; do
    case "$a" in
      --dry-run) args+=(--dry-run) ;;
      --seed) args+=(--include-seed) ;;
      *) die "push: unknown option $a" ;;
    esac
  done
  export_db_password
  "${cli[@]}" "${args[@]}"
}

cmd_functions() { "${cli[@]}" functions deploy "$@" "${remote[@]}"; }

cmd_secrets() {
  local names name value
  names=$(env_value SUPABASE_FUNCTION_SECRETS "$env_file")
  [ -n "$names" ] || die "SUPABASE_FUNCTION_SECRETS is empty in $env_file. List the secret names there, separated by commas."
  secret_file=$(mktemp)
  chmod 600 "$secret_file"
  for name in ${names//,/ }; do
    value=$(env_value "$name" "$env_file")
    [ -n "$value" ] || die "$name is empty in $env_file."
    printf '%s=%s\n' "$name" "$value" >> "$secret_file"
  done
  "${cli[@]}" secrets set --env-file "$secret_file" "${remote[@]}"
}

case "${1:-}" in
  status) cmd_status ;;
  push) shift; cmd_push "$@" ;;
  functions) shift; cmd_functions "$@" ;;
  secrets) cmd_secrets ;;
  bootstrap) cmd_push --seed; cmd_functions; [ -z "$(env_value SUPABASE_FUNCTION_SECRETS "$env_file")" ] || cmd_secrets; cmd_status ;;
  *) die "usage: status | push [--dry-run] [--seed] | functions [name] | secrets | bootstrap   [--yes]" ;;
esac
