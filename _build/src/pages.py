"""Site map (flat, keyword-led slugs; matches the copywriter's internal links).
key = content filename in content/<key>.md (home = index). A page with no content file
is a STUB: noindex, excluded from sitemap.xml/llms.txt, placeholder text only."""

def P(key, path, label, kind, parent, title, description):
    return dict(key=key, path=path, label=label, kind=kind, parent=parent, title=title, description=description)

PAGES = [
  P("index", "/", "Home", "home", None, "Medical Billing Team: Remote Billing & RCM Staffing", "Guides for US practices on medical billing staffing, RCM, HIPAA and costs."),
  # RCM hub + staffing pillar (parents come from frontmatter `pillar` at build time)
  P("medical-billing-company-staffing", "/medical-billing-company-staffing/", "Staff for Billing Companies", "page", None, "Outsourced Staff for Medical Billing Companies | AGS", "Add dedicated billing support capacity for your client accounts with Alliance Global Solutions."),
  P("medical-billing-team-structure", "/medical-billing-team-structure/", "Team Structure", "cluster", None, "Medical Billing Team Structure: Roles, Queues and Handoffs | AGS", "How to structure an outsourced medical billing team: specialist roles, work queues, handoffs and onboarding responsibilities."),
  P("medical-billing-staffing-agency", "/medical-billing-staffing-agency/", "Staffing Agency", "page", None, "Medical Billing Staffing Agency: Compare Your Options", "Compare staffing agencies, billing companies and direct hires, and scope a dedicated remote billing team."),
  P("medical-billing-rfp-template", "/medical-billing-rfp-template/", "RFP & Scorecard", "page", None, "Medical Billing RFP Template & Vendor Scorecard", "A free medical billing RFP template and weighted vendor scorecard for practices and billing companies."),
  P("what-is-revenue-cycle-management", "/what-is-revenue-cycle-management/", "What Is RCM", "pillar", None, "What Is Revenue Cycle Management?", "The revenue cycle explained."),
  P("revenue-cycle-management-staffing", "/revenue-cycle-management-staffing/", "RCM Staffing", "pillar", None, "Revenue Cycle Management Staffing", "RCM staffing: workflow, roles, KPIs and costs."),
  P("medical-billing-technology", "/medical-billing-technology/", "Technology", "pillar", None, "Technology in Medical Billing", "AI, automation and what's changing."),
  P("credentialing-services", "/credentialing-services/", "Credentialing Services", "cluster", None, "Credentialing Services", "Provider credentialing and enrollment services."),
  P("credentialing-specialist", "/credentialing-specialist/", "Credentialing Specialists", "cluster", None, "Credentialing Specialist", "What credentialing specialists do."),
  P("prior-authorization-specialist", "/prior-authorization-specialist/", "Prior Authorization", "cluster", None, "Prior Authorization Specialist", "Prior authorization staffing and outsourcing."),
  P("eligibility-verification-prior-authorization", "/eligibility-verification-prior-authorization/", "Insurance Verification", "cluster", None, "Eligibility Verification", "Front-end workflows and staffing."),
  P("treatment-center-vob", "/treatment-center-vob/", "VOB for Treatment Centers", "cluster", None, "VOB for Treatment Centers", "Verification of benefits for treatment centers."),
  P("hire-remote-medical-coders", "/hire-remote-medical-coders/", "Medical Coding", "cluster", None, "Hiring Remote Medical Coders", "Remote medical coders."),
  P("ar-specialist", "/ar-specialist/", "A/R Specialists", "cluster", None, "AR Specialist", "A/R follow-up role."),
  P("virtual-medical-assistant", "/virtual-medical-assistant/", "Virtual Medical Assistants", "cluster", None, "Virtual Medical Assistants", "Virtual medical assistants."),
  P("virtual-medical-receptionist", "/virtual-medical-receptionist/", "Virtual Medical Receptionists", "cluster", None, "Virtual Medical Receptionist", "Virtual medical receptionists."),
  P("medical-billing-outsourcing", "/medical-billing-outsourcing/", "Medical Billing Outsourcing", "cluster", None, "Medical Billing Outsourcing", "The 3 models compared."),
  P("offshore-medical-billers", "/offshore-medical-billers/", "Offshore Medical Billers", "cluster", None, "Offshore Medical Billers", "Offshore billing staff."),
  P("reduce-ar-days", "/reduce-ar-days/", "Reduce A/R Days", "cluster", None, "How to Reduce AR Days", "A/R workflow."),
  # Denials
  P("denial-management", "/denial-management/", "Denial Management", "pillar", None, "Denial Management", "Denial management workflow and staffing."),
  P("denial-codes", "/denial-codes/", "Denial Codes", "page", None, "Denial Codes Explained: CARC Guides for Billers", "Every denial code guide on this site, plus how to read CARC and RARC codes."),
  P("denial-code-co-16", "/denial-codes/co-16/", "CO-16", "cluster", None, "CO-16 Denial Code", "CO-16: missing or invalid information."),
  P("denial-code-co-22", "/denial-codes/co-22/", "CO-22", "cluster", None, "CO-22 Denial Code", "CO-22: coordination of benefits."),
  P("denial-code-co-29", "/denial-codes/co-29/", "CO-29", "cluster", None, "CO-29 Denial Code", "CO-29: timely filing."),
  P("denial-code-co-97", "/denial-codes/co-97/", "CO-97", "cluster", None, "CO-97 Denial Code", "CO-97: bundled services."),
  P("denial-code-co-197", "/denial-codes/co-197/", "CO-197", "cluster", None, "CO-197 Denial Code", "CO-197: missing precertification or authorization."),
  P("denial-code-co-204", "/denial-codes/co-204/", "CO-204", "cluster", None, "CO-204 Denial Code", "CO-204: service not covered under the benefit plan."),
  # Other pillars
  P("hire-remote-medical-billers", "/hire-remote-medical-billers/", "Billing Staffing", "pillar", None, "Hiring Remote and Offshore Medical Billers", "Remote and offshore medical billers."),
  P("hipaa-outsourced-medical-billing", "/hipaa-outsourced-medical-billing/", "HIPAA Guide", "pillar", None, "HIPAA and Outsourced Medical Billing Staff", "HIPAA for outsourced billing staff."),
  P("medical-billing-staffing-cost", "/medical-billing-staffing-cost/", "Cost Comparison", "pillar", None, "Medical Billing Staffing Cost", "In-house vs outsourced vs remote."),
  # Data resources (MBT-002): sourced datasets presented as tables, charts and a calculator
  P("medical-billing-staffing-cost-by-state", "/medical-billing-staffing-cost-by-state/", "Cost by State", "cluster", None, "Medical Billing Staffing Cost by State", "Fully loaded in-house cost per state vs remote and offshore, with a calculator."),
  P("medical-billing-outsourcing-statistics", "/medical-billing-outsourcing-statistics/", "Outsourcing Statistics", "cluster", None, "Medical Billing Outsourcing Statistics", "Who outsources what, denial rates, staffing and cost, every figure sourced."),
  P("behavioral-health-billing", "/behavioral-health-billing/", "Behavioral Health Billing", "pillar", None, "Behavioral Health Billing", "Behavioral health billing staff."),
  # Vendors (guide + approved vendors model)
  P("approved-vendors", "/approved-vendors/", "Approved Vendors", "directory", None, "Approved Vendors", "Vetted medical billing and RCM staffing vendors."),
  P("featured-vendor-alliance-global-solutions", "/approved-vendors/alliance-global-solutions/", "Alliance Global Solutions", "vendor", None, "Alliance Global Solutions: Featured Vendor", "Featured vendor profile."),
  P("how-we-vet-vendors", "/how-we-vet-vendors/", "How We Vet Vendors", "page", None, "How We Vet Vendors", "Our vendor criteria."),
  # News (weekly digests, published 2026-12-08)
  P("news", "/news/", "News", "page", None, "Medical Billing News: Weekly Digests for Billers", "Weekly sourced digests of medical billing and payer news."),
  P("news-2026-10-18", "/news/2026-10-18/", "Week of Oct 11–18", "cluster", None, "Medical Billing News: Week of Oct 11–18, 2026", "Weekly medical billing news digest."),
  P("news-2026-10-19", "/news/2026-10-19/", "Week of Oct 12–19", "cluster", None, "Medical Billing News: Week of Oct 12–19, 2026", "Weekly medical billing news digest."),
  P("news-2026-10-26", "/news/2026-10-26/", "Week of Oct 19–26", "cluster", None, "Medical Billing News: Week of Oct 19–26, 2026", "Weekly medical billing news digest."),
  P("news-2026-11-02", "/news/2026-11-02/", "Week of Oct 26–Nov 2", "cluster", None, "Medical Billing News: Week of Oct 26–Nov 2, 2026", "Weekly medical billing news digest."),
  P("news-2026-11-09", "/news/2026-11-09/", "Week of Nov 2–9", "cluster", None, "Medical Billing News: Week of Nov 2–9, 2026", "Weekly medical billing news digest."),
  P("news-2026-11-16", "/news/2026-11-16/", "Week of Nov 9–16", "cluster", None, "Medical Billing News: Week of Nov 9–16, 2026", "Weekly medical billing news digest."),
  P("news-2026-11-23", "/news/2026-11-23/", "Week of Nov 16–23", "cluster", None, "Medical Billing News: Week of Nov 16–23, 2026", "Weekly medical billing news digest."),
  P("news-2026-11-30", "/news/2026-11-30/", "Week of Nov 23–30", "cluster", None, "Medical Billing News: Week of Nov 23–30, 2026", "Weekly medical billing news digest."),
  P("news-2026-12-18", "/news/2026-12-18/", "Week of Dec 14–18", "cluster", None, "Medicare Billing News for December 14–18, 2026", "Medicare eligibility, coding, prior authorization and facility reports."),
  # Site
  P("how-it-works", "/how-it-works/", "How It Works", "page", None, "How It Works", "How a remote billing staffing engagement works."),
  P("faq", "/faq/", "FAQ", "page", None, "Medical Billing Staffing FAQ", "Common questions."),
  P("checklist", "/checklist/", "Free Checklist", "page", None, "Medical Billing Health Checklist", "A one-page billing self-audit."),
  P("about", "/about/", "About & Disclosure", "page", None, "About This Site and Disclosure", "Who runs this site."),
  P("contact", "/contact/", "Contact", "form", None, "Free Medical Billing Staffing Assessment", "Request a free staffing assessment."),
  P("privacy", "/privacy/", "Privacy", "legal", None, "Privacy Policy", "Privacy policy."),
  P("terms", "/terms/", "Terms", "legal", None, "Terms of Use", "Terms of use."),
  P("thank-you", "/thank-you/", "Thank You", "utility", None, "Thank You", "We received your request."),
]

# Header nav per POSITIONING-CHANGES.md: (label, key) or (label, [keys]) for a dropdown
NAV = [
  ("Billing Staffing", ["medical-billing-staffing-agency", "medical-billing-company-staffing", "hire-remote-medical-billers", "medical-billing-rfp-template"]),
    ("RCM", ["what-is-revenue-cycle-management", "revenue-cycle-management-staffing"]),
  ("Services", ["credentialing-services", "prior-authorization-specialist", "eligibility-verification-prior-authorization", "treatment-center-vob", "hire-remote-medical-coders", "ar-specialist", "virtual-medical-assistant", "virtual-medical-receptionist"]),
  ("Denials", ["denial-management", "denial-codes", "denial-code-co-16", "denial-code-co-22", "denial-code-co-29", "denial-code-co-97", "denial-code-co-197", "denial-code-co-204"]),
  ("Resources", ["medical-billing-staffing-cost-by-state", "medical-billing-staffing-cost", "medical-billing-team-structure", "medical-billing-rfp-template", "hipaa-outsourced-medical-billing", "medical-billing-outsourcing-statistics", "medical-billing-technology", "news", "faq"]),
  ("About AGS", "featured-vendor-alliance-global-solutions"),
]
