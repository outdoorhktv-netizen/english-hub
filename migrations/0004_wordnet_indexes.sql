CREATE INDEX IF NOT EXISTS idx_wordnet_senses_lemma_norm
  ON wordnet_senses(lemma_norm, pos);
CREATE INDEX IF NOT EXISTS idx_wordnet_senses_synset
  ON wordnet_senses(synset_id);
CREATE INDEX IF NOT EXISTS idx_wordnet_rel_source
  ON wordnet_relations(source_synset_id, relation_type);
CREATE INDEX IF NOT EXISTS idx_wordnet_rel_target
  ON wordnet_relations(target_synset_id);
