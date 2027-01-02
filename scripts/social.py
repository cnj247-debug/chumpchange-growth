"""Weekly social posts (Facebook, X, Pinterest) -> docs/data/social.json. Nothing is auto-posted."""
import json, random, datetime, re
from common import *
from wording import clean_copy, brand_names

TAGS = "#socialsweepstakes #freesweepscoins #freeplay #sidehustle"


def pick_casinos(casinos, prev_ids, k=6):
    ref = [c for c in casinos if c.get("aff") and re.search(r"\d", c.get("w") or "")]
    big = sorted([c for c in casinos if c.get("sc")], key=lambda c: -c["sc"])
    pool = [c for c in ref + big if c["id"] not in prev_ids] or ref + big
    out, seen = [], set()
    for c in pool:
        if c["id"] not in seen:
            out.append(c); seen.add(c["id"])
        if len(out) == k: break
    return out


def link_for(c):
    return f"{SITE}/casinos.html"


def templates(cs, week):
    footer = "\n\nNo purchase necessary. 18+ (21+ where required). Not available in every state. Play for fun."
    fb = [
        f"Looking for free Sweeps Coins? Compare sign-up offers and daily login rewards on Chump Change before you pick a site.\n\n{SITE}/casinos.html" + footer,
        f"Don't forget your daily free coins! Use the Today's Drops checklist to keep track of the ones you've already collected.\n\n{SITE}/drops.html" + footer,
        f"New to social sweepstakes? Gold Coins are for fun, and Sweeps Coins can be redeemed for prizes under each site's rules. Learn the basics in Rookie School.\n\n{SITE}/school.html" + footer,
    ]
    xx = [
        f"Compare free sign-up offers from social sweepstakes sites in one place: {SITE}/casinos.html (No purchase necessary. 18+, or 21+ where required. Not in every state.)",
        f"Keep track of your daily free coins with Today's Drops: {SITE}/drops.html (No purchase necessary. 18+, or 21+ where required. Not in every state.)",
        f"Gold Coins are for fun. Sweeps Coins can be redeemed for prizes under each site's rules. Learn more: {SITE}/school.html (18+, or 21+ where required.)",
    ]
    pin = [
        {"title": "Free Sweeps Coins: Compare Free Sign-Up Offers", "description": "Compare free sign-up offers and daily login rewards from social sweepstakes sites on Chump Change. No purchase necessary. 18+ (21+ where required). Not available in every state.", "board": "Free Sweeps Coins", "link": f"{SITE}/casinos.html", "image_idea": "Chump mascot with coins and the words Free Sweeps Coins"},
        {"title": "How Social Sweepstakes Sites Work: A Beginner's Guide", "description": "Learn the difference between Gold Coins and Sweeps Coins, how to collect daily free coins, and how to check if a site is available in your state at Chump Change.", "board": "Money Saving Hacks", "link": f"{SITE}/school.html", "image_idea": "Chump mascot pointing to a phone showing Chump Change"},
    ]
    return {"facebook": fb, "x": xx, "pinterest": pin}


def main():
    casinos = load_casinos()
    prev = load_json("social.json", {}) or {}
    prev_ids = set(prev.get("casino_ids", []))
    cs = pick_casinos(casinos, prev_ids)
    week = datetime.date.today().isocalendar()[1]
    posts, used_ai = None, False
    if ai_available():
        facts = [{k: c.get(k) for k in ("n", "w", "daily", "speed", "cash", "note")} for c in cs]
        txt = ai_chat(VOICE, "Write this week's social posts promoting free sign-up offers on chumpchange.win.\nCasino facts (use ONLY these numbers): " + json.dumps(facts) +
                      f"\nLinks: {SITE}/casinos.html (main), {SITE}/school.html (beginner guide). Every post: no purchase necessary + 18+ / not all states somewhere.\n"
                      'Return JSON {"facebook":[3 posts, 60-120 words each, emojis ok],"x":[3 posts, max 270 chars incl. link],'
                      '"pinterest":[2 objects {"title":"<=100 chars","description":"<=400 chars keyword-rich","board":"...","link":"...","image_idea":"..."}]}',
                      max_tokens=2200, temperature=0.9, want_json=True)
        j = parse_json_loose(txt)
        if j and j.get("facebook") and j.get("x"):
            posts, used_ai = j, True
            posts["x"] = [p if len(p) <= 280 else p[:277] + "…" for p in posts["x"]]
    names = brand_names(casinos)

    def clean_posts(v, key=""):
        if key == "link":
            if isinstance(v, str) and re.match(r"^https://(?:www\.)?chumpchange\.win(?:/|$|[?#])", v):
                return v
            return SITE
        if isinstance(v, str):
            return clean_copy(v, names, social=True)
        if isinstance(v, list):
            return [clean_posts(x, key) for x in v]
        if isinstance(v, dict):
            return {k: clean_posts(x, k) for k, x in v.items()}
        return v

    fallback = templates(cs, week)
    try:
        if posts:
            for platform in ("facebook", "x"):
                if not isinstance(posts.get(platform), list) or not all(isinstance(p, str) for p in posts[platform]):
                    raise ValueError("Invalid social posts")
            if not isinstance(posts.get("pinterest"), list) or not all(
                isinstance(p, dict) and all(isinstance(p.get(k), str) for k in ("title", "description", "board", "link", "image_idea"))
                for p in posts["pinterest"]
            ):
                raise ValueError("Invalid Pinterest posts")
            posts = clean_posts(posts)
            posts["x"] = [p if len(p) <= 280 else fallback["x"][i % 3] for i, p in enumerate(posts["x"])]
    except (AttributeError, TypeError, ValueError):
        posts, used_ai = None, False
    if not posts:
        posts = clean_posts(fallback)
    out = {"generated": now_iso(), "week": week, "writer": "ai" if used_ai else "template", "hashtags": TAGS,
           "casino_ids": [c["id"] for c in cs], "posts": posts,
           "tips": ["Post on Facebook Tue-Thu evenings.", "Pin the Pinterest pins to 2 boards.", "Never post the exact same text twice on X."]}
    hist = [dict(h, posts=clean_posts(h.get("posts", {}))) for h in prev.get("history", [])]
    prev = dict(prev, posts=clean_posts(prev.get("posts", {})))
    if prev.get("posts"): hist = ([{"week": prev.get("week"), "generated": prev.get("generated"), "posts": prev["posts"]}] + hist)[:6]
    out["history"] = hist
    save_json("social.json", out)
    print(f"social posts ({out['writer']}) for {', '.join(c['n'] for c in cs)}")


if __name__ == "__main__":
    main()
