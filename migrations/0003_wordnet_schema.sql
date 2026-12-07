-- Open English WordNet tables. Kept separate from ECDICT and student progress.
CREATE TABLE IF NOT EXISTS wordnet_synsets (
  synset_id TEXT PRIMARY KEY,
  ili TEXT,
  pos TEXT,
  definition TEXT,
  examples TEXT
);
CREATE TABLE IF NOT EXISTS wordnet_senses (
  sense_id TEXT PRIMARY KEY,
  lemma TEXT NOT NULL,
  lemma_norm TEXT NOT NULL,
  pos TEXT,
  synset_id TEXT NOT NULL,
  lexical_entry_id TEXT
);
CREATE TABLE IF NOT EXISTS wordnet_relations (
  relation_id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_synset_id TEXT NOT NULL,
  relation_type TEXT NOT NULL,
  target_synset_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS wordnet_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
