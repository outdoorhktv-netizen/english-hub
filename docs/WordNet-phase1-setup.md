# WordNet Phase 1

This phase adds an optional Open English WordNet 2025 data layer beside ECDICT. It does not replace or rewrite ECDICT, authentication, KV data, saved words, or student learning progress.

## Data source and licence

Use the **Open English WordNet 2025** standard edition (not 2025+ unless you deliberately want selected proper nouns):

- Project: https://github.com/globalwordnet/english-wordnet
- Download: https://en-word.net/downloads
- File: `english-wordnet-2025.xml.gz` (GWN-LMF XML)
- Licence: CC BY 4.0, with attribution to both Princeton WordNet and the Open English WordNet team. See `THIRD_PARTY_NOTICES.md`.

WordNet groups words into senses and synsets, then links synsets through semantic relations such as hypernymy and antonymy.

## What this phase adds

- Separate `wordnet_synsets`, `wordnet_senses`, `wordnet_relations`, and `wordnet_meta` tables in the existing dedicated `english-hub-dictionary` D1.
- Authenticated API endpoints:
  - `/api/wordnet/search?q=...`
  - `/api/wordnet/word?word=...`
- A standard-library Python importer that converts the official GWN-LMF XML or .xml.gz file into ordered SQL batches.
- No dataset, generated SQL, or SQLite database is committed to GitHub.

## Before importing

1. Merge the PR and wait for Cloudflare Pages to deploy.
2. Download `english-wordnet-2025.xml.gz` from the official downloads page to your Mac. Do not upload it to GitHub.
3. In Terminal, go to your local `english-hub-main` project folder.
4. Apply the new schema:
   
   `npx wrangler d1 execute english-hub-dictionary --remote --file=./migrations/0003_wordnet_schema.sql`

5. Prepare SQL batches locally:
   
   `python3 scripts/import_wordnet.py ~/Downloads/english-wordnet-2025.xml.gz`

The importer creates a `wordnet-import` folder containing numbered SQL files and a manifest. It does not contact Cloudflare.

## Important Free-plan safeguard

- Do **not** run every generated SQL file in one go.
- Each file contains at most 15,000 row inserts. This is a conservative batch size, not a guarantee that a daily D1 quota can accommodate multiple files.
- Review `manifest.json`, the current D1 storage size, and the Cloudflare dashboard's daily Rows Written usage before importing.
- Import in the order shown in the manifest: all `synsets` files first, then all `senses` files, then all `relations` files.
- Only run a small number of batches per day, leaving room for normal site activity. Stop if Cloudflare reports a quota or storage error; wait for the quota reset rather than retrying the same batch.
- The script has a 450 MB generated-SQL preflight ceiling. This is a safety stop, not a promise that the final D1 database will fit. The existing ECDICT database is already about 90 MB by Wrangler's reported size, and D1's per-database Free limit is 500 MB. Check the real database size before proceeding.
- The schema and API can be deployed before importing data. Until import is complete, WordNet search will simply have no entries.

## Verification

After import and index creation:

`npx wrangler d1 execute english-hub-dictionary --remote --file=./migrations/0004_wordnet_indexes.sql`

Then check:

`npx wrangler d1 execute english-hub-dictionary --remote --command "SELECT COUNT(*) AS synsets FROM wordnet_synsets;"`

`npx wrangler d1 execute english-hub-dictionary --remote --command "SELECT COUNT(*) AS senses FROM wordnet_senses;"`

Sign in to English Hub and search for `bank`, `run`, or `light`. Each may have several distinct senses.

Do not re-import a batch that has already completed successfully.
