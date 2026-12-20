# Notice to every agent and session (Claude, ChatGPT/Codex, Grok/Code Desk, Hermes, people)

**Dated 2026-12-20. A repo reconciliation is underway. Read this before you push, merge or start a branch.**

`main` is production: merging deploys medicalbillingteam.com. Build rules are in [README.md](README.md)
(edit `_build/`, run `python3 _build/src/build.py` and `python3 scripts/seo-check.py`, never hand-edit
generated HTML, robots.txt or the sitemap, no AGS rates, never "HIPAA certified").

## Before you work

1. Start from the AGS Management Drive knowledge base, document **"00 - START HERE"** (link in the private
   repo `boneshq/medicalbillingteam-project`, file `AGENTS.md`). It holds current decisions and task ownership.
2. Record yourself as the one owner of your task under **Task ownership** in "Project status and open decisions"
   before you start. If you can't write to Drive, say so in your PR description and name the owner there.
3. Work on a branch and open a pull request. Do not push to `main`.

## Planned changes (proposed, pending the owner's go-ahead)

| Change | Earliest date | What you should do |
|---|---|---|
| `main` will require a pull request and passing checks (pages-check, secret-scan). Direct pushes will be refused. | after the owner's go-ahead | Stop pushing to `main`. No workflow in this repo pushes to `main`, so CI is unaffected. |
| These branches will be deleted. Every one is already merged or superseded (checked 2026-12-20): `hero-v3`, `legal-pages-2026-10-19`, `mbt-logo-2026-10-19`, `claude/mbt-006-home-lcp`, `codex/seo-growth-2026-11-07`, `codex/ags-pricing-estimator-2026-11-07`, `codex/growth-conversion-2026-11-09`, `codex/preserve-qa-redirect-2026-11-09`, `fix/rates-news-interlinks-2026-12-08`, `ai-recommendations/ags-staffing-guides`, `claude/mbt-006-comparison-on` | not before 2026-12-27 | If you have unpushed work based on one of them, move it to a new branch from current `main` before that date. |
| Lead-intake code consolidates in the private repo `boneshq/medicalbillingteam-project`. | after the owner's go-ahead | Don't start new intake or form-backend work here or anywhere else until it lands. Production intake stays on hold. |
| PR 17 (Grok bot SEO/GEO monitoring) and PR 18 (outside RSS contribution) are being decided. | pending | Don't build on either branch yet. |

## Not changing

The live site, the lead form, the chat widget, the IndexNow and Pages workflows, and open PRs other than
those listed above.

Questions or conflicts: note them in your PR and in the Drive Project status doc; don't work around them.
