import { currentSession, json } from "../auth/_shared.js";

const MAX_QUERY_LENGTH = 80;
const MAX_RESULTS = 15;

function normaliseQuery(value) {
  return String(value || "").trim().replace(/\s+/g, " ");
}

export async function onRequestGet({ request, env }) {
  const session = await currentSession(request, env);
  if (!session) return json({ error: "Authentication required." }, 401);

  const db = env.ENGLISH_HUB_DICTIONARY;
  if (!db) return json({ error: "The dictionary database is not connected.", code: "DICTIONARY_NOT_CONFIGURED" }, 503);

  const query = normaliseQuery(new URL(request.url).searchParams.get("q"));
  if (query.length < 2 || query.length > MAX_QUERY_LENGTH || !/^[a-z0-9][a-z0-9 .'-]*$/i.test(query)) {
    return json({ error: "Enter an English word or phrase (2–80 characters)." }, 400);
  }

  try {
    const rows = await db.prepare(
      `SELECT s.sense_id, s.lemma, s.pos, s.synset_id,
              y.definition
       FROM wordnet_senses s
       LEFT JOIN wordnet_synsets y ON y.synset_id = s.synset_id
       WHERE s.lemma_norm = ? COLLATE NOCASE
          OR s.lemma_norm LIKE ? ESCAPE '\\'
       ORDER BY CASE WHEN s.lemma_norm = ? COLLATE NOCASE THEN 0 ELSE 1 END,
                s.lemma_norm, s.pos, s.sense_id
       LIMIT ?`
    ).bind(query.toLowerCase(), query.toLowerCase().replace(/[\\%_]/g, "\\$&") + "%", query.toLowerCase(), MAX_RESULTS).all();

    return json({ query, results: rows.results || [], limit: MAX_RESULTS });
  } catch (error) {
    console.error("WordNet search failed", error);
    return json({ error: "WordNet search is temporarily unavailable." }, 500);
  }
}
