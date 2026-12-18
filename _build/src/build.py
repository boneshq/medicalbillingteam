#!/usr/bin/env python3
"""Static build for medicalbillingteam.com -> writes the site to the REPO ROOT (GitHub Pages: main, /).

  python3 _build/src/build.py                  # preview build: links prefixed with /medicalbillingteam (GitHub Pages project URL)
  BASE_PATH= python3 _build/src/build.py       # custom-domain build (after CNAME cutover): root-relative links

Noindex switch: _build/config.json "indexing_enabled". While false, EVERY page ships
<meta name="robots" content="noindex,nofollow">. Flip to true only after Tony's okay."""
import json, os, re, shutil, html, datetime, pathlib, yaml, email.utils
from pages import PAGES, NAV
from md import convert, front_matter, inline
from icons import ico

B = pathlib.Path(__file__).resolve().parent.parent      # _build/
ROOT = B.parent                                          # repo root = publish dir
CFG = json.loads((B / 'config.json').read_text())
BASE_PATH = os.environ.get('BASE_PATH', CFG['preview_base_path']).rstrip('/')
INDEX = bool(CFG.get('indexing_enabled'))
SITE = CFG['canonical_base'].rstrip('/')
TODAY = datetime.date.today().isoformat()
BYKEY = {p['key']: p for p in PAGES}
E = lambda s: html.escape(str(s or ''), quote=True)
DISC = CFG['disclosure']
AFF = CFG['affiliation']   # final wording: CODE-DESK-V2-SLOTS.md §4 (full / short / referral)
PHONE = CFG.get('phone') or {}
PHONE_ON = bool(PHONE.get('display') and PHONE.get('e164'))   # call CTA (Tony 2026-10-30); empty = no call CTA anywhere
CALL_SNIPPET = (CFG.get('call_tracking') or {}).get('snippet', '')   # CTM DNI snippet, injected before </body>
def call_link(cls='', icon=True, text=None, loc='body'):
    if not PHONE_ON: return ''
    return (f'<a class="{cls}" href="tel:{E(PHONE["e164"])}" data-cta="{loc}">' + (ico('phone-call') if icon else '') +
            f'<span>{E(text or PHONE["display"])}</span></a>')
GALLERY = json.loads((B / 'ags-gallery.json').read_text()) if (B / 'ags-gallery.json').exists() else {}
# Unchanged CSS retains its cache key across content-only releases.
ASSET_V = __import__('hashlib').sha256((B / 'static' / 'styles.css').read_bytes()).hexdigest()[:12]
BAA_Q = 'Does the operator of this site sign a BAA?'  # distinct from the vendor-page FAQ question
BAA_LINE = 'Alliance Global Solutions signs a BAA before any PHI access.'  # approved copy addition (Tony via Alliance Global, 2026-10-18); HIPAA page disclosure only
SPEC_SECTIONS = re.compile(r'^(short form|sticky cta|footer$|form fields|implementation notes|other ways to reach us|get the checklist)', re.I)
FAQ_HEAD = re.compile(r'^(short )?faq$', re.I)
BYLINE_RE = re.compile(r'^\*By the Medical Billing Team editors.*\*\s*$', re.M)
# Build-level copy override (Tony, 2026-10-18 1:31 PM ET): AGS location = "US-based management and admin; staff in the
# Philippines, Colombia and other countries". Applied to content, frontmatter (FAQ/schema), llms.txt and llms-full.txt so a
# content re-sync can't revert it; Alliance Global will fix the source. No office addresses. Build fails if the old wording returns.
COPY_FIXES = [
    ("Its staff are based in the Philippines and Colombia, and", "Its management and admin are US-based, its staff are in the Philippines, Colombia and other countries, and"),
    ("Its staff are based in the Philippines and Colombia.", "Its management and admin are US-based, and its staff are in the Philippines, Colombia and other countries."),
    ("- **Where staff are based:** the Philippines and Colombia", "- **Where staff are based:** US-based management and admin; staff in the Philippines, Colombia and other countries"),
    ("Staff work from the Philippines and Colombia.", "Management and admin are US-based; staff work from the Philippines, Colombia and other countries."),
    ("with dedicated staff in the Philippines and Colombia", "with US-based management and admin and dedicated staff in the Philippines, Colombia and other countries"),
    ("with staff in the Philippines and Colombia", "with US-based management and admin and staff in the Philippines, Colombia and other countries"),
    ("dedicated remote staff, based in the Philippines and Colombia, for roles", "dedicated remote staff, with US-based management and admin and staff in the Philippines, Colombia and other countries, for roles"),
    ("places remote billing and RCM staff from the Philippines.", "places remote billing and RCM staff from the Philippines, Colombia and other countries, with US-based management and admin."),
    ("provides remote staff based in the Philippines.", "provides remote staff based in the Philippines, Colombia and other countries, with US-based management and admin."),
    ("provides remote staff from the Philippines;", "provides remote staff from the Philippines, Colombia and other countries, with US-based management and admin;"),
    ("Alliance Global Solutions staff are based in the Philippines and Colombia;", "Alliance Global Solutions has US-based management and admin and staff in the Philippines, Colombia and other countries;"),
    ("including the Philippines and Colombia", "including the Philippines, Colombia and other countries"),
]
def fix_copy(s):
    for _a, _b in COPY_FIXES: s = s.replace(_a, _b)
    return s
LOC_OLD = re.compile(r'Philippines and Colombia|staff (?:from|based in) the Philippines[.;]')
CLAIM_RE = re.compile(r'\b(25|twenty[- ]five)\s*\+?\s*(-\s*)?(years?|yrs?)\b', re.I)   # no tenure claims anywhere (Tony via AG 2026-10-18)
BANNED = ['subcontractor business associate and signs a BAA with the billing company']  # unconfirmed claim (Tony via CEO 2026-10-18); build fails if it reappears
MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December']
def human(d):
    y, m, dd = str(d).split('-'); return f'{MONTHS[int(m)-1]} {int(dd)}, {y}'

def load(p):
    f = B / 'content' / f"{p['key']}.md"
    p.update(ready=False, body='', sections=[], toc=[], faqs=[], raw='', meta={})
    if not f.exists(): return
    txt = f.read_text()
    for _a, _b in COPY_FIXES: txt = txt.replace(_a, _b)
    for b in BANNED:
        if b in txt: raise SystemExit(f'BLOCKED: unconfirmed claim in {f.name}: {b!r}')
    meta = {}
    if txt.startswith('---\n'):
        end = txt.find('\n---', 4)
        meta = yaml.safe_load(txt[4:end]) or {}
        txt = txt[end + 4:].lstrip('\n')
    p['meta'] = meta
    if str(meta.get('status', '')).lower() == 'stub' or not txt.strip(): return
    p['ready'] = True
    p['draft'] = 'DRAFT' in str(meta.get('status', '')).upper()
    p['slot'] = str(meta.get('copy_status', '')).lower() == 'slot'   # interim copy awaiting the 4 PM drop
    p['vendor'] = meta.get('vendor_slots') or meta.get('vendor') or {}
    p['steps'] = (p['vendor'].get('steps') if p['vendor'] else None) or meta.get('steps') or []
    p['images'] = meta.get('images') or []
    p['tech'] = meta.get('tech_section') or {}
    p['jsonld_extra'] = meta.get('jsonld') or ''
    p['gated'] = bool(meta.get('gated'))
    p['robots_fm'] = str(meta.get('robots') or '')
    p['date_published'] = str(meta.get('date_published') or '')
    p['date_modified'] = str(meta.get('date_modified') or p['date_published'])
    p['author'] = str(meta.get('author') or '')
    p['reviewer'] = str(meta.get('reviewer') or '').strip()
    if meta.get('pillar'):
        pk = [x['key'] for x in PAGES if x['path'] == meta['pillar']]
        if pk and pk[0] != p['key']: p['parent'] = pk[0]
    # AG consistency fixes (2026-10-18): top-level hubs, no pillar parent in breadcrumb or nav highlight
    if p['key'] in ('medical-billing-technology', 'approved-vendors'): p['parent'] = None
    if p['key'] == 'medical-billing-technology': p['label'] = 'Medical Billing Technology'
    if meta.get('title'): p['title'] = meta['title']
    if meta.get('meta_description'): p['description'] = meta['meta_description']
    p['faqs'] = [(x['q'], x['a']) for x in (meta.get('faq') or []) if x.get('q') and x.get('a')]
    p['schema_types'] = meta.get('schema_type') or []
    # Approved copy addition (Tony via Alliance Global, 2026-10-18): BAA Q&A, visible + FAQPage JSON-LD, identical wording.
    if p['key'] in ('hipaa-outsourced-medical-billing', 'faq') and not any(q == BAA_Q for q, _ in p['faqs']):
        at = next((i + 1 for i, (q, _) in enumerate(p['faqs']) if 'BAA' in q or 'business associate agreement' in q), len(p['faqs']))
        p['faqs'].insert(at, (BAA_Q, BAA_LINE))
        if p['key'] == 'faq':   # /faq/ renders its body questions; insert the same Q&A after the BAA question
            txt = re.sub(r'(^###\s+Will the staffing provider sign a business associate agreement\?.*?)(?=^###\s)', lambda m: m.group(1) + f'### {BAA_Q}\n\n{BAA_LINE}\n\n', txt, count=1, flags=re.M | re.S)
    txt = re.sub(r'^>\s*\*\*DRAFT FOR LEGAL REVIEW\.\*\*.*$', '', txt, flags=re.M)   # template renders the draft banner
    m = re.search(r'^#\s+(.+)$', txt, re.M)
    if m: p['h1'] = m.group(1).strip(); txt = txt[:m.start()] + txt[m.end():]
    p['has_byline'] = bool(BYLINE_RE.search(txt))
    txt = BYLINE_RE.sub('', txt)                                             # template renders the byline from frontmatter
    txt = re.sub(r'^\*Disclosure:.*\*\s*$', '', txt, flags=re.M)          # footer carries it
    txt = re.sub(r'\n-{3,}\s*\n\*Affiliation disclosure:.*?\*\s*$', '\n', txt, flags=re.S)   # trailing short disclosure: footer carries it (#35)
    txt = re.sub(r'^\*Affiliation disclosure:.*\*\s*$', '', txt, flags=re.M)
    # component markers (survive comment stripping)
    txt = re.sub(r'<!--\s*IMAGE SLOT ([\w-]+).*?-->', r'<!--IMG:\1-->', txt, flags=re.S)
    txt = re.sub(r'<!--\s*VENDOR CARD.*?-->', '<!--VCARD-->', txt, flags=re.S)
    txt = re.sub(r'<!--\s*VENDOR TEASER.*?-->', '<!--VTEASER-->', txt, flags=re.S)
    txt = re.sub(r'<!--\s*LATEST-UPDATES.*?-->', '<!--UPDATES-->', txt, flags=re.S)
    txt = re.sub(r'<!--\s*HOME TEASER.*?-->', '<!--TEASER-->', txt, flags=re.S)
    txt = re.sub(r'<!--(?!(?:IMG:[\w-]+|VCARD|VTEASER|UPDATES|TEASER|STATE-TABLE|STATE-ROLES|STATE-CALC|OUTSOURCING-ESTIMATOR)-->).*?-->', '', txt, flags=re.S)   # build notes
    if p['tech']:   # #38: Technology section renders from frontmatter; body duplicate replaced by the component marker
        txt, n = re.subn(r'^## Technology\s*\n.*?(?=^## |\Z)', '<!--TECH-->\n\n', txt, count=1, flags=re.M | re.S)
        if not n: txt = re.sub(r'(^## Related guides)', '<!--TECH-->\n\n\\1', txt, count=1, flags=re.M)
    if p['key'] == 'medical-billing-technology':   # #39: latest updates come from _build/data/tech-updates.yml
        txt = re.sub(r'<!--UPDATES-->\s*(?:^- .*\n?)+', '<!--UPDATES-->\n\n', txt, flags=re.M)
    parts = re.split(r'^(?=##\s)', txt, flags=re.M)
    keep = []
    p['faq_head'] = None; p['faq_tail'] = ''
    for part in parts:
        hm = re.match(r'##\s+(.+)', part)
        if hm and (SPEC_SECTIONS.match(hm.group(1).strip()) or hm.group(1).strip() in CFG.get('hold_sections', {})): continue
        if hm and FAQ_HEAD.match(hm.group(1).strip()) and p['faqs'] and p['key'] != 'faq':
            # visible FAQ is rendered from frontmatter (single source); keep any non-Q&A tail lines
            rest = part[hm.end():]
            for q, a in p['faqs']:
                rest = re.sub(r'^###\s+' + re.escape(q) + r'\s*\n+' + re.escape(a) + r'\s*\n?', '', rest, flags=re.M)
            leftover = re.sub(r'^###\s+.*$', '', rest, flags=re.M)
            p['faq_head'] = hm.group(1).strip(); p['faq_tail'] = re.sub(r'\n-{3,}\s*$', '', leftover.strip())
            keep.append('<!--FAQ-->\n')
            continue
        keep.append(part)
    p['intro'] = keep[0] if keep and not keep[0].lstrip().startswith('##') else ''
    p['sections'] = [s for s in keep if s.lstrip().startswith('##') or s.startswith('<!--FAQ-->')]
    clean = '\n'.join(keep).strip()
    clean = re.sub(r'\n-{3,}\s*$', '', clean)
    p['raw'] = clean.replace('<!--FAQ-->', '').strip()
    p['body'], p['toc'] = convert(clean)
    if p['faq_head']:
        p['toc'].append((re.sub(r'[^a-z0-9]+', '-', p['faq_head'].lower()).strip('-'), p['faq_head']))

for p in PAGES:
    load(p)
    if p['kind'] in ('utility',): p['ready'] = True
    if p['key'] in CFG.get('held_pages', []): p['ready'] = False; p['held'] = True   # not published (go-live quality rule)
    if '<!--TECH-->' in p.get('body', ''):
        ids = [i for i, _ in p['toc']]
        at = ids.index('related-guides') if 'related-guides' in ids else len(p['toc'])
        p['toc'].insert(at, ('technology', 'Technology'))
    p['indexable'] = p['ready'] and p['kind'] != 'utility' and not p.get('draft') and not p.get('slot') and 'noindex' not in p.get('robots_fm', '')

# CODE-DESK #39: Technology "Latest updates" feed (append-only data file; only status: approved renders, newest first)
_uf = B / 'data' / 'tech-updates.yml'
UPDATES = sorted([x for x in (yaml.safe_load(_uf.read_text()) if _uf.exists() else []) or [] if str(x.get('status')) == 'approved'],
                 key=lambda x: str(x['date']), reverse=True)
for _x in UPDATES:
    for _k in ('date', 'headline', 'source_name', 'source_url'):
        if not _x.get(_k): raise SystemExit(f'tech-updates.yml: approved item missing {_k}: {_x}')
_hub = BYKEY['medical-billing-technology']
if UPDATES and str(UPDATES[0]['date']) > _hub.get('date_modified', ''): _hub['date_modified'] = str(UPDATES[0]['date'])   # bump on publish

def url(p): return SITE + p['path']

# ---------------- partials ----------------
def ga():
    gid = (CFG.get('ga4_measurement_id') or '').strip()
    if not re.fullmatch(r'G-[A-Z0-9]{4,}', gid) or 'XXXX' in gid: return ''   # renders nothing until Tony's measurement ID is set
    return ('<script>window.dataLayer=window.dataLayer||[];'
            'window.mbtAnalyticsEnabled=/^(www\\.)?medicalbillingteam\\.com$/.test(location.hostname)&&new URLSearchParams(location.search).get("mbt_test")!=="1";'
            'function gtag(){if(window.mbtAnalyticsEnabled)dataLayer.push(arguments)}'
            'if(window.mbtAnalyticsEnabled){gtag("js",new Date());'
            f'gtag("config","{gid}");(function(){{var d=0;function l(){{if(d)return;d=1;var s=document.createElement("script");s.async=1;'
            f's.src="https://www.googletagmanager.com/gtag/js?id={gid}";document.head.appendChild(s)}}'
            '["pointerdown","keydown","scroll","touchstart","focusin"].forEach(function(e){addEventListener(e,l,{once:1,passive:1})});'
            'addEventListener("load",function(){if(window.requestIdleCallback)requestIdleCallback(l,{timeout:4000});else setTimeout(l,4000)})})()}</script>')

# Home and featured-vendor FAQs must be different (each has its own FAQPage); fail the build on any shared question.
_norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()
for _v in [x for x in PAGES if x['kind'] == 'vendor']:
    _dup = {_norm(q) for q, _ in BYKEY['index']['faqs']} & {_norm(q) for q, _ in _v['faqs']}
    if _dup: raise SystemExit(f'DUPLICATE FAQ between home and {_v["path"]}: {sorted(_dup)}')


import hashlib as _hl
def _av(name):   # short content hash for cache-busting static brand assets
    return _hl.sha256((B / 'static' / name).read_bytes()).hexdigest()[:8]
AGS_ID = 'https://www.allianceglobalsolutions.com/#organization'
def jsonld(p):
    org = {"@type": "Organization", "@id": SITE + "/#org", "name": CFG['site_name'], "url": SITE + "/",
           "logo": {"@type": "ImageObject", "url": SITE + "/icon-512.png?v=" + _av("icon-512.png"), "width": 512, "height": 512}, "description": DISC,
           "parentOrganization": {"@type": "Organization", "@id": AGS_ID, "name": "Alliance Global Solutions", "url": "https://www.allianceglobalsolutions.com/"}}
    if PHONE_ON:
        org["telephone"] = PHONE["e164"]
        org["contactPoint"] = [{"@type": "ContactPoint", "telephone": PHONE["e164"], "contactType": "sales", "areaServed": "US", "availableLanguage": "en"}]
    site = {"@type": "WebSite", "@id": SITE + "/#website", "name": CFG['site_name'], "url": SITE + "/",
            "publisher": {"@id": SITE + "/#org"}, "inLanguage": "en-US"}
    g = [org, site]
    if p['key'] != 'index':
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"}]
        if p['parent']:
            crumbs.append({"@type": "ListItem", "position": 2, "name": BYKEY[p['parent']]['label'], "item": url(BYKEY[p['parent']])})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": p['label'], "item": url(p)})
        g.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    if p['ready'] and (p['kind'] in ('pillar', 'cluster') or 'Article' in p.get('schema_types', [])):
        g.append({"@type": "Article", "headline": p.get('h1', p['title'])[:110], "description": p['description'],
                  "mainEntityOfPage": url(p), "url": url(p), "inLanguage": "en-US",
                  "datePublished": p.get('date_published') or None, "dateModified": p.get('date_modified') or None,
                  "author": {"@id": SITE + "/#org"}, "publisher": {"@id": SITE + "/#org"}})
    st = [t for t in p.get('schema_types', []) if t in ('AboutPage', 'ContactPage', 'WebPage', 'CollectionPage', 'ProfilePage')]
    if st or p['kind'] in ('page', 'form', 'legal', 'directory', 'vendor'):
        g.append({"@type": st[0] if st else 'WebPage', "name": p['title'], "url": url(p), "description": p['description'],
                  "isPartOf": {"@id": SITE + "/#website"}, "about": {"@id": SITE + "/#org"}})
    if p['kind'] == 'vendor' and p['vendor']:
        g[-1]["mainEntity"] = {"@id": AGS_ID}
    if p['kind'] == 'directory':
        g[-1]["mainEntity"] = {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": v['vendor']['name'], "url": url(v)}
                               for i, v in enumerate(x for x in PAGES if x['kind'] == 'vendor' and x['vendor'])]}
    if 'HowTo' in p.get('schema_types', []):
        steps = [(m.group(1), m.group(2)) for m in re.finditer(r'^##\s+Step\s+(\d+):\s*(.+)$', p['raw'], re.M)]
        if steps:
            g.append({"@type": "HowTo", "name": p.get('h1', p['title']), "step": [{"@type": "HowToStep", "position": int(n), "name": t} for n, t in steps]})
    if p['faqs'] and p['key'] != 'thank-you':   # FAQPage only mirrors the visible FAQ (rendered from the same frontmatter list)
        g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q,
                  "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p['faqs']]})
    g = [{k: v for k, v in x.items() if v is not None} for x in g]
    out = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False) + '</script>'
    for blk in [x for x in str(p.get('jsonld_extra') or '').splitlines() if x.strip()]:   # #36: Organization + Service from frontmatter
        if re.search(r'aggregateRating|"review"', blk): raise SystemExit(f'ratings/reviews not allowed in schema: {p["path"]}')
        out += '<script type="application/ld+json">' + json.dumps(json.loads(blk), ensure_ascii=False) + '</script>'
    return out

# RSS feed for /news/ (finding 4 of the SEO/GEO audit in PR #17): the published weekly digests, newest week first.
# Every date in it comes from frontmatter, so a rebuild with no new digest leaves news/feed.xml byte-identical.
NEWS = sorted([x for x in PAGES if x['key'].startswith('news-') and x['indexable'] and not x.get('held')], key=lambda x: x['key'], reverse=True)
FEED_PATH = '/news/feed.xml'
FEED_LINK = f'<link rel="alternate" type="application/rss+xml" title="{E(CFG["site_name"])} news digests" href="{FEED_PATH}">\n' if NEWS else ''
FEED_PAGES = {'news'} | {x['key'] for x in NEWS}

def head(p):
    robots = 'index, follow, max-image-preview:large' if (INDEX and p['indexable'] and not p.get('force_noindex')) else 'noindex, nofollow'
    title = p['title']
    og = SITE + '/og-default.jpg'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(p['description'])}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url(p)}">
{FEED_LINK if p['key'] in FEED_PAGES else ''}<meta property="og:type" content="{'website' if p['key']=='index' else 'article'}">
<meta property="og:site_name" content="{E(CFG['site_name'])}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(p['description'])}">
<meta property="og:url" content="{url(p)}">
<meta property="og:image" content="{og}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(p['description'])}">
<meta name="twitter:image" content="{og}">
<meta name="twitter:image:alt" content="{E(CFG['site_name'])}: remote billing and RCM staffing, explained for US practices">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{E(CFG['site_name'])}: remote billing and RCM staffing, explained for US practices">
<meta name="theme-color" content="#0f2340">
<link rel="icon" href="/favicon.svg?v={_av('favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="/favicon.ico?v={_av('favicon.ico')}" sizes="any">
<link rel="icon" href="/favicon-32.png?v={_av('favicon-32.png')}" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon-180.png?v={_av('apple-touch-icon-180.png')}" sizes="180x180">
<link rel="manifest" href="/site.webmanifest?v={_av('site.webmanifest')}">
<link rel="preload" href="/fraunces-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/hankengrotesk-latin.woff2" as="font" type="font/woff2" crossorigin>
{p.get('preload_img', '')}<link rel="stylesheet" href="/styles.css?v={ASSET_V}">
{jsonld(p)}
{ga()}
</head>'''

NAV_LBL = {'what-is-revenue-cycle-management': 'What is RCM', 'revenue-cycle-management-staffing': 'RCM Staffing',
  'credentialing-services': 'Credentialing', 'prior-authorization-specialist': 'Prior Authorization',
  'eligibility-verification-prior-authorization': 'Insurance Verification', 'treatment-center-vob': 'VOB for Treatment Centers',
  'hire-remote-medical-coders': 'Coding', 'ar-specialist': 'A/R', 'virtual-medical-assistant': 'Virtual Assistants',
  'virtual-medical-receptionist': 'Virtual Receptionists', 'denial-management': 'Denial Management', 'denial-codes': 'All denial codes',
  **{f'denial-code-co-{n}': f'CO-{n}' for n in (16, 22, 29, 97, 197, 204)}}

def nav(cur):
    def on(k): return cur == k or BYKEY[cur]['parent'] == k
    def a(lbl, k):
        return f'<li><a href="{BYKEY[k]["path"]}"{" aria-current=\"page\"" if on(k) else ""}>{E(lbl)}</a></li>'
    def item(lbl, v):
        if isinstance(v, str): return a(lbl, v) if BYKEY[v]['ready'] else ''
        sub = ''.join(a(NAV_LBL.get(k, BYKEY[k]['label']), k) for k in v if BYKEY[k]['ready'])
        act = ' class="on"' if any(on(k) for k in v) else ''
        return f'<li class="dd"><details><summary{act}>{E(lbl)}{ico("chevron-down", "ic chev")}</summary><ul class="dd-menu">{sub}</ul></details></li>'
    items = ''.join(item(l, v) for l, v in NAV)
    bar = '' if INDEX else '<div class="staging-bar">Preview build: not indexed.</div>'
    return f'''<body class="pg-{cur}">{bar}<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap hdr">
<a class="brand" href="/"><img class="brand-logo" src="/mbt-logo-horizontal.svg?v={_av('mbt-logo-horizontal.svg')}" alt="Medical Billing Team" width="457" height="88"></a>
<nav class="nav-desk" aria-label="Main"><ul class="nav">{items}</ul></nav>
{call_link("btn btn-sm btn-ghost hdr-call", loc="header")}<a class="btn btn-sm hdr-cta" href="/contact/">Get a quote</a>
<details class="menu"><summary aria-label="Open menu"><span class="burger" aria-hidden="true"></span>Menu</summary><nav aria-label="Mobile"><ul class="nav">{items}{("<li>" + call_link("m-call", loc="menu", text="Call " + PHONE["display"]) + "</li>") if PHONE_ON else ""}<li><a class="m-cta" href="/contact/">Get a quote</a></li></ul></nav></details>
</div></header>'''

F = CFG['form']
def sel(name, label, opts, required=True):
    o = ''.join(f'<option>{E(x)}</option>' for x in opts)
    return f'<label><span>{E(label)}{"" if required else " <i>(optional)</i>"}</span><select name="{name}"{" required" if required else ""}><option value="">Select…</option>{o}</select></label>'
def inp(name, label, typ='text', required=True, ac='', hint='', maxl=150):
    h = f'<small>{E(hint)}</small>' if hint else ''
    return f'<label><span>{E(label)}{"" if required else " <i>(optional)</i>"}</span><input name="{name}" type="{typ}"{" required" if required else ""} maxlength="{maxl}"{f" autocomplete={chr(34)}{ac}{chr(34)}" if ac else ""}>{h}</label>'

def tcpa_links():
    l = [f'<a href="{BYKEY[k]["path"]}">{n}</a>' for k, n in (('privacy', 'Privacy Policy'), ('terms', 'Terms')) if BYKEY[k]['ready']]
    return f' See our {" and ".join(l)}.' if l else ''

FORM_ON = bool(CFG['form_backend'].get('apps_script_url'))   # flips to live automatically once apps_script_url is set
CMP_ON = FORM_ON and bool(CFG['form_backend'].get('comparison_form'))   # cost-by-state "Email me this comparison" (needs form_id=comparison on the backend)

def form(form_id):
    full = form_id == 'full'
    cmp = form_id == 'comparison'   # calculator capture (MBT-005): no phone field, practice optional; the calculator choices travel in source_page
    name = inp('name', 'Your name', ac='name', maxl=100)
    practice = inp('practice_name', 'Practice or company name', ac='organization')
    provs = sel('num_providers', 'Number of providers', F['providers'])
    email = inp('work_email', 'Work email', 'email', ac='email', hint='Please use your practice or company email.')
    phone = inp('phone', 'Phone', 'tel', required=False, ac='tel', hint="Only if you'd like a call or text.", maxl=30)
    if full:   # contact.md field order 1-10
        top = [name, sel('role', 'Your role', F['roles']), practice, sel('specialty', 'Specialty', F['specialties']), provs,
               sel('monthly_collections', 'Monthly collections range', F['collections']), sel('billing_setup', 'Current billing setup', F['setups'])]
        boxes = ''.join(f'<label class="chip"><input type="checkbox" name="help_areas" value="{E(x)}"> {E(x)}</label>' for x in F['help_areas'])
        mid = f'<fieldset class="chips"><legend>Where do you need help? <i>(optional)</i></legend>{boxes}</fieldset>'
        bottom = [email, phone]
    elif cmp:  # name, work email, role, optional practice; no phone, so no TCPA checkbox
        top = [name, email, sel('role', 'Your role', F['roles']), inp('practice_name', 'Practice or company name', required=False, ac='organization')]
        mid, bottom = '', []
    else:      # index.md hero order: name, work email, practice, providers, phone
        top = [name, email, practice, provs, phone] if form_id == 'hero' else [name, practice, provs, email, phone]
        mid, bottom = '', []
    tcpa = '' if cmp else (f'<label class="check tcpa" hidden><input type="checkbox" name="tcpa_consent" value="yes"> '
                           f'<span>{E(CFG["tcpa_text"])}{tcpa_links()}</span></label>')
    grid2 = ' grid-2' if full or cmp else ''
    fields = f'<div class="grid{grid2}">{"".join(top)}</div>{mid}' + (f'<div class="grid{grid2}">{"".join(bottom)}</div>' if bottom else '')
    btn = 'Send me the checklist' if form_id == 'checklist' else 'Email me this comparison' if cmp else 'Request my staffing quote'
    above = f'<p class="phi" role="note"><strong>Do not include any patient information.</strong> {E(CFG["phi_notice"].split(". ",1)[1])}</p>'
    if full: above += f'<p class="fine">{E(CFG["email_notice"])}</p><p class="fine"><strong>Reminder: do not include any patient information.</strong></p>'
    if form_id == 'checklist': above += '<p class="fine">We\'ll email you the checklist and occasional guides about billing staffing. Unsubscribe any time.</p>'
    if cmp: above += ('<p class="fine">We\'ll email you this comparison, with its figures and sources, within one business day. There is no phone field, so nobody calls unless you ask.</p>'
                      f'<p class="fine">{E(CFG["email_notice"])}</p>')
    above += f'<p class="referral" role="note">{ico("handshake")}<span>{E(AFF["referral"])}</span></p>'   # slots §4: directly above submit
    above += f'<p class="fine legal">By submitting, you agree to our <a href="{BYKEY["terms"]["path"]}">Terms of Use</a> and <a href="{BYKEY["privacy"]["path"]}">Privacy Policy</a>.</p>'   # 2026-10-19 legal pages
    off = '' if FORM_ON else ('<p class="form-off" role="status"><strong>Online requests are temporarily unavailable.</strong> '
                              'Please try again shortly. Nothing you type here is sent or stored.</p>')
    under = ''
    if form_id == 'hero': under = '<p class="fine em-note">We\'ll email you within one business day. You can unsubscribe from our emails at any time.</p>'
    if form_id != 'footer':   # #35: short disclosure under forms (the footer form sits directly above the footer disclosure)
        under += f'<p class="fine affil">{inline(AFF["short"])}</p>'
    return f'''<form class="lead-form lead-{form_id}{'' if FORM_ON else ' is-off'}" id="{'assessment' if form_id=='hero' else 'form-'+form_id}" method="post" action="#" novalidate
 data-tcpa-version="{E(CFG['tcpa_version'])}" data-thanks="{'#unlocked' if form_id == 'checklist' else '#comparison-sent' if cmp else '/thank-you/'}">
<input type="hidden" name="form_id" value="{form_id}">
<div class="hp" aria-hidden="true"><label>Leave this empty<input name="company_website" tabindex="-1" autocomplete="off"></label></div>
{fields}{tcpa}
{above}{off}
<button class="btn btn-cta" type="submit"{'' if FORM_ON else ' disabled aria-disabled="true"'}>{btn}{ico('arrow-right')}</button>
<p class="form-msg" role="status" aria-live="polite"></p>
{under}
</form>'''

def ags_block(p):
    links = []
    if not links: return ''
    li = ''.join(f'<li><a href="{E(u)}" rel="noopener">{E(t)}</a></li>' for t, u in links)
    return f'<aside class="related-ext"><h2>About the staffing provider behind this site</h2><p>{E(CFG["ags_intro"])}</p><ul>{li}</ul></aside>'

FOOT = [('Guides', [('what-is-revenue-cycle-management', 'RCM'), ('hipaa-outsourced-medical-billing', 'HIPAA'), ('medical-billing-staffing-cost', 'Costs'),
                     ('medical-billing-staffing-cost-by-state', 'Cost by state'), ('medical-billing-outsourcing-statistics', 'Outsourcing statistics'),
                     ('medical-billing-technology', 'Technology'), ('news', 'News digests'), ('denial-management', 'Denial Management'), ('denial-codes', 'Denial codes')]),
        ('Services', [('credentialing-services', 'Credentialing'), ('prior-authorization-specialist', 'Prior Auth'), ('treatment-center-vob', 'VOB'),
                      ('hire-remote-medical-coders', 'Coding'), ('ar-specialist', 'A/R'), ('virtual-medical-assistant', 'Virtual Assistants')]),
        ('Work with AGS', [('medical-billing-company-staffing', 'Staff for billing companies'), ('medical-billing-staffing-agency', 'Staffing agency guide'), ('medical-billing-rfp-template', 'RFP & vendor scorecard'), ('approved-vendors', 'Approved vendors'), ('how-we-vet-vendors', 'How we vet vendors'),
                     ('featured-vendor-alliance-global-solutions', 'Alliance Global Solutions profile')]),
        ('Site', [('about', 'About & disclosure'), ('how-it-works', 'How it works'), ('faq', 'FAQ'), ('contact', 'Contact'), ('privacy', 'Privacy'), ('terms', 'Terms')])]

# ---------------- AI chat assistant (Tony 2:26 PM ET via CEO) ----------------
# /chat.js is built from _build/chat/chat.src.js + config; the inline loader injects it only after load + delay + idle.
import hashlib
CHAT = CFG.get('chat', {})
_CHAT_JS = None
def chat_bundle():
    global _CHAT_JS
    if _CHAT_JS is None:
        cfg = {'endpoint': CHAT.get('endpoint', ''), 'ai': CHAT.get('ai_disclosure', ''), 'aff': inline(AFF['short']), 'phi': CFG['phi_notice'],
               'tcpa': CFG['tcpa_text'], 'tcpaV': CFG['tcpa_version'], 'email': CFG['email_notice'], 'ref': AFF['referral'],
               'legal': f'<a href="{BYKEY["terms"]["path"]}" target="_blank">Terms of Use</a> and <a href="{BYKEY["privacy"]["path"]}" target="_blank">Privacy Policy</a>'}
        _CHAT_JS = (B / 'chat' / 'chat.src.js').read_text().replace('__MBT_CHAT_CFG__', json.dumps(cfg, ensure_ascii=False))
    return _CHAT_JS
def chat_loader():
    if not CHAT.get('endpoint'): return ''
    v = hashlib.sha256(chat_bundle().encode()).hexdigest()[:10]
    on = 'true' if CHAT.get('enabled') else 'false'
    flag = re.sub(r'[^a-z_]', '', CHAT.get('flag_param', 'mbt_chat'))
    return ('<script>(function(){var on=' + on + ',f="mbt_chat_flag";try{if(/[?&]' + flag + '=1\\b/.test(location.search))sessionStorage.setItem(f,"1");'
            'if(/[?&]' + flag + '=0\\b/.test(location.search))sessionStorage.removeItem(f);if(!on&&!sessionStorage.getItem(f))return}catch(e){if(!on)return}'
            'var d=0;function l(){if(d)return;d=1;var s=document.createElement("script");s.src="/chat.js?v=' + v + '";s.async=1;document.body.appendChild(s)}'
            'function t(){setTimeout(function(){(window.requestIdleCallback||setTimeout)(l,{timeout:2000})},' + str(int(CHAT.get('delay_ms', 8000))) + ')}'
            'document.readyState=="complete"?t():addEventListener("load",t)})()</script>')

def chat_index(txt):
    """Retrieval chunks for mbt-chat from llms-full.txt: one chunk per H2 section (split to ~1400 chars), link URLs and prices removed."""
    out = []
    parts = re.split(r'^Source: (https://medicalbillingteam\.com/\S*)\s*$', txt, flags=re.M)
    for i in range(1, len(parts), 2):
        u, body = parts[i], parts[i + 1]
        body = re.sub(r'\n---\s*$', '', body.strip())
        h1 = (re.search(r'^# (.+)$', body, re.M) or [None, u])[1].strip()
        secs = re.split(r'^#{2,3} (.+)$', body, flags=re.M)
        blocks = [(h1, secs[0])] + [(h1 + ' > ' + secs[j].strip(), secs[j + 1]) for j in range(1, len(secs), 2)]
        for t, x in blocks:
            x = re.sub(r'^# .+$', '', x, flags=re.M)
            x = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', x)
            x = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', x)
            x = re.sub(r'(?:US)?\$\s?[\d,.]+(?:\s?[kKmM]\b)?(?:\s?(?:-|–|to)\s?\$?[\d,.]+(?:\s?[kKmM]\b)?)?(?:\s?(?:/|per)\s?(?:hour|hr|month|year|yr|FTE))?', '[price omitted]', x)
            x = re.sub(r'[ \t]+', ' ', re.sub(r'\n{2,}', '\n', x)).strip()
            if len(x) < 40: continue
            paras, cur = x.split('\n'), ''
            for para in paras:
                if len(cur) + len(para) > 1400 and cur: out.append({'u': u, 't': t, 'x': cur.strip()}); cur = ''
                cur += para + '\n'
            if cur.strip(): out.append({'u': u, 't': t, 'x': cur.strip()[:2400]})
    return out

def footer(p):
    cols = ''.join(f'<div><h2 class="fh">{E(h)}</h2><ul>' + ''.join(f'<li><a href="{BYKEY[k]["path"]}">{E(l)}</a></li>' for k, l in ks if BYKEY[k]['ready']) + '</ul></div>' for h, ks in FOOT)
    band = '' if p['key'] in ('contact', 'thank-you') else f'''<section class="cta-band" id="footer-cta"><div class="wrap cta-grid">
<div><h2>Build your AGS billing team</h2><p>Tell us about the work you need to outsource. Start with a free staffing assessment and a scoped quote. No patient info needed.</p>{('<p class="cta-call">Prefer to talk? Call ' + call_link('call-inline', icon=False, loc='footer-band') + ((' <span class="hrs">' + E(PHONE.get('hours')) + '</span>') if PHONE.get('hours') else '') + '</p>') if PHONE_ON else ''}</div>
{form("footer")}</div></section>'''
    sticky = '' if p['key'] in ('contact', 'thank-you') else f'''<div class="sticky-cta" hidden><span class="s-m">Free billing staffing assessment</span><span class="s-d">Short on billing staff? Get a free, no-obligation staffing assessment. No patient info needed.</span>
{call_link('btn btn-sm s-call', text='Call', loc='sticky')}<a class="btn btn-sm" href="{'#assessment' if p['key']=='index' else '/contact/'}">Get my free assessment</a><button class="x" type="button" aria-label="Dismiss">×</button></div>'''
    return f'''{band}
<footer class="site-footer"><div class="wrap">
<div class="fcols">{cols}</div>
<p class="disclosure" id="{'site-disclosure' if p['key'] in ('approved-vendors', 'how-we-vet-vendors') else 'disclosure'}"><strong>Affiliation disclosure:</strong> {inline(AFF['short'])}</p>
<p class="fine">Please do not submit patient information through this site. Content is general information, not legal, compliance or financial advice. © {datetime.date.today().year} {E(CFG['site_name'])}</p>
</div></footer>{sticky}
<script>document.addEventListener('click',function(e){{document.querySelectorAll('.nav-desk details[open]').forEach(function(d){{if(!d.contains(e.target))d.removeAttribute('open')}})}})</script>
<script>document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[href^="tel:"]');if(a&&window.gtag){{try{{gtag('event','phone_call_click',{{cta_location:a.getAttribute('data-cta')||'body',link_url:a.getAttribute('href'),page_path:location.pathname}})}}catch(x){{}}}}}})</script>
{chat_loader()}<script src="/form-config.js" defer></script><script src="/form.js?v={_av('form.js')}" defer></script>{CALL_SNIPPET}</body></html>'''

def stub(p):
    return f"""<div class="placeholder"><p><strong>Copy pending.</strong> This guide is being written. Until it is published, this page is a stub
(noindex, not in the sitemap or llms.txt).</p><p>Topic: {E(p['description'])}</p></div>"""

def crumbs(p):
    parts = ['<a href="/">Home</a>']
    if p['parent']: parts.append(f'<a href="{BYKEY[p["parent"]]["path"]}">{E(BYKEY[p["parent"]]["label"])}</a>')
    parts.append(f'<span aria-current="page">{E(p["label"])}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ' <span class="sep" aria-hidden="true">/</span> '.join(parts) + '</nav>'

PAGE_ICON = {'revenue-cycle-management-staffing': 'network', 'denial-management': 'file-x-2', 'reduce-ar-days': 'hourglass',
  'eligibility-verification-prior-authorization': 'calendar-check', 'hire-remote-medical-coders': 'file-search', 'ar-specialist': 'receipt-text',
  'credentialing-specialist': 'badge-check', 'prior-authorization-specialist': 'clipboard-check', 'hire-remote-medical-billers': 'users-round',
  'medical-billing-outsourcing': 'layers', 'offshore-medical-billers': 'headset', 'virtual-medical-assistant': 'monitor-check',
  'hipaa-outsourced-medical-billing': 'shield-check', 'medical-billing-staffing-cost': 'calculator', 'behavioral-health-billing': 'brain',
  'how-it-works': 'list-checks', 'faq': 'circle-help', 'checklist': 'clipboard-check', 'about': 'book-open-check', 'contact': 'messages-square'}

def children(p):
    kids = [c for c in PAGES if c['parent'] == p['key']]
    if not kids: return ''
    cards = ''.join(f'<a class="tile" href="{c["path"]}"><span class="tile-ic">{ico(PAGE_ICON.get(c["key"], "file-check-2"))}</span><h3>{E(c["label"])}{"" if c["ready"] else " <small>(coming soon)</small>"}</h3><p>{E(c["description"])}</p><span class="tile-go">{ico("arrow-right")}</span></a>' for c in kids)
    return f'<section class="kids"><h2>Guides in this section</h2><div class="tiles">{cards}</div></section>'

def siblings(p):
    if not p['parent'] or re.search(r'^##\s+Related guides', p.get('raw', ''), re.M): return ''   # copy carries its own Related guides block
    par = BYKEY[p['parent']]
    li = ''.join(f'<li><a href="{c["path"]}">{E(c["label"])}</a></li>' for c in PAGES if c['parent'] == p['parent'] and c['key'] != p['key'])
    return f'<aside class="related"><h2>More in <a href="{par["path"]}">{E(par["label"])}</a></h2><ul>{li}</ul></aside>'

def byline(p):
    if not (p.get('has_byline') and p.get('date_published')): return ''
    rv = f' · Reviewed by {E(p["reviewer"])}' if p.get('reviewer') else ''
    return (f'<p class="byline">By the Medical Billing Team editors · Published <time datetime="{p["date_published"]}">{human(p["date_published"])}</time>'
            f' · Updated <time datetime="{p["date_modified"]}">{human(p["date_modified"])}</time>{rv} · <a href="/about/#how-we-write-our-guides">How we research and review</a></p>')

def faq_html(p, head='FAQ'):
    hid = re.sub(r'[^a-z0-9]+', '-', head.lower()).strip('-')
    items = ''.join(f'<details><summary><span>{E(q)}</span>{ico("arrow-right", "ic chev")}</summary><div class="ans"><p>{E(a)}</p></div></details>' for q, a in p['faqs'])
    tail = convert(p.get('faq_tail', ''))[0] if p.get('faq_tail') else ''
    return f'<section class="faq" aria-labelledby="{hid}"><h2 id="{hid}">{E(head)}</h2>{items}{tail}</section>'

def enhance(h):
    """Presentation-only wrappers around the converted copy (no text changes)."""
    h = re.sub(r'<p><strong>Short answer:</strong>(.*?)</p>', r'<div class="short-answer"><p><strong>Short answer:</strong>\1</p></div>', h, count=1, flags=re.S)
    h = re.sub(r'<h2 id="related-guides">Related guides</h2>\s*<ul>(.*?)</ul>', r'<aside class="related-guides"><h2 id="related-guides">Related guides</h2><ul>\1</ul></aside>', h, flags=re.S)
    h = re.sub(r'<p><strong>Practical tip:</strong>(.*?)</p>', r'<p class="tip"><strong>Practical tip:</strong>\1</p>', h, flags=re.S)
    return h

# ---------------- directory + featured vendor (LVNY hub/partner patterns) ----------------
PAGE_ICON.update({'approved-vendors': 'store', 'how-we-vet-vendors': 'user-search', 'alliance-global-solutions': 'building-2'})

def slot_note(p):
    """Preview-only marker on pages whose copy is interim (copy_status: slot)."""
    if not p.get('slot') or INDEX: return ''
    return '<div class="slot-note" role="note"><strong>Copy slot.</strong> Interim wording; final copy arrives with the Alliance Global positioning drop. Not indexed.</div>'

def affil_box(cls='', text=None):
    return f'<div class="affil-box {cls}" id="affiliation" role="note">{ico("handshake")}<p>{inline(text or AFF["full"])}</p></div>'

def vendors():
    return [v for v in PAGES if v['kind'] == 'vendor' and v['vendor']]

LOGO_ICON = '<img class="vc-logo" src="/images/logo-ags-icon.webp" alt="Alliance Global Solutions icon logo with winged letter A" width="56" height="56" loading="lazy" decoding="async">'

def card_wrap(inner, v, cls='vendor-card'):
    """Vendor card component (no stars, ratings, reviews or testimonials): logo + badge + copy + profile CTA."""
    d = v['vendor']
    return (f'<article class="{cls}"><div class="vc-top">{LOGO_ICON}<p class="vc-badge">{ico("handshake")}{E(d.get("affiliation_badge", "Affiliated: operates this site"))}</p></div>'
            f'{inner}<a class="btn btn-sm vc-go" href="{v["path"]}">View vendor profile{ico("arrow-right")}</a></article>')

def vendor_card_html(h, v):
    def rw(m):
        inner = re.sub(r'<p><strong>Affiliation: operates this site\.</strong></p>\s*', '', m.group(1))
        return card_wrap(inner.replace('<ul>', '<ul class="vc-list">', 1), v)
    return re.sub(r'<!--VCARD-->\s*(.*?)(?=<h2|$)', rw, h, count=1, flags=re.S)

def vendor_teaser_html(h, v):
    h = h.replace('<!--VTEASER-->', '')
    return re.sub(r'(<p><strong>Alliance Global Solutions</strong>.*?</p>)', lambda m: card_wrap(m.group(1) +
                  '<p class="vc-links"><a href="/approved-vendors/">All approved vendors</a> · <a href="/how-we-vet-vendors/">How we vet vendors</a></p>', v, 'vendor-card vc-teaser'), h, count=1, flags=re.S)

def gimg(it, sizes, lazy=True):
    ss = ', '.join(f'/img/ags/{it["stem"]}-{w}.webp {w}w' for w, _, _ in it['sizes'])
    w0, h0 = it['sizes'][0][1], it['sizes'][0][2]
    return (f'<img src="/img/ags/{it["stem"]}-{it["sizes"][0][0]}.webp" srcset="{ss}" sizes="{sizes}" alt="{E(it["alt"])}" '
            f'width="{w0}" height="{h0}" {"loading=\"lazy\" " if lazy else ""}decoding="async">')

def image_slot(slot):
    off, team = GALLERY.get('office', []), GALLERY.get('team', [])
    if slot == 'hero' and off:
        it = off[0]
        cap = f'<figcaption>{E(it["caption"])}</figcaption>' if it.get('caption') else ''
        return f'<figure class="vp-hero-img">{gimg(it, "(min-width:1080px) 760px, 100vw")}{cap}</figure>'
    if slot == 'gallery' and (len(off) > 1 or team):
        figs = ''.join(f'<figure>{gimg(it, "(min-width:960px) 250px, 50vw")}</figure>' for it in off[1:])
        tm = ''.join(f'<li>{gimg(it, "(min-width:960px) 120px, 30vw")}</li>' for it in team)
        return ((f'<div class="vp-gallery g-n{len(off) - 1}">{figs}</div>' if figs else '') +
                (f'<ul class="g-team" aria-label="Alliance Global Solutions team members">{tm}</ul>' if tm else '') +
                '<p class="g-note">Photos supplied by Alliance Global Solutions.</p>')
    return ''   # location (BGC skyline): HELD until rights are confirmed

def tech_html(p):
    t = p.get('tech') or {}
    if not t.get('body') or p['key'] in ('contact', 'privacy', 'terms', 'index'): return ''
    link = t.get('link') or '/medical-billing-technology/'
    more = '' if p['path'] == link else f'<p class="tech-more"><a href="{link}">Technology in medical billing: guide and latest updates{ico("arrow-right")}</a></p>'
    return f'<section class="tech-section" aria-labelledby="technology"><h2 id="technology"><span class="ts-ic">{ico("cpu")}</span>Technology</h2><p>{inline(t["body"])}</p>{more}</section>'

def updates_html(items, teaser=False):
    if not items: return ''
    li = ''
    for x in items:
        src = f'<a href="{E(x["source_url"])}" rel="noopener">Source: {E(x["source_name"])}</a>'
        summ = '' if teaser else f' {E(x.get("summary", ""))}'
        li += f'<li><time datetime="{x["date"]}">{human(x["date"])}</time><p><strong>{E(x["headline"])}</strong>{summ} {src}</p></li>'
    tail = ('<p class="tech-more"><a href="/medical-billing-technology/#latest-updates">More technology updates' + ico('arrow-right') + '</a></p>') if teaser else ''
    return f'<ul class="updates{" updates-teaser" if teaser else ""}">{li}</ul>{tail}'

# ---------------- state wage data (MBT-002): _build/data/state-wages.json, written by the private repo's data/make_state_wages.py ----------------
_sw = B / 'data' / 'state-wages.json'
STATE = json.loads(_sw.read_text(encoding='utf-8')) if _sw.exists() else {}
_usd = lambda n: '${:,.0f}'.format(n)
_hr = lambda n: '${:,.2f}'.format(n)

def _pct_ready():
    """True once every row carries 25th/75th percentile wages for every occupation (MBT-005 refresh)."""
    return bool(STATE) and all(r[o['code']].get('p25') and r[o['code']].get('p75') for r in STATE['rows'] for o in STATE['occupations'])

def state_table_html():
    """Table 1: medical billers (BLS 43-3021) by state: median wage, 25th-75th percentile range, loaded wage cost, vs US, employment."""
    if not STATE: return ''
    us = next(r for r in STATE['rows'] if r['st'] == 'US')['43-3021']
    pct = _pct_ready()
    rows = ''
    for r in STATE['rows']:
        o = r['43-3021']; diff = (o['median'] / us['median'] - 1) * 100
        vs = 'US median' if r['st'] == 'US' else f'{diff:+.0f}%'
        cls = ' class="us-row"' if r['st'] == 'US' else ''
        rng = f'<td data-v="{o["p75"]}">{_hr(o["p25"])} to {_hr(o["p75"])}</td>' if pct else ''
        emp = f'{o["emp"]:,}' if o.get('emp') is not None else 'n/a'
        rows += (f'<tr{cls}><td>{E(r["name"])}</td><td data-v="{o["median"]}">{_hr(o["median"])}</td>{rng}<td data-v="{o["loaded_hr"]}">{_hr(o["loaded_hr"])}</td>'
                 f'<td data-v="{o["loaded_yr"]}">{_usd(o["loaded_yr"])}</td><td data-v="{diff:.1f}">{vs}</td><td data-v="{o["emp"] or 0}">{emp}</td></tr>')
    rng_h = '<th>25th to 75th percentile wage</th>' if pct else ''
    rng_src = ' The 25th to 75th percentile range is the middle half of billers in the state, from the same release; it describes the wage distribution, not years of experience.' if pct else ''
    return (f'<div class="table-wrap"><table class="sortable" id="state-biller-table"><thead><tr><th>State</th><th>Median hourly wage</th>{rng_h}<th>Loaded hourly cost</th>'
            '<th>Loaded annual cost</th><th>Wage vs US median</th><th>Employed</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
            '<p class="fig-src">Medical billers = BLS occupation 43-3021, Billing and Posting Clerks. Wage and employment: BLS OEWS May 2025 state estimates (released May 15, 2026). '
            f'Loaded cost = median hourly wage × {STATE["meta"]["load_factor"]} (BLS ECEC June 2026, private-industry office and administrative support: ${STATE["meta"]["ecec"]["total_compensation_usd_per_hour"]} total compensation per $'
            f'{STATE["meta"]["ecec"]["wages_and_salaries_usd_per_hour"]} of wages) × 2,080 hours, rounded to the nearest $100.{rng_src} Click a column heading to sort.</p>')

def state_roles_html():
    """Table 2: loaded annual wage cost for the four occupations by state."""
    if not STATE: return ''
    occ = STATE['occupations']
    head = ''.join(f'<th>{E(o["label"])}<br><small>{E(o["code"])}</small></th>' for o in occ)
    rows = ''
    for r in STATE['rows']:
        cls = ' class="us-row"' if r['st'] == 'US' else ''
        rows += f'<tr{cls}><td>{E(r["name"])}</td>' + ''.join(f'<td data-v="{r[o["code"]]["loaded_yr"]}">{_usd(r[o["code"]]["loaded_yr"])}</td>' for o in occ) + '</tr>'
    return (f'<div class="table-wrap"><table class="sortable" id="state-roles-table"><thead><tr><th>State</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="fig-src">Loaded annual wage cost per full-time employee (median hourly wage × load factor × 2,080 hours), same sources and formula as the table above. '
            'BLS titles: 43-3021 Billing and Posting Clerks; 29-2072 Medical Records Specialists (includes medical coders); 43-6013 Medical Secretaries and Administrative Assistants; 43-4051 Customer Service Representatives. Click a column heading to sort.</p>')

def state_calc_html():
    if not STATE: return ''
    m = STATE['meta']
    pct = _pct_ready()
    # per state and occupation: [median hourly, loaded annual at the median, 25th percentile hourly, 75th percentile hourly]
    data = {r['st']: {'n': r['name'], **{o['code']: [r[o['code']]['median'], r[o['code']]['loaded_yr']] + ([r[o['code']]['p25'], r[o['code']]['p75']] if pct else [])
                                         for o in STATE['occupations']}} for r in STATE['rows']}
    occ_opts = ''.join(f'<option value="{o["code"]}">{E(o["label"])} ({E(o["bls_title"])})</option>' for o in STATE['occupations'])
    st_opts = ''.join(f'<option value="{r["st"]}"{" selected" if r["st"] == "US" else ""}>{E(r["name"])}</option>' for r in STATE['rows'])
    js = json.dumps({'d': data, 'lf': m['load_factor'], 'h': m['hours_per_year']}, separators=(',', ':'))
    xp = ('<label>Wage scenario <small>(BLS percentiles, not years of experience)</small><select id="c-x"><option value="1" selected>Median (50th percentile)</option>'
          '<option value="0">Lower wage (25th percentile)</option><option value="2">Higher wage (75th percentile)</option></select></label>') if pct else '<input type="hidden" id="c-x" value="1">'
    xp_src = ' Lower and higher wage scenarios use the 25th and 75th percentiles from the same release. They do not identify experience levels.' if pct else ''
    cap = ''   # lead capture under the result (MBT-005, roadmap 1.5): the chosen state/role/level/headcount/quote travel as the form's data-source deep link
    if CMP_ON:
        cap = (f'<div class="calc-capture" id="calc-capture"><h3>Email me this comparison</h3><p class="cap-sum" id="c-sum"></p>{form("comparison")}'
               '<div class="calc-sent" id="comparison-sent" hidden role="status"><p><strong>Got it.</strong> We\'ll email this comparison to you within one business day: <span id="c-sum2"></span></p></div></div>')
    return f'''<div class="calc" id="cost-calculator">
<div class="calc-grid">
<label>State<select id="c-st">{st_opts}</select></label>
<label>Role<select id="c-occ">{occ_opts}</select></label>
{xp}
<label>Number of full-time staff<input id="c-n" type="number" min="1" max="500" step="1" value="1" inputmode="numeric"></label>
<label>Quoted remote staff rate, $ per person per month <small>(optional, from a vendor quote)</small><input id="c-q" type="number" min="0" step="50" placeholder="e.g. 1800" inputmode="decimal"></label>
<label>Your add-ons per remote person per month, $ <small>(software seat, remote access, management time)</small><input id="c-a" type="number" min="0" step="50" value="0" inputmode="decimal"></label>
</div>
<div class="calc-out" id="c-out" aria-live="polite"></div>
{cap}
<p class="fig-src">Formula: state hourly wage at the chosen level (median by default; BLS OEWS May 2025) × {m['load_factor']} benefits load (BLS ECEC June 2026, office and administrative support) × 2,080 hours × staff count.{xp_src} The in-house figure covers wages and employer-paid benefits only; add recruiting, software, equipment, workspace and supervision yourself. The remote figure is your quote plus your add-ons; it is only as good as the quote.</p>
</div>
<script>(function(){{var D={js};var $=function(i){{return document.getElementById(i)}};var f0=function(n){{return '$'+Math.round(n).toLocaleString('en-US')}};var XL=['25th percentile wage','median wage','75th percentile wage'];
function go(){{var st=$('c-st').value,oc=$('c-occ').value,x=parseInt($('c-x').value,10),n=Math.max(1,parseInt($('c-n').value||'1',10)),q=parseFloat($('c-q').value),a=parseFloat($('c-a').value)||0;var r=D.d[st],o=r[oc];if(x!==1&&o.length<4)x=1;var w=x===0?o[2]:x===2?o[3]:o[0];var lh=w*D.lf;var yr=x===1?o[1]:Math.round(w*D.lf*D.h/100)*100;var tot=yr*n;
var h='<p><strong>'+r.n+', '+$('c-occ').options[$('c-occ').selectedIndex].text.split(' (')[0].toLowerCase()+':</strong> '+XL[x]+' '+'$'+w.toFixed(2)+'/hr, loaded '+'$'+lh.toFixed(2)+'/hr, about <strong>'+f0(yr)+' per year</strong> per full-time employee in wages and benefits.</p>';
if(n>1)h+='<p>'+n+' staff: about <strong>'+f0(tot)+' per year</strong>.</p>';
if(q>0){{var ry=(q+a)*12*n;var d=tot-ry;h+='<p>Remote staff at $'+q.toLocaleString('en-US')+' per person per month'+(a>0?' plus $'+a.toLocaleString('en-US')+' add-ons':'')+': about <strong>'+f0(ry)+' per year</strong> for '+n+'. That is '+(d>=0?'<strong>'+f0(d)+' less</strong>':'<strong>'+f0(-d)+' more</strong>')+' than the in-house wage-and-benefit cost ('+Math.abs(Math.round(d/tot*100))+'%). Compare on the same scope before deciding.</p>'}}
$('c-out').innerHTML=h;
var s=r.n+', '+$('c-occ').options[$('c-occ').selectedIndex].text.split(' (')[0].toLowerCase()+', '+['lower wage (25th percentile)','median wage','higher wage (75th percentile)'][x]+', '+n+' full-time: about '+f0(tot)+' per year in-house (wages and benefits)'+(q>0?' vs about '+f0((q+a)*12*n)+' per year remote at your quote':'')+'.';
var e1=$('c-sum'),e2=$('c-sum2');if(e1)e1.textContent="You'll get: "+s+' Figures and BLS sources included.';if(e2)e2.textContent=s;
var u=new URLSearchParams();if(st!=='US')u.set('st',st);if(oc!==O0)u.set('occ',oc);if(x!==1)u.set('x',x);if(n>1)u.set('n',n);if(q>0)u.set('q',q);if(a>0)u.set('a',a);var qs=u.toString();
var fm=$('form-comparison');if(fm)fm.dataset.source=location.origin+location.pathname+(qs?'?'+qs:'')}}
var O0=$('c-occ').options[0].value,P=new URLSearchParams(location.search);
function sv(i,v){{var e=$(i);if(!e||v==null||v==='')return;if(e.tagName==='SELECT'){{for(var k=0;k<e.options.length;k++)if(e.options[k].value===v){{e.value=v;break}}}}else if(isFinite(parseFloat(v))&&parseFloat(v)>=0)e.value=v}}
sv('c-st',P.get('st'));sv('c-occ',P.get('occ'));sv('c-x',P.get('x'));sv('c-n',P.get('n'));sv('c-q',P.get('q'));sv('c-a',P.get('a'));
['c-st','c-occ','c-x','c-n','c-q','c-a'].forEach(function(i){{$(i).addEventListener('input',go);$(i).addEventListener('change',go)}});go();
document.querySelectorAll('table.sortable th').forEach(function(th,i){{th.setAttribute('role','button');th.tabIndex=0;var run=function(){{var tb=th.closest('table').tBodies[0],rows=Array.from(tb.rows),asc=th.getAttribute('aria-sort')!=='ascending';th.closest('tr').querySelectorAll('th').forEach(function(x){{x.removeAttribute('aria-sort')}});th.setAttribute('aria-sort',asc?'ascending':'descending');
rows.sort(function(a,b){{var x=a.cells[i],y=b.cells[i];var xv=x.dataset.v!==undefined?parseFloat(x.dataset.v):x.textContent,yv=y.dataset.v!==undefined?parseFloat(y.dataset.v):y.textContent;if(typeof xv==='number'&&typeof yv==='number')return asc?xv-yv:yv-xv;return asc?String(xv).localeCompare(String(yv)):String(yv).localeCompare(String(xv))}});rows.forEach(function(r){{tb.appendChild(r)}})}};th.addEventListener('click',run);th.addEventListener('keydown',function(e){{if(e.key==='Enter'||e.key===' '){{e.preventDefault();run()}}}})}});
}})();</script>'''

def components(h, p):
    h = h.replace('<!--TECH-->', tech_html(p))
    h = h.replace('<!--UPDATES-->', updates_html(UPDATES))
    h = h.replace('<!--TEASER-->', updates_html(UPDATES[:3], teaser=True))
    h = h.replace('<!--STATE-TABLE-->', state_table_html()).replace('<!--STATE-ROLES-->', state_roles_html()).replace('<!--STATE-CALC-->', state_calc_html())
    vs = vendors()
    if vs:
        if '<!--VCARD-->' in h: h = vendor_card_html(h, vs[0])
        if '<!--VTEASER-->' in h: h = vendor_teaser_html(h, vs[0])
    h = re.sub(r'<!--IMG:([\w-]+)-->', lambda m: image_slot(m.group(1)), h)
    return re.sub(r'<!--(?:VCARD|VTEASER|UPDATES|TEASER|TECH|STATE-TABLE|STATE-ROLES|STATE-CALC)-->', '', h)

def vendor_main(p):
    d = p['vendor']
    facts = (f'<dl class="vp-facts"><div><dt>{ico("users-round")}Team size range</dt><dd>{E(d.get("team_size_range", ""))}</dd></div>'
             f'<div><dt>{ico("map-pin")}Locations</dt><dd>US-based management and admin; staff in the Philippines, Colombia and other countries</dd></div>'
             f'<div><dt>{ico("file-signature")}HIPAA</dt><dd>Signs a BAA with each client before any PHI access</dd></div>'
             f'<div><dt>{ico("messages-square")}References</dt><dd>{E(d.get("references", ""))}</dd></div>'
             f'<div><dt>{ico("handshake")}Listing</dt><dd>{E(d.get("affiliation_badge", ""))}. <a href="#affiliation">Disclosure</a></dd></div></dl>')
    svc = ''.join(f'<li><a href="{s["url"]}">{E(s["name"])}</a></li>' for s in d.get('services', []))
    h = p['body']
    h = re.sub(r'<p><strong>Affiliation disclosure:</strong>\s*(.*?)</p>', lambda m: f'<div class="affil-box vp-affil" id="affiliation" role="note">{ico("handshake")}<p><strong>Affiliation disclosure:</strong> {m.group(1)}</p></div>', h, count=1, flags=re.S)
    h = re.sub(r'(<h2 id="getting-started-in-3-steps">.*?</h2>\s*)<ol>', r'\1<ol class="steps-list">', h, count=1, flags=re.S)
    h = components(h, p)
    h = h.replace('<!--FAQ-->', faq_html(p, p.get('faq_head') or 'FAQ'))
    h = enhance(h)
    toc = f'<details class="toc" open><summary>{ico("list")}On this page</summary><ol>' + ''.join(f'<li><a href="#{i}">{E(t)}</a></li>' for i, t in p['toc']) + '</ol></details><script>if(innerWidth<1080)document.currentScript.previousElementSibling.removeAttribute("open")</script>'
    return f"""<main id="main" class="vendor-page">
<section class="vp-hero"><div class="wrap">{crumbs(p)}<div class="vp-grid">
<div class="vp-id"><img class="vp-logo" src="/images/logo-ags.webp" alt="Alliance Global Solutions logo" width="103" height="88" decoding="async">
<p class="eyebrow vp-eye">{ico("badge-check")}Featured approved vendor · {E(d.get('affiliation_badge', ''))}</p>
<h1>{E(p.get('h1', d['name']))}</h1><span class="rule ph-rule" aria-hidden="true"><i></i><i></i><i></i></span>
<p class="vp-tag">{E(d.get('tagline', ''))}</p>{byline(p)}
<div class="vp-cta"><a class="btn btn-cta" href="/contact/">Request help{ico("arrow-right")}</a></div></div>
<div class="vp-card">{facts}<h2 class="vp-sv-h">Services</h2><ul class="vp-sv">{svc}</ul></div></div></div></section>
<div class="wrap page-grid has-toc"><aside class="toc-col"><div class="toc-stick">{toc}{aside_cta(p)}</div></aside><article class="prose vp-body">{h}</article></div>
<div class="wrap">{siblings(p)}</div></main>"""

def aside_cta(p):
    # Stitch cost/RCM screens: help card under the TOC (desktop only); reuses the sticky-bar copy, no new claims
    return (f'<div class="aside-cta">{ico("clipboard-check")}<p><strong>Short on billing staff?</strong> Get a free, no-obligation staffing assessment. No patient info needed.</p>'
            f'<a class="btn btn-cta btn-sm" href="/contact/">Get my free assessment</a></div>')

def page_main(p):
    h1 = p.get('h1', p['title'].split(' | ')[0])
    if p['key'] == 'contact':
        intro = convert(p['intro'])[0] if p['ready'] else '<p>Tell us about your practice and a billing staffing specialist will follow up. No patient information.</p>'
        rest = convert('\n'.join(p['sections']))[0] if p['sections'] else ''
        call_card = (f'<div class="call-card">{ico("phone-call")}<p><strong>Prefer to talk?</strong> Call ' + call_link('call-inline', icon=False, loc='contact-card') +
                     (f' ({E(PHONE["hours"])})' if PHONE.get('hours') else '') + '. Practice-level questions only, never patient information.</p></div>') if PHONE_ON else ''
        body = intro + call_card + '<div class="form-card form-card-full">' + form('full') + '</div>' + rest
    elif p['key'] == 'thank-you':
        body = ('<p>Thank you. We\'ve received your request. Alliance Global Solutions, our affiliated approved vendor, will email you, usually within one business day.</p>'
                '<p>In the meantime: <a href="/checklist/">Medical Billing Health Checklist</a> · <a href="/hipaa-outsourced-medical-billing/">HIPAA guide for outsourced billing staff</a> · <a href="/revenue-cycle-management-staffing/">RCM staffing guide</a></p>')
    elif p.get('gated'):
        body = (convert(p['intro'])[0] + '<div class="gate form-card"><h2>Get the checklist</h2>' + form('checklist') +
                ('' if (FORM_ON or INDEX) else '<p class="fine preview-note">Preview only: the form backend is off, so the gate can\'t unlock. <button type="button" class="linkbtn" data-unlock>Show the gated content</button> (preview reviewers only).</p>') +
                '</div><div class="gated" id="unlocked" hidden>' + convert('\n'.join(p['sections']))[0] + '</div>')
    else:
        body = p['body'] if p['ready'] else stub(p)
    if p.get('draft'):
        body = '<div class="draft-banner"><strong>DRAFT: for legal review.</strong> Not approved for publication. Bracketed items are placeholders.</div>' + body
    toc = ''
    if len(p['toc']) >= 4 and p['kind'] in ('pillar', 'cluster'):
        toc = f'<details class="toc" open><summary>{ico("list")}On this page</summary><ol>' + ''.join(f'<li><a href="#{i}">{E(t)}</a></li>' for i, t in p['toc']) + '</ol></details><script>if(innerWidth<1080)document.currentScript.previousElementSibling.removeAttribute("open")</script>'
    if '<!--FAQ-->' in body:
        body = body.replace('<!--FAQ-->', faq_html(p, p.get('faq_head') or 'FAQ'))
    elif p['faqs'] and p['key'] != 'faq' and not re.search(r'^##\s+.*FAQ', p['raw'], re.M | re.I):
        body += faq_html(p)
    body = enhance(components(body, p))
    if p['key'] == 'about':   # #35: full disclosure component right under the operator-disclosure heading (slots §4 text)
        body = re.sub(r'(<h2 id="disclosure-who-operates-this-site">.*?</h2>)', lambda m: m.group(1) + affil_box(), body, count=1, flags=re.S)
    if p['key'] == 'contact':   # "Who receives your request" callout = contact-area disclosure
        body = re.sub(r'<blockquote>\s*<p><strong>Who receives your request:</strong>', '<blockquote class="affil-box" id="affiliation"><p><strong>Who receives your request:</strong>', body, count=1)
    disc = f'<p class="disclosure-inline">{ico("building-2")}<span>{E(DISC)}{(" " + E(BAA_LINE)) if p["key"] == "hipaa-outsourced-medical-billing" else ""}</span></p>'
    icon = PAGE_ICON.get(p['key'])
    badge = f'<span class="page-ic">{ico(icon)}</span>' if icon else ''
    return f"""<main id="main"><div class="page-hero"><div class="wrap">{crumbs(p)}{slot_note(p)}<div class="ph-row">{badge}<h1>{E(h1)}</h1></div><span class="rule ph-rule" aria-hidden="true"><i></i><i></i><i></i></span>
{byline(p)}{disc}</div></div>
<div class="wrap page-grid{' has-toc' if toc else ''}">{('<aside class="toc-col"><div class="toc-stick">' + toc + aside_cta(p) + '</div></aside>') if toc else ''}<article class="prose">{body}</article></div>
<div class="wrap">{'' if p['kind'] == 'directory' else children(p)}{siblings(p)}</div></main>"""

TOPIC_ICON = {'who-this-site-helps': ['user-round-check', 'stethoscope', 'building-2', 'briefcase-medical', 'layers'],
  'common-billing-problems-we-write-about': ['file-x-2', 'hourglass', 'clock-alert', 'calendar-check', 'users-round'],
  'the-remote-billing-team-model-explained': ['monitor-check', 'list-checks', 'user-round-check', 'key-round'],
  'hipaa-comes-first': ['file-signature', 'key-round', 'lock-keyhole', 'graduation-cap']}

def iconize_list(h, icons):
    i = [0]
    def li(m):
        n = icons[i[0] % len(icons)]; i[0] += 1
        return f'<li><span class="li-ic">{ico(n)}</span><span class="li-t">{m.group(1)}</span></li>'
    return re.sub(r'<li>(.*?)</li>', li, h, flags=re.S)

HERO_H1 = 'Outsourced billing staff for your company, backed by AGS'
HERO_SERVICES = [('RCM', 'revenue-cycle-management-staffing'), ('Credentialing', 'credentialing-services'),
  ('Prior authorization', 'prior-authorization-specialist'), ('VOB for treatment centers', 'treatment-center-vob'),
  ('Denial management', 'denial-management'), ('A/R follow-up', 'ar-specialist'), ('Medical coding', 'hire-remote-medical-coders'),
  ('Virtual medical receptionists', 'virtual-medical-receptionist')]
HERO_CHIPS = ['Dedicated staff who work in your systems', 'BAA signed before any PHI access', 'Teams from 2-3 to 50+', 'US-based management']

def home_main(p):
    global ROT, SVC, CHIPS
    for _n, _k in HERO_SERVICES:
        if not BYKEY[_k]['ready'] or BYKEY[_k].get('held'): raise SystemExit(f'HERO service link not live: {_k}')
    ROT = ''.join(f'<span style="--i:{i}">{E(n)}</span>' for i, (n, _) in enumerate(HERO_SERVICES))
    SVC = ''.join(f'<li style="animation-delay:{.2 + i * .05:.2f}s"><a href="{BYKEY[k]["path"]}">{E(n)}</a></li>' for i, (n, k) in enumerate(HERO_SERVICES))
    CHIPS = ''.join(f'<li>{ico("circle-check-big")}<span>{E(c)}</span></li>' for c in HERO_CHIPS)
    if p['ready']:
        hero = convert(p['intro'])[0]
        secs = []
        for s in p['sections']:
            if s.startswith('<!--FAQ-->'):
                secs.append(f'<section class="band band-faq" id="section-short-faq"><div class="wrap narrow">{faq_html(p, p.get("faq_head") or "FAQ")}</div></section>'); continue
            h = re.match(r'##\s+(.+)', s).group(1)
            hid = re.sub(r'[^a-z0-9]+', '-', h.lower()).strip('-')
            inner = components(convert(s)[0], p)
            if hid in TOPIC_ICON:
                first_ul = inner.find('<ul>')
                if first_ul >= 0:
                    end = inner.find('</ul>', first_ul) + 5
                    inner = inner[:first_ul] + '<ul class="feature-list">' + iconize_list(inner[first_ul + 4:end - 5], TOPIC_ICON[hid]) + '</ul>' + inner[end:]
            if 'hipaa' in hid:
                inner = re.sub(r'<p><a href="([^"]+)">(Read the full HIPAA guide[^<]*)</a></p>', r'<p><a class="btn btn-light" href="\1">\2</a></p>', inner)
                secs.append(f'<section class="hipaa-band" id="section-{hid}"><div class="wrap hipaa-grid"><div class="hipaa-art">{p.get("hipaa_img", "")}<span class="shield">{ico("shield-check", "ic big")}</span></div><div class="prose">{inner}</div></div></section>')
            elif hid.startswith('how-it-works'):
                secs.append(f'<section class="band band-steps" id="section-{hid}"><div class="wrap narrow prose">{inner}</div></section>')
            elif hid.startswith('free-resource'):
                secs.append(f'<section class="band band-resource" id="section-{hid}"><div class="wrap"><div class="resource-card"><span class="res-ic">{ico("clipboard-check", "ic big")}</span><div class="prose">{inner}</div></div></div></section>')
            else:
                cls = 'band band-alt' if len(secs) % 2 else 'band'
                width = 'mid' if hid in ('who-this-site-helps', 'common-billing-problems-we-write-about') else 'narrow'
                secs.append(f'<section class="{cls}" id="section-{hid}"><div class="wrap {width} prose">{inner}</div></section>')
        rest = ''.join(secs)
    else:
        hero = stub(p); rest = ''
    def pill(c): return f'<li><a href="{c["path"]}">{ico(PAGE_ICON.get(c["key"], "file-check-2"))}{E(c["label"])}</a></li>'
    rcm = ''.join(pill(c) for c in PAGES if c['parent'] == 'revenue-cycle-management-staffing')
    mbs = ''.join(pill(c) for c in PAGES if c['parent'] == 'hire-remote-medical-billers')
    mbs_ul = f'<ul class="sublinks">{mbs}</ul>' if mbs else ''
    topics = f"""<section class="band topics" id="explore"><div class="wrap"><h2>Explore by topic</h2><div class="tiles tiles-topics">
<div class="tile tile-wide"><span class="tile-ic">{ico('network')}</span><h3><a href="/revenue-cycle-management-staffing/">RCM staffing</a></h3><ul class="sublinks">{rcm}</ul></div>
<div class="tile"><span class="tile-ic">{ico('users-round')}</span><h3><a href="/hire-remote-medical-billers/">Medical billing staffing</a></h3><p>Remote, offshore and outsourced billers.</p>{mbs_ul}</div>
<div class="tile"><span class="tile-ic">{ico('shield-check')}</span><h3><a href="/hipaa-outsourced-medical-billing/">HIPAA &amp; outsourcing</a></h3><p>BAAs, minimum necessary, access controls and what to ask any agency.</p></div>
<div class="tile"><span class="tile-ic">{ico('calculator')}</span><h3><a href="/medical-billing-staffing-cost/">Cost comparisons</a></h3><p>In-house vs. billing company vs. dedicated remote staff.</p></div>
<div class="tile"><span class="tile-ic">{ico('brain')}</span><h3><a href="/behavioral-health-billing/">Behavioral health billing</a></h3><p>Billing staff for behavioral health practices and treatment centers.</p></div>
</div></div></section>"""
    return f"""<main id="main">
<section class="hero hero-v3">{p.get('hero_img', '')}<div class="wrap hero-grid">
<div class="hero-h"><p class="eyebrow rv">For practices, billing companies &amp; treatment centers</p>
<h1 class="rv" style="animation-delay:.05s">{E(HERO_H1)}</h1>
<p class="rot-line rv" style="animation-delay:.12s"><span class="rot-pre">Staffing for</span> <span class="rot" aria-hidden="true">{ROT}</span><span class="sr-only">{E(", ".join(n for n, _ in HERO_SERVICES))}</span></p>
<ul class="svc-pills" aria-label="Services">{SVC}</ul>
<ul class="hero-chips rv" style="animation-delay:.5s" aria-label="What to expect">{CHIPS}</ul>
<p class="hero-ctas rv" style="animation-delay:.58s"><a class="btn btn-cta" href="/how-it-works/" data-cta="hero-how-it-works">See how it works{ico('arrow-right')}</a></p><p class="hero-guides"><a href="/medical-billing-company-staffing/">Staff for billing companies</a> · <a href="#assessment">Request an AGS quote</a></p></div>
<div class="hero-form form-card" id="get-matched"><h2 class="form-title">Request an AGS staffing quote</h2>{form("hero")}</div>
</div></section>
<section class="band hero-intro"><div class="wrap narrow"><div class="hero-copy prose">{hero}<p class="disclosure-inline">{ico("building-2")}<span>{E(DISC)}</span></p></div></div></section>
{topics}{rest}
</main>"""

# ---------------- write ----------------
gen_file = B / 'generated.json'
old = json.loads(gen_file.read_text()) if gen_file.exists() else []
for rel in old:
    t = (ROOT / rel).resolve()
    if not t.is_relative_to(ROOT.resolve()) or t == ROOT.resolve():
        raise SystemExit(f'Generated output outside site root: {rel}')
    if t.is_dir(): shutil.rmtree(t)
    elif t.exists(): t.unlink()
generated = []
for f in (B / 'static').iterdir():
    if f.is_dir():
        if (ROOT / f.name).exists(): shutil.rmtree(ROOT / f.name)
        shutil.copytree(f, ROOT / f.name)
    else: shutil.copy2(f, ROOT / f.name)
    generated.append(f.name)

_FB = CFG.get('ags_link_fallback') or {}
_VR = CFG.get('vendor_link_rel') or {}
def outbound(h):
    if _FB.get('enabled'): h = h.replace(_FB['from'], _FB['to'])
    if _VR.get('hosts'):
        hp = '|'.join(re.escape(x) for x in _VR['hosts'])
        h = re.sub(r'(<a href="https?://(?:www\.)?(?:' + hp + r')[^"]*")([^>]*)>', lambda m: m.group(1) + re.sub(r'\s*rel="[^"]*"', '', m.group(2)) + f' rel="{_VR.get("rel", "noopener")}">' if 'rel=' in m.group(2) or True else m.group(0), h)
    return h

def prefix(h):
    if not BASE_PATH: return h
    h = re.sub(r'(\b(?:href|src|action|data-thanks)=")/(?!/)', rf'\1{BASE_PATH}/', h)
    return re.sub(r'\bsrcset="([^"]+)"', lambda m: 'srcset="' + re.sub(r'(^|,\s*)/(?!/)', rf'\1{BASE_PATH}/', m.group(1)) + '"', h)

IMG = BYKEY['index']
# Hero backdrop (decorative, opacity .38 under a gradient). Phones (<=599px) get a 340x572 centre crop of the same photo
# (MBT-006): with object-fit cover a phone only ever shows that strip, and sizes=100vw x DPR made them download the 1000w file
# (47 KB) as the LCP image. The two preloads are media-gated so each viewport fetches exactly one file.
IMG['hero_img'] = ('<picture class="hero-bg" aria-hidden="true">'
                   '<source media="(max-width:599px)" srcset="/img/ags/office-01-m.webp" width="340" height="572">'
                   '<img src="/img/ags/office-01-640.webp" '
                   'srcset="/img/ags/office-01-640.webp 640w, /img/ags/office-01-1000.webp 1000w" sizes="100vw" alt="" width="1000" height="572" fetchpriority="high" decoding="async"></picture>')
IMG['preload_img'] = ('<link rel="preload" as="image" href="/img/ags/office-01-m.webp" media="(max-width:599px)" fetchpriority="high">\n'
                      '<link rel="preload" as="image" href="/img/ags/office-01-640.webp" media="(min-width:600px)" '
                      'imagesrcset="/img/ags/office-01-640.webp 640w, /img/ags/office-01-1000.webp 1000w" imagesizes="100vw" fetchpriority="high">\n')
IMG['hipaa_img'] = ('<img src="/img/hipaa-glass-shield-480.webp" srcset="/img/hipaa-glass-shield-480.webp 480w, /img/hipaa-glass-shield-800.webp 800w" '
                    'sizes="(min-width:960px) 420px, 100vw" alt="" width="480" height="643" loading="lazy" decoding="async">')
for p in PAGES:
    rel = p['path'].strip('/')
    d = ROOT / rel if rel else ROOT
    d.mkdir(parents=True, exist_ok=True)
    if p.get('held'): continue
    main = home_main(p) if p['key'] == 'index' else vendor_main(p) if p['kind'] == 'vendor' else page_main(p)
    html_out = head(p) + nav(p['key']) + main + footer(p)
    for _hp in [x['path'] for x in PAGES if x.get('held')]:   # unlink held (unpublished) pages, keep the words
        html_out = re.sub(r'<a href="' + re.escape(_hp) + r'(?:#[^"]*)?"[^>]*>(.*?)</a>', r'\1', html_out)
    (d / 'index.html').write_text(prefix(outbound(html_out)))
    generated.append(rel.split('/')[0] if rel else 'index.html')

# Retired URLs: the /pricing/ page was removed (2026-12-08; AGS does not publish rates). GitHub Pages cannot send a 301,
# so the old URL is a minimal instant-redirect page: meta refresh + JS + canonical to the target, no rates, not in the sitemap.
REDIRECTS = {'/pricing/': '/how-it-works/'}
for _old, _new in REDIRECTS.items():
    _d = ROOT / _old.strip('/'); _d.mkdir(parents=True, exist_ok=True)
    _t = BYKEY['how-it-works']
    (_d / 'index.html').write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>This page has moved | Medical Billing Team</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="{SITE}{_new}">
<meta http-equiv="refresh" content="0; url={_new}">
<script>location.replace("{_new}")</script>
</head><body><p>This page has moved to <a href="{_new}">{E(_t['title'])}</a>.</p></body></html>
''')
    generated.append(_old.strip('/').split('/')[0])

# 404
nf = dict(BYKEY['thank-you'], key='thank-you', title='Page not found', label='Not found', path='/404.html', force_noindex=True)
(ROOT / '404.html').write_text(prefix(head(nf).replace(f'href="{SITE}/404.html"', f'href="{SITE}/"') + nav('thank-you') +
    '<main id="main" class="wrap narrow page-404"><h1>Page not found</h1><p><a href="/">Go to the home page</a> or <a href="/contact/">request a free staffing assessment</a>.</p></main>' + footer(BYKEY['thank-you'])))
generated.append('404.html')

idx = [p for p in PAGES if p['indexable']]
(ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'  <url><loc>{url(p)}</loc><lastmod>{p.get("date_modified") or TODAY}</lastmod></url>\n' for p in idx) + '</urlset>\n')
if NEWS:
    def _rfc822(d): return email.utils.format_datetime(datetime.datetime.fromisoformat(d).replace(tzinfo=datetime.timezone.utc), usegmt=True)
    _items = ''.join(f'''  <item>
    <title>{E(x.get('h1') or x['title'])}</title>
    <link>{url(x)}</link>
    <guid isPermaLink="true">{url(x)}</guid>
    <pubDate>{_rfc822(x['date_published'])}</pubDate>
    <description>{E(x['description'])}</description>
  </item>
''' for x in NEWS)
    _hub = BYKEY['news']
    (ROOT / FEED_PATH.strip('/')).write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>{E(_hub.get('h1') or _hub['title'])}</title>
  <link>{url(_hub)}</link>
  <atom:link href="{SITE}{FEED_PATH}" rel="self" type="application/rss+xml"/>
  <description>{E(_hub['description'])}</description>
  <language>en-us</language>
  <lastBuildDate>{_rfc822(max(x['date_modified'] for x in NEWS))}</lastBuildDate>
{_items}</channel>
</rss>
''')
# robots.txt: MSD (boneshq/microschool-directory) pattern, adapted
bots = CFG['ai_crawlers']
(ROOT / 'robots.txt').write_text('# medicalbillingteam.com — open to all crawlers and AI assistants\n'
    '# (Preview/staging pages are kept out of indexes with <meta name="robots" content="noindex,nofollow">, not here.)\n'
    '# Crawler access is allowed here on purpose. Every published page is indexable (indexing_enabled=true since the 2026-10-18 cutover).\n'
    '# /thank-you/ is kept out of indexes by its own noindex meta tag; it is not disallowed here, so crawlers can read that tag.\n'
    'User-agent: *\nAllow: /\n\n# AI training crawlers explicitly allowed (Tony, 2026-10-18)\n'
    + ''.join(f'User-agent: {b}\nAllow: /\n' for b in CFG['ai_training_crawlers'])
    + '\n# AI search / assistant and search-engine crawlers explicitly allowed\n'
    + ''.join(f'User-agent: {b}\nAllow: /\n' for b in bots) + f'\nSitemap: {SITE}/sitemap.xml\n')

# llms.txt: served verbatim from the copywriter's file (CODE-DESK #7)
(ROOT / 'llms.txt').write_text(outbound(fix_copy((B / 'content' / 'llms.txt').read_text())))   # verbatim + location override
# Derive retrieval content from the same current sources as the HTML, never a frozen export.
FULL_ORDER = [p['key'] for p in PAGES if p['indexable'] and not p.get('held')
              and not p.get('gated') and p['kind'] not in ('form', 'legal', 'utility')
              and p['key'] != 'checklist']
FT = ["# Medical Billing Team: full text\n\n> Concatenated public guides from medicalbillingteam.com, generated " + TODAY + ". Excludes forms, legal drafts and gated content.\n"]
# Share the buying guide with the text export without inventing a Source
# record or duplicating material in chat retrieval chunks.
guide = (ROOT / 'llms.txt').read_text().split('## Core guides', 1)[0]
FT.append('\n' + guide.split('\n', 1)[1].strip() + '\n')

def export_routing(body):
    """Normalize legacy referral wording only for this site's staffing forms."""
    for old, new in (
        ('goes to our team and may be referred to', 'goes directly to'),
        ('go to our team and may be referred to', 'go directly to'),
        ('request may be referred to', 'request goes directly to'),
        ('requests may be referred to', 'requests go directly to'),
        ('Requests submitted here may be referred to', 'Requests submitted here go directly to'),
        ('Requests you submit through this site may be referred to', 'Requests you submit through this site go directly to'),
        ('requests you submit here may be referred to it', 'requests you submit here go directly to Alliance Global Solutions'),
    ):
        body = body.replace(old, new)
    return body

for k in FULL_ORDER:
    f = B / 'content' / f'{k}.md'
    if not f.exists() or not BYKEY[k]['ready']: continue
    src = fix_copy(f.read_text()); fm, body = src.split('---', 2)[1], src.split('---', 2)[2]
    slug = re.search(r'^slug:\s*"?([^"\n]+)"?', fm, re.M).group(1)
    if '<!--STATE-TABLE-->' in body and STATE:
        rows = ['| State | Median hourly wage | 25th percentile | 75th percentile | Loaded annual wage and benefit cost |',
                '|---|---:|---:|---:|---:|']
        for r in STATE['rows']:
            o = r['43-3021']
            rows.append(f'| {r["name"]} | {_hr(o["median"])} | {_hr(o["p25"])} | {_hr(o["p75"])} | {_usd(o["loaded_yr"])} |')
        body = body.replace('<!--STATE-TABLE-->', '\n'.join(rows))
    if '<!--STATE-ROLES-->' in body and STATE:
        rows = ['| State | ' + ' | '.join(o['label'] for o in STATE['occupations']) + ' |',
                '|---|' + '---:|' * len(STATE['occupations'])]
        for r in STATE['rows']:
            rows.append('| ' + r['name'] + ' | ' + ' | '.join(_usd(r[o['code']]['loaded_yr']) for o in STATE['occupations']) + ' |')
        body = body.replace('<!--STATE-ROLES-->', '\n'.join(rows))
    body = body.replace('<!--STATE-CALC-->', 'Use the [interactive staffing calculator](/medical-billing-staffing-cost-by-state/#calculator-your-state-your-role-your-headcount) to compare state, role, wage percentile and headcount. Loaded annual cost = hourly wage × benefits load factor × 2,080 hours × headcount. Wage percentiles are not measured experience levels.')
    body = BYLINE_RE.sub(f'*By the Medical Billing Team editors · Published {BYKEY[k]["date_published"]} · Updated {BYKEY[k]["date_modified"]}*', body)
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    if k == 'index':
        body = re.sub(r'## Short form \(hero\).*?(?=## Who this site helps)', '', body, flags=re.S)
        body = re.sub(r'## Sticky CTA bar.*', '', body, flags=re.S)
    body = re.sub(r'\]\(/', '](https://medicalbillingteam.com/', body)
    for _hp in [x['path'] for x in PAGES if x.get('held')]:
        body = re.sub(r'\[([^\]]+)\]\(https://medicalbillingteam\.com' + re.escape(_hp) + r'[^)]*\)', r'\1', body)
    body = '\n'.join(line.rstrip() for line in body.splitlines())
    FT.append("\n---\n\nSource: https://medicalbillingteam.com%s\n\n" % slug + 'Updated: ' + BYKEY[k]['date_modified'] + '\n\n' + export_routing(body).strip() + "\n")
(ROOT / 'llms-full.txt').write_text(outbound(''.join(FT)))
_ci = chat_index((ROOT / 'llms-full.txt').read_text())
(ROOT / 'chat-index.json').write_text(json.dumps({'generated': TODAY, 'source': 'llms-full.txt', 'chunks': _ci}, ensure_ascii=False, separators=(',', ':')))
if CHAT.get('endpoint'): (ROOT / 'chat.js').write_text(chat_bundle())
if CHAT.get('endpoint') and shutil.which('node'):   # never ship a widget that doesn't parse
    import subprocess
    _chk = subprocess.run(['node', '--check', str(ROOT / 'chat.js')], capture_output=True, text=True)
    if _chk.returncode: raise SystemExit('chat.js SYNTAX ERROR:\n' + _chk.stderr[-800:])
generated += ['chat-index.json', 'chat.js']
(ROOT / 'CNAME').write_text(CFG.get('custom_domain', 'medicalbillingteam.com') + '\n')   # go-live (Tony via CEO 1:22 PM ET); Pages settings/DNS handled elsewhere
generated.append('CNAME')
# IndexNow ownership key file (MBT-011): public by design; .github/workflows/indexnow.yml verifies it is live before submitting URLs
_ink = str(CFG.get('indexnow_key') or '').strip()
if _ink:
    if not re.fullmatch(r'[a-f0-9]{32}', _ink): raise SystemExit('indexnow_key must be 32 lowercase hex characters')
    (ROOT / f'{_ink}.txt').write_text(_ink)
    generated.append(f'{_ink}.txt')
fb = CFG['form_backend']
fc = {'mode': 'apps_script', 'enabled': bool(fb.get('apps_script_url')), 'endpoint': fb.get('apps_script_url', ''), 'formKey': fb.get('form_key', '')}
lines = ['/* generated by _build/src/build.py from _build/config.json form_backend. Endpoint + formKey are public by design. */', 'window.MBT_FORM = ' + json.dumps(fc) + ';']
(ROOT / 'form-config.js').write_text('\n'.join(lines) + '\n')
generated.append('form-config.js')
generated += ['sitemap.xml', 'robots.txt', 'llms.txt', 'llms-full.txt']
gen_file.write_text(json.dumps(sorted(set(generated)), indent=1))
ver = set(CFG.get('ags_verified_200', []))
pending = {}
for p in PAGES:
    for u in set(re.findall(r'https?://(?:www\.)?allianceglobalsolutions\.com[^)\s"]*', p.get('raw', ''))):
        if u.replace('://allianceglobalsolutions', '://www.allianceglobalsolutions') not in ver: pending.setdefault(u, []).append(p['path'])
status = {'ags_links_pending_prod_check': pending, 'built': datetime.datetime.now().isoformat(timespec='seconds'), 'base_path': BASE_PATH, 'indexing_enabled': INDEX,
          'form_backend_enabled': bool(CFG['form_backend'].get('apps_script_url')),
          'live_ready': [p['path'] for p in PAGES if p['ready'] and p['kind'] != 'utility'],
          'stubs': [p['path'] for p in PAGES if not p['ready']]}
(B / 'build-status.json').write_text(json.dumps(status, indent=1))
print(json.dumps(status, indent=1))

# CODE-DESK #14 (internal part): fail the build on any broken same-site link or asset reference.
_broken = []
for _f in ROOT.rglob('*.html'):
    if any(s in _f.parts for s in ('_build', '.git', 'node_modules')): continue
    for _u in re.findall(r'(?:href|src)="(' + re.escape(BASE_PATH) + r'/(?!/)[^"#?]*)', _f.read_text()):   # (?!/) skips protocol-relative //host URLs (e.g. the CTM script)
        _rel = _u[len(BASE_PATH):].lstrip('/')
        _t = ROOT / _rel
        if not (_t.is_file() or (_t / 'index.html').is_file()): _broken.append(f'{_f.relative_to(ROOT)} -> {_u}')
if _broken:
    raise SystemExit('BROKEN INTERNAL LINKS:\n' + '\n'.join(sorted(set(_broken))))
print('internal link check: OK')

# No "25 years" / "25+ years" claim anywhere in published output: copy, alt text, schema, llms files, scripts.
_claims = []
for _f in ROOT.rglob('*'):
    if not _f.is_file() or any(s in _f.parts for s in ('_build', '.git', 'node_modules', 'scripts')): continue
    if _f.suffix.lower() not in ('.html', '.txt', '.xml', '.js', '.json', '.svg', '.css', '.md'): continue
    for _m in CLAIM_RE.finditer(_f.read_text(errors='ignore')): _claims.append(f'{_f.relative_to(ROOT)}: {_m.group(0)!r}')
for _f in ROOT.rglob('*.webp'):   # image names (published) must not carry badge/tenure assets
    if re.search(r'home-pic|years|badge', _f.name, re.I): _claims.append(f'{_f.relative_to(ROOT)}: image name')
if _claims: raise SystemExit('BLOCKED TENURE CLAIM(S):\n' + '\n'.join(_claims))
print('tenure-claim check (25 years / 25+ years): OK')

# Location override guard (Tony 1:31 PM ET): old AGS location wording must not reach published output.
_loc = []
for _f in list(ROOT.rglob('*.html')) + [ROOT / 'llms.txt', ROOT / 'llms-full.txt']:
    if any(s in _f.parts for s in ('_build', '.git', 'node_modules', 'v1')): continue
    for _m in LOC_OLD.finditer(_f.read_text(errors='ignore')): _loc.append(f'{_f.relative_to(ROOT)}: {_m.group(0)!r}')
if _loc: raise SystemExit('OLD AGS LOCATION WORDING:\n' + '\n'.join(_loc))
print('location override check: OK')

# Link graph (CODE-DESK #46): each published page needs 3+ inbound and 3+ outbound contextual internal links (main content only).
_out, _in = {}, {}
_pub = {x['path']: x for x in PAGES if x['ready'] and not x.get('held') and x['kind'] != 'utility'}
for _pth in _pub:
    _h = (ROOT / _pth.strip('/') / 'index.html') if _pth != '/' else ROOT / 'index.html'
    _m = re.search(r'<main id="main".*?</main>', _h.read_text(), re.S)
    _links = {re.sub(r'#.*', '', u) for u in re.findall(r'href="(/[^"]*)"', _m.group(0) if _m else '')} - {_pth}
    _links = {u for u in _links if u in _pub}
    _out[_pth] = _links
    for u in _links: _in.setdefault(u, set()).add(_pth)
_weak = [f'{p_}: out {len(_out[p_])}, in {len(_in.get(p_, ()))}' for p_ in _pub if len(_out[p_]) < 3 or len(_in.get(p_, ())) < 3]
print('link graph: min out', min(len(v) for v in _out.values()), 'min in', min(len(_in.get(k, ())) for k in _pub))
if _weak: raise SystemExit('LINK GRAPH < 3:\n' + '\n'.join(_weak))
