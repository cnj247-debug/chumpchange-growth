"""Weekly SEO audit of chumpchange.win -> docs/data/audit.json"""
import json, re, urllib.parse, concurrent.futures as cf
from html.parser import HTMLParser
from common import *


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self._in_title = False; self.metas = []; self.links = []; self.h1 = []
        self._in_h1 = False; self._h1buf = ""; self.imgs = []; self.canon = None; self.lang = None
        self.jsonld = []; self._in_ld = False; self._ldbuf = ""; self.hreflang = []; self.h2 = 0

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "html": self.lang = a.get("lang")
        elif tag == "title": self._in_title = True
        elif tag == "meta": self.metas.append(a)
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower(): self.canon = a.get("href")
        elif tag == "a" and a.get("href"): self.links.append(a)
        elif tag == "h1": self._in_h1 = True; self._h1buf = ""
        elif tag == "h2": self.h2 += 1
        elif tag == "img": self.imgs.append(a)
        elif tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self._in_ld = True; self._ldbuf = ""

    def handle_endtag(self, tag):
        if tag == "title": self._in_title = False
        elif tag == "h1": self._in_h1 = False; self.h1.append(self._h1buf.strip())
        elif tag == "script" and self._in_ld: self._in_ld = False; self.jsonld.append(self._ldbuf)

    def handle_data(self, d):
        if self._in_title: self.title += d
        if self._in_h1: self._h1buf += d
        if self._in_ld: self._ldbuf += d

    def meta(self, key):
        for m in self.metas:
            if (m.get("name") or m.get("property") or "").lower() == key:
                return m.get("content")
        return None


def norm(u):
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path or "/", p.query, ""))


def check_link(u):
    s, final, h, _ = fetch(u, method="HEAD", timeout=15)
    if s in (0, 403, 405, 429, 400, 501) or s >= 500:
        s2, final2, h2, _ = fetch(u, timeout=20, max_bytes=20000,
                                  ua="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36")
        if s2: s, final, h = s2, final2, h2
    return u, s, final, h.get("error")


def main():
    host = urllib.parse.urlsplit(SITE).netloc
    issues = []

    def add(pri, area, page, problem, fix, detail=None):
        issues.append({"priority": pri, "area": area, "page": page, "problem": problem, "fix": fix, "detail": detail})

    # robots + sitemap
    rs, _, _, rb = fetch(SITE + "/robots.txt")
    robots = rb.decode("utf-8", "replace") if rs == 200 else ""
    if rs != 200:
        add("high", "Crawling", "/robots.txt", f"robots.txt returned {rs}", "Add a robots.txt at the site root with `User-agent: *`, `Allow: /` and `Sitemap: https://chumpchange.win/sitemap.xml`.")
    elif "sitemap:" not in robots.lower():
        add("medium", "Crawling", "/robots.txt", "robots.txt doesn't point to your sitemap", "Add the line `Sitemap: https://chumpchange.win/sitemap.xml` to robots.txt.")
    if re.search(r"^disallow:\s*/\s*$", robots, re.I | re.M):
        add("high", "Crawling", "/robots.txt", "robots.txt blocks the whole site (Disallow: /)", "Remove `Disallow: /` or Google can't index you.")
    ss, _, _, sb = fetch(SITE + "/sitemap.xml")
    sitemap_urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sb.decode("utf-8", "replace")) if ss == 200 else []
    if ss != 200:
        add("high", "Crawling", "/sitemap.xml", f"sitemap.xml returned {ss}", "Create sitemap.xml listing every public page and submit it in Google Search Console.")

    # crawl
    queue = [SITE + "/"] + sitemap_urls
    seen, pages, internal_links, external_links = set(), [], {}, {}
    while queue and len(pages) < CONFIG.get("max_pages", 40):
        u = norm(queue.pop(0))
        if u in seen: continue
        seen.add(u)
        s, final, h, b = fetch(u)
        ctype = h.get("Content-Type", h.get("content-type", ""))
        rec = {"url": u, "status": s, "bytes": len(b)}
        pages.append(rec)
        if s != 200 or "html" not in ctype:
            continue
        p = Page()
        try: p.feed(b.decode("utf-8", "replace"))
        except Exception: pass
        path = urllib.parse.urlsplit(u).path or "/"
        title = re.sub(r"\s+", " ", p.title).strip()
        desc = (p.meta("description") or "").strip()
        rec.update({"title": title, "title_len": len(title), "desc": desc, "desc_len": len(desc), "h1": p.h1,
                    "h2": p.h2, "canonical": p.canon, "lang": p.lang, "viewport": p.meta("viewport"),
                    "robots": p.meta("robots"), "og": {k: p.meta("og:" + k) for k in ("title", "description", "image", "url", "type")},
                    "twitter_card": p.meta("twitter:card"), "jsonld_types": [], "imgs": len(p.imgs)})
        # title
        if not title: add("high", "Titles", path, "Missing <title>", f"Add a unique title 30-60 characters with the main keyword, e.g. `<title>Free Sweeps Coins No Deposit · Chump Change</title>`.")
        elif len(title) > 60: add("medium", "Titles", path, f"Title is {len(title)} chars (Google cuts off ~60): “{title}”", "Trim to 30-60 characters and put the keyword first.")
        elif len(title) < 30: add("medium", "Titles", path, f"Title is only {len(title)} chars: “{title}”", "Stretch it to 30-60 characters with a keyword people actually search, e.g. “free sweeps coins”, “no deposit sweepstakes casino”.")
        # description
        if not desc: add("high", "Meta description", path, "Missing meta description", "Add `<meta name=\"description\" content=\"…\">` 70-160 characters that sells the click.")
        elif len(desc) > 160: add("low", "Meta description", path, f"Meta description is {len(desc)} chars (cut off after ~160)", "Trim to 70-160 characters.")
        elif len(desc) < 70: add("medium", "Meta description", path, f"Meta description only {len(desc)} chars: “{desc}”", "Expand to 70-160 characters with the keyword and a reason to click.")
        # h1
        h1s = [x for x in p.h1]
        if not h1s: add("high", "Headings", path, "No <h1> on the page", "Add one <h1> that states what the page is about with the main keyword.")
        elif len(h1s) > 1: add("low", "Headings", path, f"{len(h1s)} <h1> tags", "Keep one <h1> per page; make the others <h2>.", h1s)
        elif len(h1s[0]) < 12 or not re.search(r"[a-z]{4}", h1s[0].lower()):
            add("medium", "Headings", path, f"The <h1> is just “{h1s[0]}” — no keyword in it", "Put real words in the H1 (e.g. “Free Sweeps Coins: 67 Sweepstakes Casinos That Pay You to Sign Up”). Keep the neon logo as a styled span if you like the look.")
        # canonical
        if not p.canon: add("medium", "Canonical", path, "No canonical tag", f"Add `<link rel=\"canonical\" href=\"{u}\">` in <head> so Google knows the one true URL.")
        elif norm(urllib.parse.urljoin(u, p.canon)) != u: add("low", "Canonical", path, f"Canonical points somewhere else: {p.canon}", "Make sure that's on purpose; it tells Google not to index this URL.")
        # og/twitter
        miss = [k for k, v in rec["og"].items() if not v]
        if miss: add("low", "Social tags", path, "Missing Open Graph tags: " + ", ".join("og:" + m for m in miss), "Add the missing og: tags so Facebook/X previews look right.")
        if not rec["twitter_card"]: add("low", "Social tags", path, "Missing twitter:card", "Add `<meta name=\"twitter:card\" content=\"summary_large_image\">`.")
        if not p.meta("viewport"): add("high", "Mobile", path, "No mobile viewport meta tag", "Add `<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">`.")
        if not p.lang: add("low", "Basics", path, "No lang on <html>", "Use `<html lang=\"en\">`.")
        if (p.meta("robots") or "").lower().find("noindex") >= 0 and path not in ("/404.html",):
            add("high", "Indexing", path, "Page is set to noindex", "Remove the noindex robots meta if you want this page on Google.")
        # images
        noalt = [i.get("src") for i in p.imgs if not (i.get("alt") or "").strip() and (i.get("alt") is None)]
        if noalt: add("medium", "Images", path, f"{len(noalt)} image(s) with no alt text", "Add descriptive alt text (decorative images can use alt=\"\").", noalt[:10])
        # json-ld
        types = []
        for raw in p.jsonld:
            try:
                d = json.loads(raw)
                for it in (d if isinstance(d, list) else d.get("@graph", [d])):
                    types.append(it.get("@type"))
            except Exception:
                add("high", "Structured data", path, "JSON-LD block doesn't parse", "Fix the JSON syntax (test at https://validator.schema.org/).")
        rec["jsonld_types"] = types
        if not types:
            sug = {"/": "WebSite + Organization (and an ItemList of the casinos)", "/casinos.html": "ItemList of casinos", "/learn.html": "FAQPage or Article"}.get(path, "WebPage/Article")
            add("medium", "Structured data", path, "No structured data (JSON-LD)", f"Add a JSON-LD {sug} block so Google can show rich results.")
        if p.h2 == 0 and path not in ("/404.html", "/privacy.html", "/profile.html"):
            add("low", "Headings", path, "No <h2> subheadings in the HTML", "Use <h2> sections with keyword phrases (Google reads headings to understand the page).")
        # links
        for a in p.links:
            href = a["href"].strip()
            if href.startswith(("mailto:", "tel:", "javascript:", "#", "sms:")): continue
            full = urllib.parse.urljoin(u, href).split("#")[0]
            if not full.startswith("http"): continue
            if urllib.parse.urlsplit(full).netloc.lower() in (host, "www." + host):
                internal_links.setdefault(norm(full), set()).add(path)
                if norm(full) not in seen and full.endswith((".html", "/")): queue.append(full)
            else:
                external_links.setdefault(full, set()).add(path)
        if path != "/404.html" and len(b) > 0:
            pass

    # duplicate titles / descriptions
    by_title = {}
    for pg in pages:
        if pg.get("title"): by_title.setdefault(pg["title"], []).append(pg["url"])
    for t, us in by_title.items():
        if len(us) > 1: add("medium", "Titles", ", ".join(urllib.parse.urlsplit(x).path for x in us), f"Duplicate title “{t}”", "Give each page its own title.")

    # sitemap coverage
    crawled_ok = {pg["url"] for pg in pages if pg["status"] == 200 and pg.get("title") is not None}
    smap = {norm(x) for x in sitemap_urls}
    for u in sorted(crawled_ok - smap):
        if not u.endswith(("404.html", "/index.html")):
            add("low", "Crawling", urllib.parse.urlsplit(u).path, "Page is live but not in sitemap.xml", "Add it to sitemap.xml.")
    for u in sorted(smap):
        st = next((pg["status"] for pg in pages if pg["url"] == u), None)
        if st and st != 200: add("high", "Crawling", urllib.parse.urlsplit(u).path, f"Sitemap URL returns {st}", "Fix the page or remove it from sitemap.xml.")

    # 404 behaviour, https + www redirects
    s404, _, _, _ = fetch(SITE + "/this-page-should-not-exist-chump")
    if s404 == 200: add("medium", "Crawling", "/(missing pages)", "Missing pages return 200 instead of 404 (soft 404)", "Make sure 404.html is served with a 404 status.")
    sh, fh, _, _ = fetch(SITE.replace("https://", "http://") + "/")
    if sh == 200 and not fh.startswith("https://"): add("high", "Security", "/", "http:// doesn't redirect to https://", "Turn on 'Enforce HTTPS' in GitHub Pages settings.")
    sw, fw, hw, _ = fetch(SITE.replace("://", "://www.") + "/")
    if sw == 0 or not fw.startswith(SITE):
        add("low", "Crawling", "www", f"www.{host} doesn't redirect to {host} (status {sw or hw.get('error','no response')})", f"Add a CNAME DNS record at Namecheap: host `www` → `{CONFIG['github_owner']}.github.io`. GitHub Pages then redirects www to the apex automatically.")

    # big assets
    for img in ["assets/mascot-broke.jpg", "assets/art-banner.jpg", "style.css", "common.js"]:
        s, _, h, b = fetch(f"{SITE}/{img}")
        if s == 200 and len(b) > 70_000:
            add("low", "Speed", "/" + img, f"{img} is {len(b)//1024} KB", "Compress images to WebP (squoosh.app, free) and minify CSS/JS; faster pages rank better on phones." if img.endswith(".jpg") else "Minify it (free: toptal.com/developers/cssminifier or javascript-minifier.com).")

    # link checks: internal + external from HTML, plus casino links from the site data
    casinos = load_casinos()
    for c in casinos:
        if c.get("link"): external_links.setdefault(c["link"], set()).add("casino list (common.js): " + c["n"])
    targets = list(internal_links) + list(external_links)
    results = {}
    with cf.ThreadPoolExecutor(12) as ex:
        for u, s, final, err in ex.map(check_link, targets):
            results[u] = {"status": s, "final": final, "error": err}
    broken, blocked = [], []
    for u, r in results.items():
        src = sorted(internal_links.get(u) or external_links.get(u) or [])
        item = {"url": u, "status": r["status"], "error": r["error"], "found_on": src[:5]}
        if r["status"] in (404, 410) or (r["status"] == 0 and any(k in (r["error"] or "") for k in ("Name or service", "CERTIFICATE", "SSL", "nodename"))) or (r["status"] >= 500 and r["status"] != 503):
            broken.append(item)
        elif r["status"] in (0, 401, 403, 429, 503) or r["status"] >= 500:
            blocked.append(item)
    for bl in broken:
        internal = bl["url"] in internal_links
        add("high" if internal else "medium", "Broken links", ", ".join(bl["found_on"]) or "?", f"{'Internal' if internal else 'Outbound'} link is dead ({bl['status'] or ('SSL certificate error' if 'CERTIFICATE' in (bl['error'] or '') else bl['error'])}): {bl['url']}",
            ("The site's security certificate doesn't match this address, so visitors get a scary 'not secure' warning. Try the address without www (or the casino's current URL) and update it in common.js." if "CERTIFICATE" in (bl["error"] or "") or "SSL" in (bl["error"] or "") else "Fix or remove the link." + (" If it's a casino, check whether it shut down or moved and update common.js." if not internal else "")))

    pri = {"high": 0, "medium": 1, "low": 2}
    # merge identical problems that show up on several pages into one fix
    merged = {}
    for i in issues:
        k = (i["priority"], i["area"], i["problem"], i["fix"].replace(i["page"], "{page}") if i["area"] != "Canonical" else "canonical")
        if k in merged:
            merged[k]["pages"].append(i["page"])
        else:
            i["pages"] = [i["page"]]; merged[k] = i
    issues = list(merged.values())
    for i in issues:
        i["page"] = ", ".join(i["pages"])
        if i["area"] == "Canonical" and len(i["pages"]) > 1:
            i["fix"] = "Add a self-referencing canonical in each page's <head>, e.g. `<link rel=\"canonical\" href=\"https://chumpchange.win/casinos.html\">`. On index.html use `https://chumpchange.win/` so / and /index.html don't count as duplicate pages."
    impact = {"Crawling": 3, "Indexing": 3, "Security": 3, "Broken links": 2, "Titles": 2, "Headings": 2, "Canonical": 2, "Structured data": 1, "Meta description": 1}
    issues.sort(key=lambda i: (pri[i["priority"]], -impact.get(i["area"], 0), -len(i["pages"])))
    for n, i in enumerate(issues, 1): i["rank"] = n
    issues_sorted_placeholder = None
    score = max(0, 100 - sum({"high": 10, "medium": 4, "low": 1}[i["priority"]] for i in issues))
    out = {"generated": now_iso(), "site": SITE, "score": score, "pages_crawled": len(pages),
           "counts": {k: sum(1 for i in issues if i["priority"] == k) for k in pri},
           "links_checked": len(results), "broken_links": broken, "bot_blocked_links": blocked,
           "robots_txt": robots, "sitemap_urls": sitemap_urls, "pages": pages, "issues": issues,
           "note": "The site builds most casino cards with JavaScript, so this audit reads the raw HTML (what Google sees first) plus the casino links in common.js."}
    save_json("audit.json", out)
    hist = load_json("history.json", {}) or {}
    hist.setdefault("audit", []).append({"date": out["generated"][:10], "score": score, **out["counts"]})
    hist["audit"] = hist["audit"][-26:]
    save_json("history.json", hist)
    print(f"score {score}; {len(issues)} issues; {len(pages)} pages; {len(results)} links; {len(broken)} broken; {len(blocked)} bot-blocked")


if __name__ == "__main__":
    main()
