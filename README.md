# Chump Growth HQ 📈 (chumpchange-growth)

Your free, self-running BabyLoveGrowth for **chumpchange.win**. GitHub Actions does the work on a schedule, commits the results, and the dashboard (GitHub Pages) updates itself. **$0. Nothing posts anywhere and nothing touches your live site without your OK.**

Dashboard: `https://cnj247-debug.github.io/chumpchange-growth/` (set to `noindex` so it stays off Google)

| Job | When (Central) | What it does |
|---|---|---|
| Site audit | Mon 6 AM | Crawls chumpchange.win: titles, descriptions, H1s, canonicals, OG/Twitter, alt text, sitemap, robots, structured data, viewport, broken links (incl. every casino link). Gives you a ranked fix list with the exact fix. |
| Keyword finder | Mon 7 AM | Google Autocomplete on every casino name (pulled live from your site) + "legit / review / no deposit bonus / promo code / free sweeps coins" + general sweeps searches. Groups them into blog topics. **Volume: unknown.** No free source has real volumes, so it doesn't make any up. |
| Blog draft | Tue 6 AM | Writes a full SEO article from the top topic (title, meta, FAQ schema, internal links, casino cards) as a **draft** for you to review. |
| Social posts | Wed 6 AM | 3 Facebook, 3 X, 2 Pinterest posts in your voice. |
| Reddit finder | Every 2 days, 8 AM | Finds questions your list answers + a reply draft for you to post **by hand**. |
| Weekly digest | Sun 6 PM | Opens a GitHub Issue that @mentions you, so GitHub emails you the week's summary. |
| Publish draft | When you tap it | Opens a pull request on your ChumpChange repo adding the post. It goes live when you merge it. |

Every job also has a **Run now** button on the dashboard.

## One-time setup (about 15 min)

**Easiest way:** sign in to GitHub once on Grok Bot's computer, and it creates the repo, uploads everything, and turns on Pages and Actions for you.

**By hand (use a computer, not a phone):**
1. **Create the repo.** Go to github.com/new, name it `chumpchange-growth`, and make it **Public**. It has to be public for free Pages and unlimited free Actions minutes. Don't add a README.
2. **Upload the files.** On the empty repo page, click "uploading an existing file". Drag in **everything inside** this folder, including the `.github` folder, then Commit. Check that `.github/workflows/` shows 8 files. If it's missing, use Add file → Create new file, type `.github/workflows/audit.yml`, and paste each one in.
3. **Let Actions write.** Settings → Actions → General → Workflow permissions → **Read and write permissions** → Save.
4. **Turn on Pages.** Settings → Pages → Source: **GitHub Actions**.
5. **First run.** Actions tab → enable workflows if asked → **Update dashboard** → Run workflow. Then run **Site audit**, **Keyword finder**, **Blog draft**, **Social posts**, and **Reddit finder** once each. After that, it all runs on its own.
6. **Get the emails.** github.com/settings/notifications → turn **Email** on for "Participating, @mentions and custom". Then hit **Watch** on the repo.

## Optional upgrades (all free)
Add these under Settings → Secrets and variables → Actions.
- **AI writer:** add secret `AI_API_KEY` with a free key from aistudio.google.com/apikey (no card needed). Without it, posts, replies, and social come from smart templates built from your real casino data. With it, Google's free Gemini Flash-Lite tier writes them fresh. The bot picks the model itself, and about 6 calls a week stays far under the free daily limit. Note: GitHub Models was shut down on July 30, 2026, so it can't be used here. Any OpenAI-compatible free API works too: set variables `AI_BASE_URL` and `AI_MODEL`.
- **One-tap publishing:** add secret `CHUMPCHANGE_TOKEN`. To make it: github.com/settings/personal-access-tokens/new → Fine-grained → Repository access: *Only* ChumpChange → Permissions: **Contents** and **Pull requests** set to Read and write → longest expiry. Without it, Publish gives you a downloadable file to upload instead.
- **Reddit API:** Reddit blocks most cloud servers. If the Reddit tab says "blocked", you can create a free *script* app at reddit.com/prefs/apps and add `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` (Reddit may need to approve API access). Until then, the tab gives you one-tap Reddit searches and ready-made replies.
- **No digest emails:** add variable `DIGEST` = `off`.

## Rules it follows (so Google doesn't bury you)
- No link exchanges, PBNs, or paid links. The Backlinks tab is only legit, free listings and outreach.
- Nothing is ever auto-posted, whether to Reddit, social, or your site. Drafts stay `noindex` until you publish.
- No made-up search volumes or bonus amounts. Numbers come from your own site's casino list.

## Files
`scripts/` holds the Python jobs (stdlib only, no installs), `docs/` is the dashboard plus `data/*.json` and `drafts/`, `templates/` holds the blog page design, and `config.json` has the site, subreddits, and Reddit searches you can edit. To run locally: `cd scripts && python3 audit.py` (same for keywords, reddit, blog, social, digest).
