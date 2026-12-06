-- Apply only after ECDICT rows have been imported.
CREATE INDEX IF NOT EXISTS idx_ecdict_words_word_nocase
  ON ecdict_words(word COLLATE NOCASE);