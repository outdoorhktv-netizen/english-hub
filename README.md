# English Hub — Phase 1

A responsive, multilingual static English-learning resource hub designed for Cloudflare Pages.

## Included in Phase 1
- Responsive dashboard and navigation
- English / Traditional Chinese / Simplified Chinese interface
- Learning categories and CEFR-inspired level filters
- Searchable curated resource directory
- Save / unsave resources using browser LocalStorage
- Starter daily study routine and planner suggestions
- No build step, framework, database, API key or backend required

## Deploy to Cloudflare Pages
1. Create a GitHub repository, for example `english-hub`.
2. Upload the contents of this folder to the repository root (the `index.html` must be at the root).
3. In Cloudflare Dashboard, open **Workers & Pages** → **Create** → **Pages** → **Connect to Git**.
4. Select the repository.
5. For a static site, leave the build command empty. Set the build output directory to `/` (or `.` if the UI requests a relative directory).
6. Deploy. Cloudflare Pages will serve `index.html`.

You can also use **Direct Upload** for a static asset deployment if preferred.

## Local preview
Open `index.html` in a browser. No installation is required.

## Important Phase 1 limitations
- Saved resources are stored only in the current browser/device.
- No user accounts, cloud sync, lesson completion, quizzes, audio hosting or AI tutor yet.
- Resource links lead to third-party providers. Their availability, prices and terms can change.
- CEFR labels are indicative recommendations, not official certifications.
- Review each third-party resource's terms before embedding, reproducing or redistributing its content.

## Source and attribution
The initial directory structure and selection of learning resources are inspired by:
https://github.com/yvoronoy/awesome-english

English Hub is an independent project and is not affiliated with the listed providers. The upstream repository indicates a CC0-1.0 license for its own contributed content; third-party names, trademarks, content and media remain subject to their respective rights and terms.
