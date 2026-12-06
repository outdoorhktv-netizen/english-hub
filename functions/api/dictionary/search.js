import { currentSession, json } from "../auth/_shared.js";
const MAX_QUERY_LENGTH = 80;
const MAX_RESULTS = 20;
function normaliseQuery(value) { return String(value || "").trim().replace(/\s+/g, " "); }
export async function onRequestGet({ request, env }) {
  const session = await currentSession(request, env);
  if (!session) return json({ error: "Authentication required." }, 401);
  const db = env.ENGLISH_HUB_DICTIONARY;
  if (!db) return json({ error: "The ECDICT database is not connected yet.", code: "DICTIONARY_NOT_CONFIGURED" }, 503);
  const query = normaliseQuery(new URL(request.url).searchParams.get("q"));
  if (query.length < 2 || query.length > MAX_QUERY_LENGTH || !/^[a-z0-9][a-z0-9 .'-]*$/i.test(query)) return json({ error: "Enter an English word or phrase (2–80 characters)." }, 400);
  const prefix = query.replace(/[\\%_]/g, "\\$&") + "%";
  try {
    const sql = "SELECT word, phonetic, pos, translation, tag, collins, oxford, bnc, frq FROM ecdict_words WHERE word = ? COLLATE NOCASE OR word COLLATE NOCASE LIKE ? ESCAPE '\\' ORDER BY CASE WHEN word = ? COLLATE NOCASE THEN 0 ELSE 1 END, CASE WHEN bnc IS NULL OR bnc = 0 THEN 1 ELSE 0 END, bnc, frq, word COLLATE NOCASE LIMIT ?";
    const result = await db.prepare(sql).bind(query, prefix, query, MAX_RESULTS).all();
    return json({ query, results: result.results || [], limit: MAX_RESULTS });
  } catch (error) {
    console.error("ECDICT search failed", error);
    return json({ error: "Dictionary search is temporarily unavailable." }, 500);
  }
}
