-- LazyElephant demo seed.
--
-- This intentionally contains imperfect choices so the tool has real,
-- honest things to recommend on a fresh database:
--   * users.profile is JSONB with no GIN index   -> jsonb-no-gin
--   * events has no primary key                   -> no-primary-key
--   * idx_events_note is never used               -> unused-index
--   * leading-wildcard ILIKE on events.note       -> text-search
--   * a frequently repeated GROUP BY aggregate    -> caching-opportunity
--   * sequential scans on a large-ish table       -> seq-scan-large-table

CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- A well-modelled table (has a primary key) but with an unindexed JSONB blob.
CREATE TABLE users (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email       text NOT NULL UNIQUE,
    profile     jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at  timestamptz NOT NULL DEFAULT now()
);

INSERT INTO users (email, profile)
SELECT
    'user' || g || '@example.com',
    jsonb_build_object(
        'plan', (ARRAY['free', 'pro', 'team'])[1 + (g % 3)],
        'country', (ARRAY['BR', 'US', 'PT', 'DE'])[1 + (g % 4)]
    )
FROM generate_series(1, 5000) AS g;

-- A larger table with NO primary key and a never-used index.
CREATE TABLE events (
    user_id     bigint NOT NULL,
    kind        text NOT NULL,
    note        text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

INSERT INTO events (user_id, kind, note)
SELECT
    1 + (g % 5000),
    (ARRAY['login', 'purchase', 'logout', 'view'])[1 + (g % 4)],
    'event note number ' || g || ' lorem ipsum dolor sit amet'
FROM generate_series(1, 40000) AS g;

-- Deliberately useless: nothing queries events.note by equality.
CREATE INDEX idx_events_note ON events (note);

-- A normal, well-indexed relationship for contrast.
CREATE TABLE orders (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     bigint NOT NULL REFERENCES users (id),
    total_cents integer NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_orders_user_id ON orders (user_id);

INSERT INTO orders (user_id, total_cents)
SELECT 1 + (g % 5000), 100 + (g % 9900)
FROM generate_series(1, 8000) AS g;

ANALYZE;

-- Generate realistic activity so pg_stat_statements + scan stats are
-- populated and the Recommendations page is meaningful immediately.
DO $$
BEGIN
  FOR i IN 1..60 LOOP
    -- leading-wildcard search (cannot use a btree index) -> seq scan
    PERFORM count(*) FROM events WHERE note ILIKE '%lorem%';
    -- frequently repeated aggregate -> "consider caching" territory
    PERFORM kind, count(*) FROM events GROUP BY kind;
  END LOOP;
END $$;
