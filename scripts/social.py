"""Weekly social posts (Facebook, X, Pinterest) -> docs/data/social.json. Nothing is auto-posted."""
import json, random, datetime, re
from common import *

TAGS = "#sweepstakescasino #freesweepscoins #nodeposit #sidehustle #brokebutcute"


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
    a, b, c, d, e, f = (cs + cs)[:6]
    fb = [
        f"Y'all. {a['n']} is handing out {a['w']} just for signing up. No purchase, no catch, no bullshit. 🐵💸\n\nI keep every free sweeps bonus on one page so you don't have to dig: {SITE}/casinos.html\n\n18+ (21+ where required). Not in every state. Play for fun.",
        f"Broke-ass Monday challenge: grab free SC from 3 casinos before lunch.\n1️⃣ {b['n']}: {b['w']}\n2️⃣ {c['n']}: {c['w']}\n3️⃣ {d['n']}: {d['w']}\n\nFull list of 67 → {SITE}/casinos.html\nNo purchase necessary. Prizes not guaranteed.",
        f"Real talk: you don't need to buy a damn thing at a sweepstakes casino. Signup bonus + daily login + mail-in = free Sweeps Coins forever.\n\nNew to this? Rookie School explains it in 5 minutes: {SITE}/learn.html",
    ]
    x = [
        f"{a['n']} gives you {a['w']} free on signup. Zero purchase. I don't make the rules, I just find the free shit 🐵 {SITE}/casinos.html #sweepstakescasino",
        f"Free Sweeps Coins this week:\n• {b['n']}: {b['w']}\n• {e['n']}: {e['w']}\n• {f['n']}: {f['w']}\nAll 67 → {SITE}/casinos.html (18+, not all states)",
        f"Gold Coins = fun money. Sweeps Coins = the ones you can redeem. Stop buying packages, start stacking freebies. {SITE}/learn.html #freesweepscoins",
    ]
    pin = [
        {"title": f"Free Sweeps Coins: {a['n']} No Deposit Bonus ({a['w']})", "description": f"Get {a['w']} free at {a['n']} with no purchase necessary, plus 66 more sweepstakes casinos with free signup bonuses on Chump Change. 18+, not available in all states.", "board": "Free Sweeps Coins & No Deposit Bonuses", "link": f"{SITE}/casinos.html", "image_idea": "Chump mascot holding a phone with the bonus amount in big neon text"},
        {"title": "67 Sweepstakes Casinos With Free Signup Bonuses (No Purchase)", "description": "The broke girl's list of every social sweepstakes casino that gives free Sweeps Coins on signup, ranked by freeplay. Updated weekly.", "board": "Money Saving Hacks", "link": f"{SITE}/casinos.html", "image_idea": "Neon list graphic: top 5 casinos + free SC amounts"},
    ]
    return {"facebook": fb, "x": x, "pinterest": pin}


def main():
    casinos = load_casinos()
    prev = load_json("social.json", {}) or {}
    prev_ids = set(prev.get("casino_ids", []))
    cs = pick_casinos(casinos, prev_ids)
    week = datetime.date.today().isocalendar()[1]
    posts, used_ai = None, False
    if ai_available():
        facts = [{k: c.get(k) for k in ("n", "w", "daily", "speed", "cash", "note")} for c in cs]
        txt = ai_chat(VOICE, "Write this week's social posts promoting free signup bonuses on chumpchange.win.\nCasino facts (use ONLY these numbers): " + json.dumps(facts) +
                      f"\nLinks: {SITE}/casinos.html (main), {SITE}/learn.html (beginner guide). Every post: no purchase necessary + 18+ / not all states somewhere.\n"
                      'Return JSON {"facebook":[3 posts, 60-120 words each, emojis ok],"x":[3 posts, max 270 chars incl. link],'
                      '"pinterest":[2 objects {"title":"<=100 chars","description":"<=400 chars keyword-rich","board":"...","link":"...","image_idea":"..."}]}',
                      max_tokens=2200, temperature=0.9, want_json=True)
        j = parse_json_loose(txt)
        if j and j.get("facebook") and j.get("x"):
            posts, used_ai = j, True
            posts["x"] = [p if len(p) <= 280 else p[:277] + "…" for p in posts["x"]]
    if not posts:
        posts = templates(cs, week)
    out = {"generated": now_iso(), "week": week, "writer": "ai" if used_ai else "template", "hashtags": TAGS,
           "casino_ids": [c["id"] for c in cs], "posts": posts,
           "tips": ["Post on Facebook Tue-Thu evenings.", "Pin the Pinterest pins to 2 boards.", "Never post the exact same text twice on X."]}
    hist = prev.get("history", [])
    if prev.get("posts"): hist = ([{"week": prev.get("week"), "generated": prev.get("generated"), "posts": prev["posts"]}] + hist)[:6]
    out["history"] = hist
    save_json("social.json", out)
    print(f"social posts ({out['writer']}) for {', '.join(c['n'] for c in cs)}")


if __name__ == "__main__":
    main()
