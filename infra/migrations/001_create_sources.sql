CREATE TABLE IF NOT EXISTS sources (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom TEXT NOT NULL UNIQUE,
    type TEXT NOT NULL CHECK (type IN ('PQN', 'PQR')),
    region TEXT NOT NULL,
    url_flux TEXT,
    actif BOOLEAN NOT NULL DEFAULT FALSE,
    derniere_reussite TIMESTAMPTZ,
    echecs_consecutifs INTEGER NOT NULL DEFAULT 0
        CHECK (echecs_consecutifs >= 0),
    etag TEXT,
    last_modified TEXT,
    CONSTRAINT source_active_avec_url
        CHECK (NOT actif OR url_flux IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS idx_sources_actif
    ON sources (actif);