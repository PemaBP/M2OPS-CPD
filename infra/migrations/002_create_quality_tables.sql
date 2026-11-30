
BEGIN;

CREATE TABLE IF NOT EXISTS articles_propres (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL REFERENCES sources(nom),
    lien TEXT NOT NULL,
    titre TEXT NOT NULL CHECK (btrim(titre) <> ''),
    titre_normalise TEXT NOT NULL,
    resume TEXT,
    publie_le TIMESTAMPTZ NOT NULL,
    recupere_le TIMESTAMPTZ NOT NULL,
    rubrique JSONB NOT NULL DEFAULT '[]'::jsonb,
    nettoye_le TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (source, lien)
);

CREATE TABLE IF NOT EXISTS rejets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    article_brut_id TEXT NOT NULL,
    source TEXT NOT NULL REFERENCES sources(nom),
    lien TEXT NOT NULL,
    titre TEXT,
    regle TEXT NOT NULL,
    motif TEXT NOT NULL,
    article_reference_id TEXT,
    rejete_le TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (article_brut_id, regle)
);

CREATE INDEX IF NOT EXISTS idx_articles_propres_source
    ON articles_propres(source);

CREATE INDEX IF NOT EXISTS idx_articles_propres_publication
    ON articles_propres(publie_le);

CREATE INDEX IF NOT EXISTS idx_articles_propres_titre
    ON articles_propres(titre_normalise);

CREATE INDEX IF NOT EXISTS idx_rejets_source
    ON rejets(source);

CREATE INDEX IF NOT EXISTS idx_rejets_regle
    ON rejets(regle);

CREATE INDEX IF NOT EXISTS idx_rejets_date
    ON rejets(rejete_le);

COMMIT;
