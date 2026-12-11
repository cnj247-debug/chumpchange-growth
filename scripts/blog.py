"""Blog post writer -> docs/drafts/<slug>.html (DRAFT, noindex) + docs/data/drafts.json
Topic comes from $TOPIC (workflow input) or the top undrafted keyword topic.
Never touches the live site; publishing is a separate, manual workflow."""
import json, re, datetime
from common import *

SAFE_TAGS = r"</?(p|ul|ol|li|strong|em|b|i|a|h3|br|blockquote)( [^>]*)?>"
DISCLAIMER = "18+ (21+ where required). No purchase necessary. Void where prohibited; not available in every state. Sweeps Coins have no cash value until redeemed under each casino's rules, and prizes are never guaranteed. Play for fun, never chase losses. Some links are referral links, which help keep Chump Change free."


def clean(h):
    h = re.sub(r"<script.*?</script>", "", h or "", flags=re.S | re.I)
    h = re.sub(r"on\w+=\"[^\"]*\"", "", h)
    return re.sub(r"<(?!/?(p|ul|ol|li|strong|em|b|i|a|h3|br|blockquote)\b)[^>]+>", "", h)


def card(c):
    rel = "noopener sponsored" if c.get("aff") else "noopener"
    bits = [f"<li><b>Free on signup:</b> {esc(c.get('w') or '-')}</li>",
            f"<li><b>Daily freebie:</b> {esc(c.get('daily') or '-')}</li>",
            f"<li><b>Redeem speed:</b> {esc(c.get('speed') or '-')}" + (f" ({c['slow']}% of players report slow)" if c.get("slow") is not None else "") + "</li>",
            f"<li><b>Cash redeem minimum:</b> {esc(c.get('cash') or '-')}</li>"]
    if c.get("parent"): bits.append(f"<li><b>Run by:</b> {esc(c['parent'])}{' (' + esc(c['loc']) + ')' if c.get('loc') else ''}</li>")
    return (f'<div class="cc-card"><div class="cc-h"><h3>{esc(c["n"])}</h3><span class="tier">TIER {esc(c.get("t", "?"))}</span></div>'
            f'<ul>{"".join(bits)}</ul>' + (f'<p class="note">{esc(c["note"])}</p>' if c.get("note") else "") +
            f'<a class="btn" href="{esc(c["link"])}" target="_blank" rel="{rel}">Grab the {esc(c["n"])} bonus →</a></div>')


def fallback_article(topic, casinos, cmap):
    """Data-driven article with no AI, built only from facts on the live site."""
    c = cmap.get(topic.get("casino"))
    top = sorted([x for x in casinos if x.get("sc")], key=lambda x: -x["sc"])[:8]
    kws = topic.get("keywords", [])[:6]
    if c:
        n = c["n"]
        intent = topic.get("intent")
        intro = (f"<p>Look, I get it. You typed “{esc(kws[0] if kws else n)}” into Google because you want free Sweeps Coins without getting played. "
                 f"Same, babe. So here's the no-BS rundown on {esc(n)}, straight from the numbers I track on Chump Change.</p>")
        secs = [
            {"h2": f"What {n} gives you for free", "html": f"<p>Right now {esc(n)} lists <strong>{esc(c.get('w') or 'a signup bonus')}</strong> just for signing up. No purchase necessary. Their daily freebie rating is <strong>{esc(c.get('daily') or 'unknown')}</strong>, so you can keep stacking coins without spending a damn dime.</p>" + (f"<p>{esc(c['note'])}</p>" if c.get('note') else "")},
            {"h2": f"Is {n} legit?" if intent != "legit" else f"So… is {n} legit or nah?", "html": f"<p>{esc(n)} is run by <strong>{esc(c.get('parent') or 'a company that does not say much about itself')}</strong>{(' out of ' + esc(c['loc'])) if c.get('loc') else ''}. "
                f"Players rate its redemptions <strong>{esc(c.get('speed') or 'unknown')}</strong>{(', and about ' + str(c['slow']) + '% report slow payouts') if c.get('slow') is not None else ''}. "
                f"My rule: if a sweeps casino has a real company name, a public sweepstakes rules page and actual payouts, it's playing fair. Always read their terms before you get attached.</p>"},
            {"h2": f"How to redeem at {n}", "html": f"<p>The cash redemption minimum is <strong>{esc(c.get('cash') or 'listed in their terms')}</strong>{('; gift cards from ' + esc(c['gift'])) if c.get('gift') not in (None, '-', '') else ''}{('; crypto from ' + esc(c['crypto'])) if c.get('crypto') not in (None, '-', '') else ''}. "
                "Do your ID verification (KYC) early. Nothing's more annoying than hitting your minimum and then waiting on paperwork.</p><ul><li>Play through your SC as the rules require (usually 1x).</li><li>Verify your ID before you hit the minimum.</li><li>Redeem, then screenshot everything. Receipts or it didn't happen.</li></ul>"},
            {"h2": f"Stack more free SC: casinos like {n}", "html": "<p>One casino is chump change. Ten casinos is a strategy. Here are the biggest free-SC signups on my list right now:</p><ul>" + "".join(f"<li><strong>{esc(x['n'])}</strong>: {esc(x['w'])}</li>" for x in top if x['id'] != c['id'])[:4000] + '</ul><p>See all 67 on <a href="/casinos.html">the full casino list</a>.</p>'},
        ]
        faq = [
            {"q": f"Is {n} legit?", "a": f"{n} is operated by {c.get('parent') or 'the company named in its terms'} and lists a no-purchase-necessary sweepstakes model. Players rate its redemptions {c.get('speed') or 'varied'}. Read its official sweepstakes rules before playing."},
            {"q": f"Does {n} have a no deposit bonus?", "a": f"Yes. Chump Change currently lists {c.get('w') or 'a free signup bonus'} for new players, no purchase necessary. Offers change, so check the casino's site."},
            {"q": f"What is the minimum redemption at {n}?", "a": f"The cash redemption minimum listed on Chump Change is {c.get('cash') or 'set in the casino terms'}. You must verify your identity first."},
            {"q": f"Is {n} available in every state?", "a": "No. Sweepstakes casinos are not available in every state. Check the casino's terms for its current restricted states before signing up."},
        ]
        picks = [c] + [x for x in top if x["id"] != c["id"]][:3]
    else:
        intro = (f"<p>You searched “{esc(kws[0] if kws else topic['title'])}” because you're broke, bored, or both. Welcome home. "
                 "I run Chump Change, a free list of 67 sweepstakes casinos that hand out free Sweeps Coins just for signing up. Here's what actually matters.</p>")
        secs = [
            {"h2": "The biggest free Sweeps Coin signups right now", "html": "<ul>" + "".join(f"<li><strong>{esc(x['n'])}</strong>: {esc(x['w'])} (redeems {esc(x.get('speed', '?'))})</li>" for x in top) + "</ul>"},
            {"h2": "How sweepstakes casinos work (the 30-second version)", "html": "<p>You play with two coins. <strong>Gold Coins</strong> are just for fun and worth nothing. <strong>Sweeps Coins</strong> are the ones you can redeem for prizes once you meet the casino's rules. Because there's always a free way to get SC (signup bonus, daily login, mail-in request), it's legal in most states with no purchase necessary.</p>"},
            {"h2": "How not to be a chump about it", "html": "<ul><li>Never buy a package just to chase a bonus.</li><li>Verify your ID early so redemptions don't drag.</li><li>Check your state is allowed before signing up.</li><li>Grab daily login bonuses everywhere: they add up.</li></ul><p>Learn the rules in <a href=\"/learn.html\">Rookie School</a>.</p>"},
        ]
        faq = [
            {"q": "Are sweepstakes casinos free?", "a": "Yes. No purchase is ever necessary. You can get Sweeps Coins from signup bonuses, daily login bonuses and mail-in requests."},
            {"q": "Can you win real money at sweepstakes casinos?", "a": "Sweeps Coins can be redeemed for prizes, including cash, once you meet each casino's rules and verify your identity. Prizes are not guaranteed."},
            {"q": "Are sweepstakes casinos legal?", "a": "They are legal in most US states, but several states restrict them and the list changes. Always check the casino's terms."},
        ]
        picks = top[:4]
    return {"title": topic["title"], "meta_description": None, "intro_html": intro, "sections": secs, "faq": faq, "casino_ids": [p["id"] for p in picks]}


def ai_article(topic, casinos, cmap):
    c = cmap.get(topic.get("casino"))
    facts = [c] if c else []
    facts += sorted([x for x in casinos if x.get("sc") and (not c or x["id"] != c["id"])], key=lambda x: -x["sc"])[:8]
    facts = [{k: x.get(k) for k in ("id", "n", "w", "daily", "speed", "slow", "cash", "gift", "crypto", "parent", "loc", "note", "t")} for x in facts]
    prompt = (f"Write a full SEO blog article for chumpchange.win.\nTopic: {topic['title']}\nTarget keywords (from Google Autocomplete): {', '.join(topic.get('keywords', [])[:12])}\n"
              f"Casino facts you may use (ONLY these numbers, never make up others): {json.dumps(facts)}\n"
              "Rules: 900-1400 words. Helpful and honest first, sassy second. Use the main keyword in the first paragraph. "
              "Link internally with <a href=\"/casinos.html\">the casino list</a> and <a href=\"/learn.html\">Rookie School</a> at least once each. "
              "Never promise winnings. Mention no purchase necessary and that not every state is allowed.\n"
              'Return JSON: {"title": "<=60 chars, keyword first", "meta_description": "140-158 chars", "intro_html": "<p>..</p>", '
              '"sections": [{"h2": "...", "html": "<p>..</p><ul>..</ul>"}], "faq": [{"q": "...", "a": "plain text"}] (4-6 items), '
              '"casino_ids": ["ids from the facts to show as cards, max 4"]}. Allowed HTML: p, ul, ol, li, strong, em, a, h3, blockquote.')
    j = parse_json_loose(ai_chat(VOICE, prompt, max_tokens=4000, temperature=0.8, want_json=True))
    if not j or not j.get("sections"):
        return None
    j["intro_html"] = clean(j.get("intro_html"))
    for s in j["sections"]: s["html"] = clean(s.get("html"))
    j["casino_ids"] = [i for i in j.get("casino_ids", []) if i in cmap][:4] or ([c["id"]] if c else [])
    return j


def render(art, topic, slug, cmap, ai_used):
    title = (art.get("title") or topic["title"]).strip()
    page_title = title if len(title) <= 60 else title[:57].rsplit(" ", 1)[0] + "…"
    desc = art.get("meta_description") or (f"{title}: free Sweeps Coins, real numbers and no-BS advice from Chump Change. No purchase necessary." )
    desc = desc[:158]
    url = f"{SITE}/blog/{slug}.html"
    today = datetime.date.today().isoformat()
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in art.get("faq", [])]}
    art_ld = {"@context": "https://schema.org", "@type": "Article", "headline": page_title, "description": desc, "datePublished": today, "dateModified": today,
              "author": {"@type": "Person", "name": "Cassie", "url": SITE}, "publisher": {"@type": "Organization", "name": "Chump Change", "url": SITE, "logo": {"@type": "ImageObject", "url": f"{SITE}/apple-touch-icon.png"}},
              "mainEntityOfPage": url, "image": f"{SITE}/assets/mascot1.jpg"}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Chump Change", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
        {"@type": "ListItem", "position": 3, "name": page_title, "item": url}]}
    secs = "".join(f"<section><h2>{esc(s['h2'])}</h2>{s['html']}</section>" for s in art["sections"])
    cards = "".join(card(cmap[i]) for i in art.get("casino_ids", []) if i in cmap)
    faq = "".join(f"<details><summary>{esc(f['q'])}</summary><p>{esc(f['a'])}</p></details>" for f in art.get("faq", []))
    tpl = open(os.path.join(ROOT, "templates", "article.html")).read()
    rep = {"{{TITLE}}": esc(page_title), "{{H1}}": esc(title), "{{DESC}}": esc(desc), "{{URL}}": url, "{{DATE}}": today,
           "{{DATE_HUMAN}}": datetime.date.today().strftime("%B %-d, %Y"), "{{INTRO}}": art["intro_html"], "{{SECTIONS}}": secs,
           "{{CARDS}}": cards, "{{FAQ}}": faq, "{{DISCLAIMER}}": esc(DISCLAIMER), "{{SITE}}": SITE,
           "{{JSONLD}}": "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (art_ld, faq_ld, crumbs)),
           "{{WRITER}}": "AI draft" if ai_used else "Template draft"}
    for k, v in rep.items(): tpl = tpl.replace(k, v)
    tpl = re.sub(r'href="/(?!/)', f'href="{SITE}/', tpl)
    return tpl, page_title, desc


def main():
    casinos = load_casinos(); cmap = {c["id"]: c for c in casinos}
    kw = load_json("keywords.json", {}) or {}
    drafts = load_json("drafts.json", {"drafts": []}) or {"drafts": []}
    done = {d["topic_key"] for d in drafts["drafts"]}
    want = (os.environ.get("TOPIC") or "").strip()
    topic = None
    if want:
        low = want.lower()
        topic = next((t for t in kw.get("topics", []) if t["title"].lower() == low or t["key"] == low), None)
        if not topic:
            hit = next((c for c in casinos if c["n"].lower() in low), None)
            topic = {"key": "custom:" + slugify(want, 40), "title": want[:90], "casino": hit["id"] if hit else None,
                     "intent": "legit" if "legit" in low else "custom", "keywords": [low]}
    else:
        topic = next((t for t in kw.get("topics", []) if t["key"] not in done and t.get("intent") != "app"), None)
    if not topic:
        print("no topic available; run keywords first"); return
    art = ai_article(topic, casinos, cmap) if ai_available() else None
    ai_used = bool(art)
    if not art:
        art = fallback_article(topic, casinos, cmap)
    slug = slugify(art.get("title") or topic["title"])
    html_out, title, desc = render(art, topic, slug, cmap, ai_used)
    os.makedirs(DRAFTS, exist_ok=True)
    open(os.path.join(DRAFTS, slug + ".html"), "w").write(html_out)
    words = len(re.sub(r"<[^>]+>", " ", html_out).split())
    drafts["drafts"] = [d for d in drafts["drafts"] if d["slug"] != slug]
    drafts["drafts"].insert(0, {"slug": slug, "title": title, "description": desc, "topic_key": topic["key"], "keywords": topic.get("keywords", [])[:10],
                                "created": now_iso(), "status": "draft", "writer": "ai" if ai_used else "template", "words": words,
                                "file": f"drafts/{slug}.html", "live_url": f"{SITE}/blog/{slug}.html"})
    drafts["generated"] = now_iso()
    save_json("drafts.json", drafts)
    print(f"draft: {slug} ({words} words, {'AI' if ai_used else 'template'})")


if __name__ == "__main__":
    main()
