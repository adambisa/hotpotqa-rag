CREATE EXTENSION IF NOT EXISTS "vector";

CREATE OR REPLACE FUNCTION join_sentences(s TEXT[])
RETURNS TEXT
LANGUAGE sql IMMUTABLE
AS $$ SELECT btrim(array_to_string(s, '')) $$;

CREATE TABLE IF NOT EXISTS paragraphs (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    sentences TEXT[] NOT NULL,
    body TEXT GENERATED ALWAYS AS (join_sentences(sentences)) STORED
);

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    type TEXT NOT NULL,
    level TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_paragraphs (
    question_id TEXT REFERENCES questions(id),
    paragraph_id INTEGER REFERENCES paragraphs(id),
    is_gold BOOLEAN NOT NULL DEFAULT FALSE,
    gold_sentences INTEGER[] NOT NULL DEFAULT '{}',
    PRIMARY KEY (question_id, paragraph_id)
);