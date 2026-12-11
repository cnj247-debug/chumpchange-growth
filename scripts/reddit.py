"""Every-2-days Reddit question finder -> docs/data/reddit.json
Finds questions where the Chump Change directory genuinely helps and drafts a
reply for Cassie to post BY HAND. This script never posts anything."""
import json, re, time, base64, urllib.parse, xml.etree.ElementTree as ET, datetime
from common import *

QUESTION = re.compile(r"\?|^(is|are|any|which|what|how|where|who|does|do|can|should|best|recommend|looking for|need|help)\b|\b(recommend|suggestions?|worth it|legit|any good)\b", re.I)
RELEVANT = re.compile(r"sweep|social casino|free sc|\bsc\b|gold coins|no deposit|signup bonus|sign up bonus|redeem|chumba|pulsz|stake\.us|mcluck|wow vegas|crown coins|myprize|modo|zula|sportzino|luckyland|realprize|fortune|spinquest|lonestar|legendz", re.I)
STOP = re.compile(r"\b(nsfw|onlyfans|sportsbook only|lottery numbers)\b", re.I)


def classify(t):
    t = t.lower()
    if re.search(r"legit|scam|safe|trust|real\b", t): return "legit"
    if re.search(r"redeem|cash ?out|withdraw|payout|paid|kyc|verify", t): return "redeem"
    if re.search(r"no deposit|free sc|free coins|sign ?up|bonus|promo|code|referral", t): return "nodeposit"
    if re.search(r"best|which|recommend|list|new|good", t): return "list"
    if re.search(r"legal|state|alabama|texas|florida|georgia|california|new york", t): return "legal"
    return "general"


TEMPLATES = {
    "legit": "Real talk: the ones I trust are the ones with a clear sweepstakes rules page, a US/registered company behind them, and actual redemption proof from players. I keep a free list of 67 sweeps casinos with who owns each one, min redemption, and how fast they pay: https://chumpchange.win/casinos.html (it's my site, no purchase needed for any of it). Whatever you pick, do KYC early so your first redeem isn't a damn waiting game.",
    "redeem": "Most sweeps casinos make you verify ID (KYC) before your first redemption, and the minimum is usually 50-100 SC for cash. Do the verification BEFORE you hit the minimum so you're not stuck waiting. I track min redemption + payout speed for each site here if it helps: https://chumpchange.win/casinos.html (my site, free, no signup).",
    "nodeposit": "You don't have to spend a dime: almost every sweeps casino gives free SC just for signing up + daily login bonuses, and they all have a free mail-in (AMOE) option by law. I keep a free list of the no-deposit signup bonuses, sorted by how much free SC you get: https://chumpchange.win/casinos.html (full disclosure, it's my site; some links are referrals). Stack the free ones and never chase losses.",
    "list": "Depends what you care about: free SC on signup, fast redemptions, or daily bonuses. I made a free directory of 67 sweeps casinos you can sort by free SC and rating: https://chumpchange.win/casinos.html (my site, some links are referrals, nothing to buy). Check the restricted-states list before you sign up anywhere.",
    "legal": "Sweeps casinos are legal in most states because no purchase is necessary, but a bunch of states block them (CA, NY, NJ, MI, WA, NV, ID, MT, CT and more, and the list keeps changing). Each site's terms list the restricted states. I keep a running list on https://chumpchange.win/learn.html (my site, free). Double check the casino's own rules before you play.",
    "general": "If you're into sweeps casinos, I keep a free list of 67 of them with their no-deposit signup bonuses, min redemption and payout speed: https://chumpchange.win/casinos.html (my site, some links are referrals, nothing to buy). Hope it helps!",
}


def search_links():
    subs = CONFIG["subreddits"]
    out = []
    for q in CONFIG["reddit_queries"]:
        out.append({"label": f"All of Reddit: “{q}” (newest)", "url": "https://www.reddit.com/search/?" + urllib.parse.urlencode({"q": q, "sort": "new", "t": "week"})})
    for s in subs:
        out.append({"label": f"r/{s} newest posts", "url": f"https://www.reddit.com/r/{s}/new/"})
    return out


def from_listing(j):
    res = []
    for ch in (j or {}).get("data", {}).get("children", []):
        d = ch.get("data", {})
        res.append({"id": d.get("name") or d.get("id"), "title": d.get("title", ""), "body": (d.get("selftext") or "")[:1200],
                    "sub": d.get("subreddit"), "url": "https://www.reddit.com" + d.get("permalink", ""),
                    "created": d.get("created_utc"), "comments": d.get("num_comments"), "score": d.get("score"),
                    "locked": d.get("locked"), "over_18": d.get("over_18")})
    return res


def from_atom(b):
    res = []
    try:
        root = ET.fromstring(b)
    except Exception:
        return res
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for e in root.findall("a:entry", ns):
        link = e.find("a:link", ns)
        url = link.get("href") if link is not None else ""
        cat = e.find("a:category", ns)
        upd = (e.findtext("a:updated", default="", namespaces=ns) or e.findtext("a:published", default="", namespaces=ns))
        try: ts = datetime.datetime.fromisoformat(upd.replace("Z", "+00:00")).timestamp()
        except Exception: ts = None
        body = re.sub(r"<[^>]+>", " ", e.findtext("a:content", default="", namespaces=ns) or "")
        res.append({"id": e.findtext("a:id", default=url, namespaces=ns), "title": e.findtext("a:title", default="", namespaces=ns),
                    "body": re.sub(r"\s+", " ", body)[:1200], "sub": cat.get("term") if cat is not None else None, "url": url,
                    "created": ts, "comments": None, "score": None})
    return res


class Reddit:
    def __init__(self):
        self.mode = None; self.errors = []; self.token = None
        cid, sec = os.environ.get("REDDIT_CLIENT_ID"), os.environ.get("REDDIT_CLIENT_SECRET")
        if cid and sec:
            s, _, _, b = fetch("https://www.reddit.com/api/v1/access_token", method="POST", ua=UA_REDDIT,
                               headers={"Authorization": "Basic " + base64.b64encode(f"{cid}:{sec}".encode()).decode(),
                                        "Content-Type": "application/x-www-form-urlencoded"}, data=b"grant_type=client_credentials")
            if s == 200:
                self.token = json.loads(b).get("access_token"); self.mode = "oauth"
            else:
                self.errors.append(f"oauth token {s}")

    def get(self, path, params):
        qs = urllib.parse.urlencode(params)
        if self.token:
            s, j = get_json(f"https://oauth.reddit.com{path}?{qs}", ua=UA_REDDIT, headers={"Authorization": f"bearer {self.token}"})
            if s == 200: return from_listing(j)
            self.errors.append(f"oauth {path} {s}")
        s, j = get_json(f"https://www.reddit.com{path}.json?{qs}&raw_json=1", ua=UA_REDDIT)
        if s == 200 and j:
            self.mode = self.mode or "json"; return from_listing(j)
        self.errors.append(f"json {path} {s}")
        time.sleep(2)
        s, _, _, b = fetch(f"https://www.reddit.com{path}.rss?{qs}", ua=UA_REDDIT)
        if s == 200 and b.strip().startswith(b"<?xml"):
            self.mode = self.mode or "rss"; return from_atom(b)
        self.errors.append(f"rss {path} {s}")
        return None


def main():
    rd = Reddit()
    posts, ok_calls, calls = {}, 0, 0
    jobs = [(f"/r/{s}/search", {"q": q, "restrict_sr": "1", "sort": "new", "t": "month", "limit": "50"}) for s in CONFIG["subreddits"][:3] for q in ["free OR bonus OR legit OR best OR redeem OR \"no deposit\""]]
    jobs += [(f"/r/{s}/new", {"limit": "75"}) for s in CONFIG["subreddits"]]
    jobs += [("/search", {"q": q, "sort": "new", "t": "week", "limit": "50"}) for q in CONFIG["reddit_queries"]]
    for path, params in jobs:
        calls += 1
        res = rd.get(path, params)
        if res is None:
            if calls >= 3 and ok_calls == 0:
                log("Reddit is blocking this runner; stopping early"); break
            continue
        ok_calls += 1
        for p in res: posts.setdefault(p["id"], p)
        time.sleep(2.2)

    now = time.time()
    prev = load_json("reddit.json", {}) or {}
    seen = set(prev.get("seen_ids", []))
    threads = []
    for p in posts.values():
        text = p["title"] + " " + p["body"]
        if p.get("over_18") or p.get("locked") or STOP.search(text): continue
        if not QUESTION.search(p["title"]): continue
        if not RELEVANT.search(text): continue
        if p["created"] and now - p["created"] > 21 * 86400: continue
        p["type"] = classify(text)
        p["age_days"] = round((now - p["created"]) / 86400, 1) if p["created"] else None
        p["new"] = p["id"] not in seen
        p["fit"] = (3 if re.search(r"list|which|best|recommend|no deposit|free sc|legit", text, re.I) else 1) + (2 if (p.get("comments") or 0) < 10 else 0)
        threads.append(p)
    threads.sort(key=lambda p: (-p["fit"], p["age_days"] or 99))
    threads = threads[:25]

    used_ai = False
    if threads and ai_available():
        payload = [{"i": i, "sub": t["sub"], "title": t["title"], "body": t["body"][:600]} for i, t in enumerate(threads)]
        txt = ai_chat(VOICE + " You're writing Reddit comments. Be genuinely helpful FIRST, answer the actual question in 2-5 sentences, "
                      "sound like a real person not an ad, tone the cussing down a notch for Reddit. Only mention https://chumpchange.win/casinos.html "
                      "if it truly helps, and when you do, disclose 'it's my site'. No emojis spam, no hype.",
                      "Write one reply per thread. Return JSON {\"replies\":[{\"i\":0,\"reply\":\"...\"}]}.\n" + json.dumps(payload)[:14000],
                      max_tokens=3000, temperature=0.7, want_json=True)
        j = parse_json_loose(txt)
        for r in (j or {}).get("replies", []):
            try:
                threads[int(r["i"])]["reply"] = r["reply"]; used_ai = True
            except Exception: pass
    for t in threads:
        t.setdefault("reply", TEMPLATES[t["type"]])

    status = "ok" if ok_calls else "blocked"
    out = {"generated": now_iso(), "status": status, "mode": rd.mode, "calls": calls, "ok_calls": ok_calls,
           "errors": rd.errors[:12], "ai_replies": used_ai, "threads": threads,
           "search_links": search_links(), "templates": TEMPLATES,
           "seen_ids": list(seen | {t["id"] for t in threads})[-600:],
           "rules": "Post by hand only. Read each subreddit's rules first (many ban self-promo links; then answer without the link). Never post the same text twice. Disclose it's your site."}
    if status == "blocked":
        out["blocked_note"] = ("Reddit refused anonymous requests from this server (" + ", ".join(rd.errors[:3]) + "). "
                               "Reddit blocks most cloud/datacenter IPs. The one-tap search links below still work on your phone, and the reply templates are ready to paste. "
                               "Optional fix: add REDDIT_CLIENT_ID + REDDIT_CLIENT_SECRET repo secrets (free 'script' app at reddit.com/prefs/apps) and the bot switches to the official API.")
    save_json("reddit.json", out)
    print(f"status={status} mode={rd.mode} ok_calls={ok_calls}/{calls} posts={len(posts)} questions={len(threads)}")


if __name__ == "__main__":
    main()
