-- Additive migration. Review in isolated PostgreSQL/Supabase before production.
-- No existing owner records, auth users, vault keys or Google tokens are changed.
BEGIN;
CREATE TABLE IF NOT EXISTS public.nn_owner_sessions_v1 (
 session_hash text PRIMARY KEY CHECK (session_hash ~ '^[0-9a-f]{64}$'),
 sealed text NOT NULL CHECK (length(sealed) BETWEEN 40 AND 32768),
 expires_at timestamptz NOT NULL,
 revision bigint NOT NULL DEFAULT 1 CHECK (revision > 0)
);
ALTER TABLE public.nn_owner_sessions_v1 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.nn_owner_sessions_v1 FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.nn_owner_sessions_v1 FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.nn_owner_sessions_v1 TO service_role;
CREATE INDEX IF NOT EXISTS nn_owner_sessions_v1_expiry ON public.nn_owner_sessions_v1(expires_at);
COMMIT;
