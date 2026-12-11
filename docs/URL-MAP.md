# URL map (flat, keyword-led slugs; matches the copywriter's internal links)

> **Stale (noted 2026-12-11):** this is the original slug plan. Several live URLs differ (for example `/ar-specialist/`, `/credentialing-services/`, `/offshore-medical-billers/`). `sitemap.xml` and `docs/grok-bot/keywords.yml` are the current source of truth.

Content file = `_build/content/<key>.md` (home = `index.md`). No file = stub (noindex, not in sitemap/llms, no fabricated copy).
Live status per build: `_build/build-status.json`.

| Pillar | Page | URL |
|---|---|---|
| Medical billing staffing | pillar | /medical-billing-staffing/ |
| | Hire remote medical billers | /hire-remote-medical-billers/ |
| | Outsourced medical billers | /outsourced-medical-billers/ |
| | Offshore medical billing | /offshore-medical-billing/ |
| | Behavioral health billing | /behavioral-health-billing/ |
| RCM staffing | pillar | /revenue-cycle-management-staffing/ |
| | Medical coders | /medical-coders/ |
| | A/R specialists | /ar-specialists/ |
| | Reduce A/R days | /reduce-ar-days/ |
| | Denial management | /denial-management/ |
| | Credentialing | /credentialing/ |
| | Eligibility & prior authorization | /eligibility-verification-prior-authorization/ |
| | Virtual medical assistants | /virtual-medical-assistants/ |
| | Medical billing outsourcing | /medical-billing-outsourcing/ |
| HIPAA | pillar | /hipaa-outsourced-medical-billing/ |
| Costs | pillar | /medical-billing-staffing-cost/ |
| Support | | /how-it-works/ /faq/ /checklist/ /about/ /contact/ /privacy/ /terms/ /thank-you/ (always noindex) |
