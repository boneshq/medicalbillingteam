# SEO and GEO readiness audit, 2026-12-11

Scope: the repository as of `f030db5` (main). The live site could not be fetched from the audit
environment, so live behavior is covered by the new `seo-monitor` workflow, which runs from GitHub.

## Verdict

The technical foundation is strong. Crawl access, sitemap, canonicals, structured data, `llms.txt` /
`llms-full.txt`, IndexNow and a repo-level SEO check in CI were already in place. The gaps were on the
monitoring side: nothing checked the **live** site after deploy, there was no written brief or keyword
map an agent could work from, and no access to ranking or traffic data. This change adds the first two
and documents the third (it needs the owner).

## What is already in good shape

| Area | Finding |
|---|---|
| Crawl access | `robots.txt` allows all crawlers and names 24 AI and search bots explicitly; noindex is done with meta tags, not Disallow |
| Sitemap | 53 indexable URLs with `lastmod`; noindex pages (`/thank-you/`, `/404.html`, `/pricing/` redirect) excluded |
| Canonicals and indexing | One self-canonical per page; `seo-check` enforces it in CI |
| Structured data | Organization, WebSite, BreadcrumbList on every page; Article with `datePublished`/`dateModified` on guides; FAQPage on 40+ pages; HowTo on `/how-it-works/`; CollectionPage/ItemList on hubs |
| AI discovery (GEO) | `llms.txt` (curated) and `llms-full.txt` (generated from current content) both served; key facts block at the top of `llms.txt` states affiliation and claim limits plainly, which is what answer engines quote |
| Content signals | Visible "Updated" dates, short-answer intros, sourced statistics, weekly sourced news digests, original data page (cost by state) |
| Social cards | Open Graph and Twitter card tags on every page |
| Indexing speed | IndexNow submission after each deploy |
| Guardrails | `pages-check` prevents internal files from publishing; `secret-scan`; documented claim rules |

## Changes in this PR

1. **xAI / Grok crawlers allowed explicitly.** `xAI-Grok` (training) and `GrokBot`, `Grok-DeepSearch`
   (search/assistant) added to `_build/config.json`; `robots.txt` regenerated. They were already allowed
   by `User-agent: *`; naming them matches how every other AI crawler is listed.
2. **Organization `sameAs` support.** New `same_as` list in `_build/config.json` feeds `sameAs` on the
   Organization schema. Empty for now, so no HTML changed. Add the official X / LinkedIn profile URLs
   when they exist; this is the main entity signal for Grok and Google's knowledge graph.
3. **Live monitor.** `scripts/live-seo-monitor.py` + weekly `seo-monitor` workflow (see MONITORING.md).
   Tested against a local copy of the site: 53 URLs, 0 failures, warnings only for long titles.
4. **Grok bot brief.** `docs/grok-bot/AGENT.md` (rules, workflow, data sources), `keywords.yml`
   (page-to-query map), `ai-visibility-prompts.yml` (GEO tracking prompts), `MONITORING.md` (access setup).
5. **Repo hygiene.** Removed three tracked `__pycache__/*.pyc` files (already in `.gitignore`).
6. **Stale doc flagged.** `docs/URL-MAP.md` lists planned slugs that differ from the live ones; it now
   says so and points to `sitemap.xml` as the source of truth.

## Findings left for a decision (not changed here)

| # | Finding | Suggested action | Effort |
|---|---|---|---|
| 1 | `/news/2026-10-18/` and `/news/2026-10-19/` cover overlapping weeks (Oct 11 to 18, Oct 12 to 19) and are ~78% identical by word sequence | Keep one and 301 the other to it (or merge), so the two don't compete | Small |
| 2 | Long titles: `/medical-billing-outsourcing-statistics/` (86 chars), `/medical-billing-staffing-cost-by-state/` (78); its description is 201 chars | Trim to about 60 and 155 chars, keeping the year and primary query up front | Small |
| 3 | News titles end in "\| Medical Billing Team", pushing them to 66 to 71 chars | Drop the suffix on news posts | Small |
| 4 | No RSS/Atom feed for `/news/` | Add `/news/feed.xml` from the build and link it in `<head>`; feeds help aggregators, Bing and AI fetchers pick up new digests | Medium |
| 5 | No `sameAs` profiles exist yet | Create or confirm official X and LinkedIn profiles, then fill `same_as` | Owner |
| 6 | No Search Console, GA4 or Bing data reaches any automation | Grant read-only access per MONITORING.md | Owner |
| 7 | `keywords.yml` is unvalidated | Replace with GSC query data after item 6 | After 6 |
| 8 | Content gaps (more denial codes, payment posting, specialty billing pages) | Validate demand, then build one at a time | Medium |
| 9 | Articles are authored by the Organization only | Fine as is. Add a named, real author with credentials only if one exists; never invent one | Owner |
