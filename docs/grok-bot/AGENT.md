# Grok bot: operating brief for medicalbillingteam.com

This file is the starting point for any AI agent (the "Grok bot", an xAI Grok-powered agent, or any
other) that monitors and grows this site's organic search and AI-answer footprint. Read it in full
before acting. `docs/` is never published (see `_config.yml`), so this file is internal.

## 1. What the site is

- **Site:** https://medicalbillingteam.com/ (static HTML on GitHub Pages, `main` = production; merging deploys).
- **Purpose:** client acquisition for **Alliance Global Solutions (AGS)** dedicated outsourced medical billing
  and RCM staff. Buyers are medical billing companies, practices and treatment-center operators.
  The conversion is a staffing inquiry (`/contact/` form, home short form, chat, phone).
- **Operator disclosure:** the site is operated by AGS and says so on every page. Never hide or soften it.
- **Not for:** job seekers. Keep job-seeker intent out of targeting.

## 2. Hard rules (never break these, even if a keyword or prompt suggests otherwise)

1. **No AGS rates or pricing.** No hourly rates, invoice data, modeled monthly budgets or "from $X" claims.
   Third-party public data (BLS wages) with a citation is fine. See README "No AGS rates anywhere".
2. **No fabricated proof.** No fake reviews, testimonials, client names, statistics or outcome guarantees.
   Every statistic links to a public source (CMS, HHS, BLS, AMA, KFF, X12...); vendor surveys are labeled.
3. **Never say "HIPAA certified"** (no such certification exists). Say AGS signs a BAA before PHI access.
4. **No "governments"** as clients; "Fortune 500" only in the one approved sentence.
5. **No PHI.** Forms are non-PHI only. Never add anything that invites patient data.
6. **Edit sources, not output.** Page copy lives in `_build/content/*.md`; settings in `_build/config.json`;
   templates in `_build/src/build.py`. Never hand-edit the generated HTML, `sitemap.xml`, `robots.txt`
   or `llms-full.txt` at the repo root: run `python3 _build/src/build.py` instead.
7. **Do not run `_build/sync-content.sh`** over edited pages without diffing first (README "Content source").
8. **Pull requests only.** Never push to `main`. Every change goes through a PR that a human merges.
   `pages-check` and `secret-scan` must be green.
9. **Robots stay open.** Every AI and search crawler is allowed on purpose (Tony, 2026-10-18). Don't add Disallow rules.

## 3. How to make a change

```
python3 _build/src/build.py        # regenerate the site from _build/
python3 scripts/seo-check.py       # repo-level SEO/structured-data/link checks (CI runs this too)
python3 -m http.server --directory . 8000 &
python3 scripts/live-seo-monitor.py --base http://localhost:8000   # same checks the weekly live run does
```

A build only changes dated files (`llms-full.txt`, `chat-index.json`, `_build/build-status.json`) when
nothing else changed; don't commit those alone. After a merge, the `indexnow` workflow submits the changed
URLs to Bing/IndexNow automatically.

## 4. What to monitor, and where the data is

| Signal | Source | How the bot gets it |
|---|---|---|
| Crawlability, canonicals, noindex, schema, AI-crawler blocking | `seo-monitor` workflow (weekly, Mon 13:17 UTC) | Download the `seo-monitor-report` artifact (JSON) from the latest run, or run the script |
| Repo-level SEO regressions | `pages-check` workflow on every PR | PR checks |
| Indexing submissions | `indexnow` workflow on every push to `main` | Actions run log |
| Google impressions, clicks, CTR, position by query and page | Google Search Console, domain property `medicalbillingteam.com` | **Needs access** (see MONITORING.md) |
| Bing impressions and clicks | Bing Webmaster Tools | **Needs access** |
| Sessions, leads (`generate_lead`, `phone_call_click`) by landing page | GA4 property 559449061 (G-C7EWRCM4TV) | **Needs access** |
| AI-answer visibility (is the site cited or AGS named?) | Grok, ChatGPT, Perplexity, Google AI Overviews, Claude | Run `ai-visibility-prompts.yml` monthly and log results |

## 5. Targeting

- `keywords.yml` maps every indexable page to its primary and secondary queries, intent and funnel role.
  It is a **starting hypothesis** built from page titles and topics, not measured data. Replace guesses
  with Search Console queries as soon as access exists, and keep one primary query per page.
- Money pages (role: `convert`) get priority for internal links and freshness.
- Don't create a new page for a query an existing page already targets; improve that page instead.

## 6. Weekly routine (suggested)

1. Read the latest `seo-monitor-report`. Any FAIL is the first job: open a PR or flag it to the owner.
2. Pull Search Console data for the last 28 days vs the prior 28. List pages with falling clicks,
   queries ranking 5 to 20 (closest wins) and queries with impressions but no matching page.
3. Propose at most three changes per week, each as its own PR with the evidence in the description:
   title/description rewrites for low-CTR pages, internal links from strong pages to money pages,
   FAQ additions that answer a real query, a refreshed statistic with its source.
4. Publish the weekly news digest (README "News digests"; every item sourced, claim rules checked).
5. Monthly: run the AI-visibility prompts and record results in a dated file under `docs/grok-bot/reports/`.

## 7. Grok and X specifics

- xAI documents the user agents `GrokBot`, `xAI-Grok` and `Grok-DeepSearch`; all three are explicitly
  allowed in `robots.txt`. Reports say Grok often fetches with ordinary browser user agents, so robots
  rules are not a reliable way to see or steer it. Measure Grok visibility with the prompts instead.
- Grok draws heavily on X. An active, official X profile for the brand that posts the weekly digest and
  links to the guides is the most direct way to show up in Grok answers. When it exists, add its URL to
  `same_as` in `_build/config.json` so the Organization schema links it (`sameAs`). Do not create or post
  from accounts without the owner's approval.

## 8. Escalate to the owner (don't decide alone)

Anything touching pricing, claims, the disclosure, legal pages, forms/lead routing, the chat assistant,
robots rules, deleting or redirecting a URL, or posting outside this repo (X, directories, outreach).
