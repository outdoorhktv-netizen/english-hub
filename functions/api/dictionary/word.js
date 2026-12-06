import { currentSession, json } from "../auth/_shared.js";
function normaliseWord(value) { return String(value || "").trim().replace(/\s+/g, " "); }
export async function onRequestGet({ request, env }) {
  const session = await currentSession(request, env);
  if (!session) return json({ error: "Authentication required." }, 401);
  const db = env.ENGLISH_HUB_DICTIONARY;
  if (!db) return json({ error: "The ECDICT database is not connected yet.", code: "DICTIONARY_NOT_CONFIGURED" }, 503);
  const word = normaliseWord(new URL(request.url).searchParams.get("word"));
  if (!word || word.length > 80 || !/^[a-z0-9][a-z0-9 .'-]*$/i.test(word)) return json({ error: "Enter a valid English word or phrase." }, 400);
  try {
    const sql = "SELECT word, phonetic, definition, translation, pos, collins, oxford, tag, bnc, frq, exchange, detail, audio FROM ecdict_words WHERE word = ? COLLATE NOCASE ORDER BY CASE WHEN word = ? COLLATE NOCASE THEN 0 ELSE 1 END, CASE WHEN bnc IS NULL OR bnc = 0 THEN 1 ELSE 0 END, bnc, frq LIMIT 1";
    const entry = await db.prepare(sql).bind(word, word).first();
    if (!entry) return json({ error: "Word not found.", code: "WORD_NOT_FOUND" }, 404);
    return json({ entry });
  } catch (error) {
    console.error("ECDICT word lookup failed", error);
    return json({ error: "Dictionary lookup is temporarily unavailable." }, 500);
  }
}
