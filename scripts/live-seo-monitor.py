#!/usr/bin/env python3
"""Check the LIVE site's crawl and AI-discovery surfaces and write a machine-readable report.

Built for the Grok bot (see docs/grok-bot/AGENT.md) and the weekly `seo-monitor` workflow.
scripts/seo-check.py validates the files in the repo; this script checks what crawlers
actually get from https://medicalbillingteam.com/ after deploy. Read-only, standard library only.

Usage:
  python3 scripts/live-seo-monitor.py                       check production, print a summary
  python3 scripts/live-seo-monitor.py --out report.json     also write the JSON report
  python3 scripts/live-seo-monitor.py --base http://localhost:8000
        fetch from another origin (e.g. `python3 -m http.server --directory .`) while still
        comparing canonicals against the production origin
  --summary FILE   append a Markdown summary (the workflow passes $GITHUB_STEP_SUMMARY)

Exit code 1 if any check FAILS. Warnings never fail the run.

Checks:
  - robots.txt, sitemap.xml, llms.txt, llms-full.txt and the IndexNow key file return 200
  - live robots.txt does not block the site for * or any listed AI crawler, and still names the sitemap
  - live robots.txt / sitemap URL set match the repo copies (drift = deploy lag or a failed Pages build)
  - every sitemap URL returns 200 without a redirect, has one canonical equal to itself, no noindex
    (meta or X-Robots-Tag), a <title>, a meta description, exactly one <h1> and JSON-LD that parses
  - the home page answers AI crawler user agents (GrokBot, GPTBot, ClaudeBot, PerplexityBot...) the
    same way it answers a browser, so a CDN or firewall isn't silently blocking them
  - slow pages (> 3 s server response) are flagged as warnings
"""
from html.parser import HTMLParser
from pathlib import Path
import argparse
import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "_build" / "config.json").read_text())
PROD = CFG["canonical_base"].rstrip("/")
BROWSER_UA = "Mozilla/5.0 (compatible; mbt-seo-monitor/1.0; +https://medicalbillingteam.com/)"
# Probe the home page with these. Real AI crawlers may also use other strings; this only shows
# whether the host treats these named agents differently from a browser.
PROBE_UAS = {
    "GrokBot": "Mozilla/5.0 (compatible; GrokBot/1.0; +https://x.ai)",
    "xAI-Grok": "Mozilla/5.0 (compatible; xAI-Grok/1.0; +https://x.ai)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ClaudeBot/1.0; +claudebot@anthropic.com",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot",
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
}
SLOW_SECONDS = 3.0


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url, ua=BROWSER_UA, tries=3):
    """Return (status, headers, body, seconds). Redirects are not followed."""
    last = (0, {}, "", 0.0)
    for i in range(tries):
        t0 = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Cache-Control": "no-cache"})
            with OPENER.open(req, timeout=30) as r:
                return r.status, dict(r.headers), r.read().decode("utf-8", "replace"), time.monotonic() - t0
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers or {}), e.read().decode("utf-8", "replace"), time.monotonic() - t0
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = (0, {}, str(e), time.monotonic() - t0)
            time.sleep(3 * (i + 1))
    return last


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.title, self.desc, self.h1, self.canon, self.robots, self.ld = "", None, 0, [], [], []
        self._in_title, self._ld = False, None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "link" and "canonical" in (a.get("rel") or "").split():
            self.canon.append(a.get("href") or "")
        elif tag == "meta" and (a.get("name") or "").lower() == "description":
            self.desc = a.get("content") or ""
        elif tag == "meta" and (a.get("name") or "").lower() in ("robots", "googlebot"):
            self.robots.append(a.get("content") or "")
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._ld = []

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._ld is not None:
            self._ld.append(data)

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._ld is not None:
            self.ld.append("".join(self._ld))
            self._ld = None


def robots_groups(text):
    """Parse robots.txt into {agent_lower: [(directive, value), ...]}."""
    groups, agents, last_was_agent = {}, [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not last_was_agent:
                agents = []
            agents.append(v.lower())
            groups.setdefault(v.lower(), [])
            last_was_agent = True
        else:
            last_was_agent = False
            for a in agents:
                groups.setdefault(a, []).append((k, v))
    return groups


def sitemap_urls(text):
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return [e.text.strip() for e in ET.fromstring(text).findall("s:url/s:loc", ns)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=PROD, help="origin to fetch from (default: production)")
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("--summary", help="append a Markdown summary to this file")
    args = ap.parse_args()
    base = args.base.rstrip("/")
    to_fetch = lambda u: base + u[len(PROD):] if u.startswith(PROD) else u

    fails, warns, pages = [], [], []
    F = lambda m: fails.append(m)
    W = lambda m: warns.append(m)

    # 1. Discovery files
    files = {}
    key = CFG.get("indexnow_key", "")
    for path in ["/robots.txt", "/sitemap.xml", "/llms.txt", "/llms-full.txt"] + ([f"/{key}.txt"] if key else []):
        st, hd, body, sec = fetch(base + path)
        files[path] = {"status": st, "bytes": len(body.encode()), "seconds": round(sec, 2)}
        if st != 200:
            F(f"{path} returned {st or 'no response'}")
        files[path]["_body"] = body if st == 200 else ""

    # 2. robots.txt rules and drift
    live_robots = files["/robots.txt"]["_body"]
    if live_robots:
        groups = robots_groups(live_robots)
        named = ["*"] + CFG.get("ai_training_crawlers", []) + CFG.get("ai_crawlers", [])
        for agent in named:
            rules = groups.get(agent.lower(), groups.get("*", []))
            if any(d == "disallow" and v.strip() == "/" for d, v in rules):
                F(f"robots.txt blocks the whole site for {agent}")
        if f"Sitemap: {PROD}/sitemap.xml".lower() not in live_robots.lower():
            F("robots.txt does not reference the sitemap")
        if live_robots.strip() != (ROOT / "robots.txt").read_text().strip():
            W("live robots.txt differs from the repo copy (deploy pending, or a failed Pages build)")

    # 3. Sitemap and drift
    urls = []
    if files["/sitemap.xml"]["_body"]:
        try:
            urls = sitemap_urls(files["/sitemap.xml"]["_body"])
        except ET.ParseError as e:
            F(f"sitemap.xml does not parse: {e}")
        repo_urls = set(sitemap_urls((ROOT / "sitemap.xml").read_text()))
        if urls and set(urls) != repo_urls:
            W(f"live sitemap differs from repo: {len(repo_urls - set(urls))} only in repo, {len(set(urls) - repo_urls)} only live")
        if not urls:
            F("sitemap.xml lists no URLs")

    # 4. Every sitemap URL
    for u in urls:
        st, hd, body, sec = fetch(to_fetch(u))
        rec = {"url": u, "status": st, "seconds": round(sec, 2), "issues": []}
        hdr = {k.lower(): v for k, v in hd.items()}
        if st != 200:
            rec["issues"].append(f"status {st}" + (f" -> {hdr.get('location')}" if hdr.get("location") else ""))
        else:
            p = Page(body)
            rec.update(title=p.title.strip(), title_len=len(p.title.strip()),
                       description_len=len(p.desc or ""), h1=p.h1, jsonld_blocks=len(p.ld))
            if p.canon != [u]:
                rec["issues"].append(f"canonical {p.canon or 'missing'}")
            if any("noindex" in r.lower() for r in p.robots) or "noindex" in hdr.get("x-robots-tag", "").lower():
                rec["issues"].append("noindex on a sitemap URL")
            if not p.title.strip():
                rec["issues"].append("missing <title>")
            if not p.desc:
                rec["issues"].append("missing meta description")
            if p.h1 != 1:
                rec["issues"].append(f"{p.h1} <h1> elements")
            for blk in p.ld:
                try:
                    json.loads(blk)
                except ValueError:
                    rec["issues"].append("JSON-LD does not parse")
                    break
            if not p.ld:
                rec["issues"].append("no JSON-LD")
            if rec["title_len"] > 70:
                W(f"{u}: title is {rec['title_len']} chars (may be truncated in results)")
            if rec["description_len"] > 170:
                W(f"{u}: meta description is {rec['description_len']} chars")
        if sec > SLOW_SECONDS:
            W(f"{u}: slow response ({sec:.1f}s)")
        for i in rec["issues"]:
            F(f"{u}: {i}")
        pages.append(rec)

    # 5. AI crawler user-agent probes on the home page
    probes = {}
    ref = fetch(base + "/")[0]
    for name, ua in PROBE_UAS.items():
        st = fetch(base + "/", ua=ua, tries=1)[0]
        probes[name] = st
        if st != ref:
            F(f"home page returns {st} to {name} but {ref} to a browser (CDN/firewall may be blocking it)")

    for f in files.values():
        f.pop("_body", None)
    report = {
        "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "origin": base, "canonical_origin": PROD,
        "result": "FAIL" if fails else "PASS",
        "counts": {"sitemap_urls": len(urls), "fails": len(fails), "warnings": len(warns)},
        "fails": fails, "warnings": warns, "files": files, "ai_crawler_probes": probes, "pages": pages,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2) + "\n")

    md = [f"## Live SEO monitor: {report['result']}", "",
          f"Checked {len(urls)} sitemap URLs on {base} at {report['checked_at']}.", ""]
    md += ["### Failures", ""] + [f"- {m}" for m in fails] + [""] if fails else ["No failures.", ""]
    md += ["### Warnings", ""] + [f"- {m}" for m in warns] + [""] if warns else []
    md += ["### AI crawler probes (home page status)", "", " · ".join(f"{k}: {v}" for k, v in probes.items()), ""]
    text = "\n".join(md)
    print(text)
    if args.summary:
        with open(args.summary, "a") as fh:
            fh.write(text + "\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
