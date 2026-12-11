# Monitoring setup for the Grok bot

What runs already, and what the owner has to connect before the bot can see traffic and rankings.

## Already running (no setup)

| What | Where | Output |
|---|---|---|
| Repo SEO checks: canonicals, sitemap, structured data, internal links, AI guide coverage | `pages-check` workflow, every PR and push to `main` (`scripts/seo-check.py`) | Red/green check |
| Live crawl check: discovery files, robots rules for AI crawlers incl. xAI, sitemap drift, per-page status/canonical/noindex/title/description/h1/JSON-LD, AI user-agent probes | `seo-monitor` workflow, Mondays 13:17 UTC and on demand (`scripts/live-seo-monitor.py`) | Job summary + `seo-monitor-report` JSON artifact (90 days) |
| IndexNow submission of changed pages (Bing, Yandex, Seznam, Naver) | `indexnow` workflow, every push to `main` | Run log |
| Secret scan | `secret-scan` workflow | Red/green check |

Fetch the latest live report with the GitHub API:

```
gh api "repos/boneshq/medicalbillingteam/actions/workflows/seo-monitor.yml/runs?per_page=1" --jq '.workflow_runs[0].id'
gh api "repos/boneshq/medicalbillingteam/actions/runs/<run_id>/artifacts" --jq '.artifacts[0].archive_download_url'
```

## Needs the owner (access the bot doesn't have yet)

Each item below is a decision for the owner: it grants an outside agent read access to business data.
Use read-only roles and a dedicated account or service account for the bot, never a personal login.

1. **Google Search Console** (domain property `medicalbillingteam.com`, verified at the 2026-10-18 cutover;
   see `docs/DNS-GSC-CUTOVER.md`). Create a Google Cloud service account, enable the Search Console API,
   and add the service account's email as a **Restricted** user on the property. The bot then calls
   `searchanalytics.query` for queries, pages, clicks, impressions, CTR and position.
2. **GA4** (property 559449061). Add the same service account as a **Viewer**, enable the Google Analytics
   Data API. Key events: `generate_lead` (by `form_type`), `phone_call_click` (by `cta_location`).
   QA traffic carries `?mbt_test=1` and is excluded at the source.
3. **Bing Webmaster Tools.** Import the site from Search Console, then create an API key
   (Settings > API access) for query and crawl stats. Bing also feeds ChatGPT search and Copilot.
4. **GitHub.** The bot needs read access to Actions artifacts and permission to open PRs (not to push to
   `main`). A fine-grained token scoped to this repository with Contents: read/write, Pull requests:
   read/write and Actions: read is enough; branch protection on `main` keeps merges with a human.
5. **X (for Grok visibility).** An official brand profile that the bot may draft posts for, if the owner
   wants one. Posting stays a human approval step.

Store any keys as secrets wherever the bot runs, never in this repository (`secret-scan` will flag them).

## KPIs to report weekly

- Indexed pages vs sitemap URLs (Search Console Pages report) and any new crawl errors.
- Clicks and impressions, last 28 days vs prior 28, for the site and for each `role: convert` page in `keywords.yml`.
- Queries at positions 5 to 20 with the most impressions (best near-term wins).
- Leads: `generate_lead` and `phone_call_click` by landing page (GA4).
- Monthly: AI-visibility share from `ai-visibility-prompts.yml` (prompts where the site is cited or AGS is named, per assistant).
