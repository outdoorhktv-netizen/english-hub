# English Hub — Phase 2D Listening Lab

This package extends Phase 2C and preserves Phase 1, Phase 2A Vocabulary Trainer, Phase 2B Grammar Academy and Phase 2C Reading Lab.

## Phase 2D features
- Podcast-first listening library curated from the Listening section of https://github.com/yvoronoy/awesome-english
- 26 podcast sources grouped by beginner-friendly, intermediate, advanced, technology and interview formats
- CEFR guidance, accent labels, listening tips and links to official publisher pages
- A 20-minute listening routine
- Personal listening log: episode, date, minutes, URL, summary and vocabulary
- Local browser storage; no login, backend, Worker, D1, API or token
- Audio and transcripts are played/read on the original publisher's website. No third-party audio is copied or re-hosted. Availability and transcript access vary by publisher and episode.
- Interface available in English, Traditional Chinese and Simplified Chinese

## Deploy to Cloudflare Pages
1. Unzip this package.
2. Back up your current GitHub repository version.
3. Replace the root `index.html` with the included `index.html`; keep `_headers`.
4. Commit the changes to GitHub. Cloudflare Pages will deploy automatically.
5. No build command is required; set the output directory to `/` or `.`.

## Data and privacy
Listening logs are stored in the browser's localStorage on the current device and browser. They do not sync across devices and will be lost if site data is cleared.

## Source and attribution
Podcast recommendations and category structure are based on the Listening section of the public `yvoronoy/awesome-english` collection. English Hub links to the original publishers and does not claim ownership of their audio, transcripts or branding.


## ECDICT Phase 1 · Full dictionary

- Adds an authenticated full-dictionary search and word-detail experience to Vocabulary Trainer.
- Uses a dedicated D1 database binding named `ENGLISH_HUB_DICTIONARY`; existing authentication and student progress remain in their current KV/local-storage paths.
- Includes a local Python importer and indexed SQLite size preflight. The upstream CSV is large, so it is intentionally not committed to this repository.
- See [ECDICT setup instructions](docs/ECdict-setup.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
