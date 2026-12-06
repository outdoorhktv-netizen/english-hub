-- English Hub ECDICT dictionary storage. Apply to a new dedicated D1 database.
CREATE TABLE IF NOT EXISTS ecdict_words (
  id INTEGER PRIMARY KEY,
  word TEXT NOT NULL,
  phonetic TEXT,
  definition TEXT,
  translation TEXT,
  pos TEXT,
  collins INTEGER,
  oxford INTEGER,
  tag TEXT,
  bnc INTEGER,
  frq INTEGER,
  exchange TEXT,
  detail TEXT,
  audio TEXT
);
CREATE TABLE IF NOT EXISTS ecdict_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);