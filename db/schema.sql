DROP TABLE IF EXISTS question_paragraphs;
DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS paragraphs;



CREATE EXTENSION IF NOT EXISTS "vector";


CREATE OR REPLACE FUNCTION join_sentences(s TEXT[])
RETURNS TEXT
LANGUAGE sql IMMUTABLE
AS $$ SELECT btrim(array_to_string(s, '')) $$;

CREATE TABLE IF NOT EXISTS paragraphs (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    sentences TEXT[] NOT NULL,
    body TEXT GENERATED ALWAYS AS (join_sentences(sentences)) STORED,
    tsv TSVECTOR GENERATED ALWAYS AS (
    setweight(to_tsvector('english', title), 'A') ||
    setweight(to_tsvector('english', join_sentences(sentences)), 'D')
    )  STORED,
    -- 384 = bge-small-en-v1.5 embedding size
    embedding VECTOR(384) 
);
CREATE INDEX IF NOT EXISTS paragraphs_tsv_idx ON paragraphs USING GIN (tsv);

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    type TEXT NOT NULL,
    level TEXT NOT NULL,
    split TEXT NOT NULL DEFAULT 'dev'   -- 'dev' (golden100) or 'heldout'
);

CREATE TABLE IF NOT EXISTS question_paragraphs (
    question_id TEXT REFERENCES questions(id),
    paragraph_id INTEGER REFERENCES paragraphs(id),
    is_gold BOOLEAN NOT NULL DEFAULT FALSE,
    gold_sentences INTEGER[] NOT NULL DEFAULT '{}',
    PRIMARY KEY (question_id, paragraph_id)
);


-- LLM response cache: not dropped on rebuild
CREATE TABLE IF NOT EXISTS llm_cache (
    model       TEXT        NOT NULL,
    prompt_hash TEXT        NOT NULL,
    response    TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (model, prompt_hash)
);