
BEGIN;

-- Cache des embeddings.
CREATE TABLE IF NOT EXISTS embeddings (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    article_id TEXT NOT NULL
        REFERENCES articles_propres(id),

    modele TEXT NOT NULL,
    version_modele TEXT NOT NULL,
    hash_entree TEXT NOT NULL,

    dimension INTEGER NOT NULL
        CHECK (dimension > 0),

    vecteur REAL[] NOT NULL,

    cree_le TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (cardinality(vecteur) = dimension),

    UNIQUE (
        article_id,
        modele,
        version_modele,
        hash_entree
    )
);


-- Traçabilité des exécutions MLOps.
CREATE TABLE IF NOT EXISTS runs (
    id UUID PRIMARY KEY,

    debut_le TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    fin_le TIMESTAMPTZ,

    fenetre_debut TIMESTAMPTZ NOT NULL,
    fenetre_fin TIMESTAMPTZ NOT NULL,

    nombre_articles INTEGER NOT NULL
        CHECK (nombre_articles >= 0),

    hash_entree TEXT NOT NULL,

    modele_embedding TEXT NOT NULL,
    version_embedding TEXT NOT NULL,

    algorithme TEXT NOT NULL,

    parametres JSONB NOT NULL DEFAULT '{}'::jsonb,
    metriques JSONB NOT NULL DEFAULT '{}'::jsonb,
    artefacts JSONB NOT NULL DEFAULT '{}'::jsonb,

    statut TEXT NOT NULL DEFAULT 'en_cours'
        CHECK (
            statut IN (
                'en_cours',
                'succes',
                'echec'
            )
        ),

    verdict TEXT NOT NULL DEFAULT 'non_evalue'
        CHECK (
            verdict IN (
                'non_evalue',
                'accepte',
                'recale',
                'revue'
            )
        ),

    erreur TEXT,

    CHECK (fenetre_fin > fenetre_debut),

    CHECK (
        fin_le IS NULL
        OR fin_le >= debut_le
    )
);


-- Thèmes produits par une exécution.
CREATE TABLE IF NOT EXISTS themes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    run_id UUID NOT NULL
        REFERENCES runs(id) ON DELETE CASCADE,

    label INTEGER NOT NULL
        CHECK (label >= 0),

    nom TEXT NOT NULL
        CHECK (btrim(nom) <> ''),

    mots_cles JSONB NOT NULL DEFAULT '[]'::jsonb,

    taille INTEGER NOT NULL
        CHECK (taille > 0),

    cree_le TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (run_id, label),

    UNIQUE (run_id, id, label)
);


-- Affectation des articles aux thèmes.
CREATE TABLE IF NOT EXISTS articles_themes (
    run_id UUID NOT NULL
        REFERENCES runs(id) ON DELETE CASCADE,

    article_id TEXT NOT NULL
        REFERENCES articles_propres(id),

    theme_id BIGINT,

    label INTEGER NOT NULL
        CHECK (label >= -1),

    affecte_le TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (run_id, article_id),

    FOREIGN KEY (run_id, theme_id, label)
        REFERENCES themes(run_id, id, label)
        ON DELETE CASCADE,

    CHECK (
        (label = -1 AND theme_id IS NULL)
        OR
        (label >= 0 AND theme_id IS NOT NULL)
    )
);


-- Index de consultation.
CREATE INDEX IF NOT EXISTS idx_embeddings_article
    ON embeddings(article_id);

CREATE INDEX IF NOT EXISTS idx_embeddings_modele
    ON embeddings(modele, version_modele);

CREATE INDEX IF NOT EXISTS idx_runs_debut
    ON runs(debut_le DESC);

CREATE INDEX IF NOT EXISTS idx_runs_statut
    ON runs(statut);

CREATE INDEX IF NOT EXISTS idx_runs_verdict
    ON runs(verdict);

CREATE INDEX IF NOT EXISTS idx_themes_run
    ON themes(run_id);

CREATE INDEX IF NOT EXISTS idx_articles_themes_theme
    ON articles_themes(theme_id);

CREATE INDEX IF NOT EXISTS idx_articles_themes_article
    ON articles_themes(article_id);

COMMIT;
