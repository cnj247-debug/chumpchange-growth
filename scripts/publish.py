"""Turn an approved draft into a publish-ready page inside a checkout of the
live ChumpChange repo (LIVE_DIR). Only ADDS blog/<slug>.html, refreshes
blog/index.html, and appends the URL to sitemap.xml. The workflow then opens a
pull request; nothing goes live until Cassie merges it."""
import re, sys, glob, datetime, html as H
from common import *


def strip_draft(h):
    h = re.sub(r'\s*<meta name="robots" content="noindex,nofollow" data-draft="1">', "", h)
    h = re.sub(r'<div class="draft-bar" data-draft="1">.*?</div>\n?', "", h, flags=re.S)
    return h


def blog_index(live):
    posts = []
    for f in sorted(glob.glob(os.path.join(live, "blog", "*.html"))):
        if f.endswith("index.html"): continue
        t = open(f).read()
        title = H.unescape(re.search(r"<title>(.*?)</title>", t, re.S).group(1)) if "<title>" in t else os.path.basename(f)
        desc = re.search(r'<meta name="description" content="([^"]*)"', t)
        date = re.search(r'"datePublished": "([^"]+)"', t)
        posts.append((date.group(1) if date else "", os.path.basename(f), title, H.unescape(desc.group(1)) if desc else ""))
    posts.sort(reverse=True)
    items = "".join(f'<li><a href="{esc(fn)}"><strong>{esc(t)}</strong></a><br><small>{esc(d)}</small><p>{esc(ds)}</p></li>' for d, fn, t, ds in posts)
    tpl = open(os.path.join(ROOT, "templates", "blog-index.html")).read()
    return tpl.replace("{{ITEMS}}", items).replace("{{SITE}}", SITE).replace("{{COUNT}}", str(len(posts)))


def main():
    slug = (os.environ.get("SLUG") or (sys.argv[1] if len(sys.argv) > 1 else "")).strip().removesuffix(".html")
    live = os.environ.get("LIVE_DIR", "live")
    src = os.path.join(DRAFTS, slug + ".html")
    if not slug or not os.path.exists(src):
        sys.exit(f"draft not found: {src}. Available: {', '.join(os.path.basename(x) for x in glob.glob(DRAFTS + '/*.html'))}")
    os.makedirs(os.path.join(live, "blog"), exist_ok=True)
    open(os.path.join(live, "blog", slug + ".html"), "w").write(strip_draft(open(src).read()))
    open(os.path.join(live, "blog", "index.html"), "w").write(blog_index(live))
    sm = os.path.join(live, "sitemap.xml")
    if os.path.exists(sm):
        x = open(sm).read(); today = datetime.date.today().isoformat()
        for u in (f"{SITE}/blog/", f"{SITE}/blog/{slug}.html"):
            if f"<loc>{u}</loc>" not in x:
                x = x.replace("</urlset>", f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n</urlset>")
        open(sm, "w").write(x)
    d = load_json("drafts.json", {"drafts": []})
    for it in d["drafts"]:
        if it["slug"] == slug: it["status"] = "pr-opened"; it["published_request"] = now_iso()
    save_json("drafts.json", d)
    print(slug)


if __name__ == "__main__":
    main()
