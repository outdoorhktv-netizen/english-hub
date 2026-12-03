# English Hub administrator login setup

Cloudflare Pages project: english-hub
Production URL: https://english-hub-ad8.pages.dev

1. Cloudflare Dashboard → Workers & Pages → english-hub → Settings → Functions.
2. Add a KV namespace binding: variable name ENGLISH_HUB_AUTH; create/select namespace english-hub-auth.
3. Settings → Variables and Secrets → add encrypted secret ADMIN_INITIAL_PASSWORD. Choose a unique password of at least 12 characters. Add to Production; add Preview only if needed.
4. Save settings, then deploy/merge this branch.

First successful login hashes the initial password with PBKDF2-HMAC-SHA-256 (100,000 iterations, the maximum supported by the Cloudflare Workers Web Crypto runtime) and stores only the hash in KV. The bootstrap secret is no longer used after the hash exists. Sessions are stored in KV, expire after 12 hours, and use an HttpOnly Secure SameSite=Lax cookie. Eight failed attempts per IP per 15-minute window are allowed. Changing the password revokes all sessions and signs the administrator out. Never put passwords in HTML or GitHub.