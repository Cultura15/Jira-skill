---
paths:
  - "supabase/**"
---

# Supabase rules

- **Migrations are append-only.** Never edit a migration that may have been applied. Add a new file `supabase/migrations/YYYYMMDDHHMMSS_short_name.sql`.
- **RLS on every table**, with explicit policies. New table = `enable row level security` in the same migration.
- No `security definer` function without a fixed `search_path` and input checks. Columns and tables are `snake_case`.
- Rules that matter are enforced in the database, not only in the app.
- **Edge Functions:** validate all input, read secrets from env (`Deno.env.get`), never log passwords or tokens, and return generic auth errors (no account enumeration).
- **Keys:** only the *publishable* key goes in the app. The secret key never goes in the repo or the app.
- **Hosted project:** every remote command goes through `tools/claude/supabase.sh`, only after the owner's OK in chat. It checks the branch and that `.env.local` names one project. Values it reads there: `SUPABASE_PROJECT_REF`, `SUPABASE_URL`; optional `SUPABASE_ACCESS_TOKEN`, `SUPABASE_DB_PASSWORD`, and `SUPABASE_FUNCTION_SECRETS` (names of the secrets that `secrets` uploads, separated by commas).
- Verify with `supabase db lint` and a local `supabase db reset` when the CLI is available. If it isn't, write "unverified" on the ticket.
