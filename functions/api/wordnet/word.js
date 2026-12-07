import { currentSession, json } from "../auth/_shared.js";

function normaliseWord(value) {
  return String(value || "").trim().replace(/\s+/g, " ");
}

export async function onRequestGet({ request, env }) {
  const session = await currentSession(request, env);
  if (!session) return json({ error: "Authentication required." }, 401);

  const db = env.ENGLISH_HUB_DICTIONARY;
  if (!db) return json({ error: "The dictionary database is not connected.", code: "DICTIONARY_NOT_CONFIGURED" }, 503);

  const word = normaliseWord(new URL(request.url).searchParams.get("word"));
  if (!word || word.length > 80 || !/^[a-z0-9][a-z0-9 .'-]*$/i.test(word)) {
    return json({ error: "Enter a valid English word or phrase." }, 400);
  }

  try {
    const senses = await db.prepare(
      `SELECT s.sense_id, s.lemma, s.pos, s.synset_id,
              y.ili, y.definition, y.examples
       FROM wordnet_senses s
       JOIN wordnet_synsets y ON y.synset_id = s.synset_id
       WHERE s.lemma_norm = ? COLLATE NOCASE
       ORDER BY s.pos, s.sense_id
       LIMIT 30`
    ).bind(word.toLowerCase()).all();

    if (!senses.results?.length) return json({ error: "Word not found.", code: "WORD_NOT_FOUND" }, 404);

    const synsetIds = [...new Set(senses.results.map(row => row.synset_id))];
    const placeholders = synsetIds.map(() => "?").join(",");
    const [members, relations] = await Promise.all([
      db.prepare(
        `SELECT lemma, pos, synset_id FROM wordnet_senses
         WHERE synset_id IN (${placeholders})
         ORDER BY lemma COLLATE NOCASE LIMIT 100`
      ).bind(...synsetIds).all(),
      db.prepare(
        `SELECT r.source_synset_id, r.relation_type, r.target_synset_id,
                t.definition AS target_definition,
                (SELECT GROUP_CONCAT(s2.lemma, ', ')
                 FROM wordnet_senses s2
                 WHERE s2.synset_id = r.target_synset_id) AS target_words
         FROM wordnet_relations r
         LEFT JOIN wordnet_synsets t ON t.synset_id = r.target_synset_id
         WHERE r.source_synset_id IN (${placeholders})
         ORDER BY r.relation_type, r.target_synset_id
         LIMIT 150`
      ).bind(...synsetIds).all()
    ]);

    return json({
      word,
      senses: senses.results,
      synonyms: members.results || [],
      relations: relations.results || []
    });
  } catch (error) {
    console.error("WordNet lookup failed", error);
    return json({ error: "WordNet lookup is temporarily unavailable." }, 500);
  }
}
