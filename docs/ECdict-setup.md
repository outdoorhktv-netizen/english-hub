# ECDICT Phase 1 setup

This feature is optional and isolated from the existing English Hub authentication and learning-progress KV namespace.

## What is added

- A full-dictionary tab in Vocabulary Trainer.
- Exact/prefix search and individual word detail lookup.
- English definition, Chinese translation, phonetic, part of speech, word forms, Collins/Oxford flags, exam tags, corpus ranks and audio URL when supplied by ECDICT.
- A locally saved personal word list, scoped using English Hub's existing account-aware local storage.
- Two authenticated Pages Function endpoints backed by a dedicated D1 binding.
- A standard-library Python importer that builds a local SQLite size preview and a D1-compatible SQL file.

The large upstream CSV is deliberately not committed to this repository.

## One-time Cloudflare setup (after the PR is merged)

1. In Terminal, go to the local `english-hub` repository folder.
2. Create a separate D1 database:

   `npx wrangler d1 create english-hub-dictionary`

3. In Cloudflare Dashboard, open **Workers & Pages → english-hub → Settings → Bindings**.
4. Add a **D1 database** binding:
   - Variable name: `ENGLISH_HUB_DICTIONARY`
   - Database: `english-hub-dictionary`
   - Apply to Production. Add the same binding to Preview only if you intend to test preview deployments.
5. Download the upstream `ecdict.csv` from [skywind3000/ECDICT](https://github.com/skywind3000/ECDICT) to your Mac. Do not put it in the Git repository.
6. Apply the schema:

   `npx wrangler d1 execute english-hub-dictionary --remote --file=./migrations/0001_ecdict_schema.sql`

7. Generate the local preview and import SQL:

   `python3 scripts/import_ecdict.py /path/to/ecdict.csv`

   Replace `/path/to/ecdict.csv` with the actual path to the downloaded file. The script creates `ecdict-preview.sqlite3` and `ecdict-data.sql` in the current folder.

8. **Check the printed indexed SQLite preview size before importing.** The script refuses to generate the SQL file if the preview exceeds 450 MB by default. This is intentionally below the Free D1 database limit of 500 MB to leave headroom. Do not bypass this guard for the Free plan.
9. If the preview is at or below 450 MB, import the generated data:

   `npx wrangler d1 execute english-hub-dictionary --remote --file=./ecdict-data.sql`

10. Create the word-search index:

   `npx wrangler d1 execute english-hub-dictionary --remote --file=./migrations/0002_ecdict_indexes.sql`

11. Confirm the row count:

   `npx wrangler d1 execute english-hub-dictionary --remote --command "SELECT COUNT(*) AS words FROM ecdict_words;"`

12. Redeploy Pages (or trigger a new deployment) after adding the D1 binding. Sign in and open **Vocabulary Trainer → Full dictionary**.

## Important safeguards

- Use a new, dedicated database. Do not bind this dictionary to the existing auth or student-progress storage.
- Do not upload the CSV, generated SQL, or preview SQLite database to GitHub.
- The API only accepts English letters, digits, spaces, apostrophes, hyphens and periods, and returns at most 20 search matches.
- Search uses exact and indexed prefix matching; it deliberately avoids an expensive contains-anywhere scan over 760,000 rows.
- The app remains usable if the dictionary binding has not yet been configured; the new tab displays a setup message and existing vocabulary features continue to work.
- D1 Free currently has a 500 MB per-database storage limit. The preview guard is a preflight estimate, not a guarantee of the final Cloudflare storage size. Check the D1 database size after import.
- The MIT notice is retained in `THIRD_PARTY_NOTICES.md`.


## Verification checklist

After the D1 import and Pages redeployment:

- Sign in with a student account and open **Vocabulary Trainer → Full dictionary**.
- Search for `apple` (exact match) and `app` (prefix matches).
- Open a result and check pronunciation, definitions, translation, word forms and any available tags/ranks.
- Save a word, refresh the page, and confirm it remains in **My saved words** for that signed-in account.
- Try one spaced-review rating and confirm the review date changes.
- Return to the existing Vocabulary Trainer and verify the existing word bank, flashcards and frequency lists still work.
- Sign out and confirm the protected dictionary API cannot be used without signing in.

The importer was syntax-checked and exercised against a small sample CSV. The complete upstream dataset has not yet been imported or tested against your Cloudflare account; do that only after the local size preflight passes.
