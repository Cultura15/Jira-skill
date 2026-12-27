# Supabase checks (when `supabase/` changed)

- `supabase db lint` and a local `supabase db reset` if the CLI is installed. If it isn't, mark "unverified: Supabase CLI not installed".
- Re-read new migrations for row level security and append-only rules.
