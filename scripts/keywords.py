"""Weekly keyword + topic finder using Google Autocomplete (free, no key).
No search volumes: there is no free source, so every idea says volume: unknown."""
import json, re, time, urllib.parse, collections, random
from common import *

MODS = ["legit", "review", "no deposit bonus", "promo code", "free sweeps coins"]
GENERIC = ["sweepstakes casino", "sweepstakes casinos", "free sweeps coins", "free sc", "sweeps coins",
           "no deposit sweepstakes casino", "social casino", "sweepstakes casino no deposit bonus",
           "best sweepstakes casino", "new sweepstakes casinos", "sweepstakes casino real money",
           "sweepstakes casino redeem", "fastest paying sweepstakes casino", "sweepstakes casino list",
           "sweepstakes casinos in alabama", "sweepstakes casinos in texas", "sweepstakes casinos in florida",
           "is sweepstakes casino legal", "how do sweepstakes casinos work", "gold coins vs sweeps coins",
           "sweepstakes casino daily bonus", "sweepstakes casino app", "free spins no deposit sweepstakes"]


AMBIGUOUS = {"baba", "modo", "spree", "joya", "dara", "rolla", "coinz", "upup", "pickem", "lonestar", "clubs", "novig",
             "stackr", "courtside", "rebet", "shuffle", "stake", "yaycasino", "newluck", "dogghouse", "crazycoins", "cardcrush",
             "luckyhands", "legendz", "mojogo", "casinio", "jackpotgo", "luckyrush", "fortunewins", "slothub", "spinquest", "realprize"}
CONTEXT = r"casino|sweep|\bsc\b|\bgc\b|coins?\b|spins|slots|no deposit|reddit|bonus|legit|redeem|cash ?out|payout|referral|sign ?up|login"
JUNK = r"adhesive|shoe|car wash|alibaba|ali baba|delivery|\bnz\b|\buk\b|canada|australia|first order|restaurant|pizza|hotel|lottery ticket"


def suggest(q):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "hl": "en", "gl": "us", "q": q})
    for i in range(3):
        s, j = get_json(url)
        if s == 200 and j:
            return [x for x in j[1] if isinstance(x, str)]
        time.sleep(2 + i * 3)
    return []


INTENTS = [
    ("legit", r"\b(legit|scam|safe|real|trusted|fake)\b", "Is {c} legit? Honest review", "People want to know if {c} is legit before they hand over their info. A straight-talk answer with real payout details wins this click."),
    ("promo", r"\b(promo|code|coupon|referral|invite)\b", "{c} promo code & free sweeps coins", "Searchers want a code right now. Your referral link + what the signup bonus really is answers it."),
    ("nodeposit", r"\b(no deposit|free sc|free sweeps|free coins|sign ?up bonus|welcome bonus|free spins)\b", "{c} no deposit bonus: how to get it", "No-deposit intent is exactly what your directory is for."),
    ("redeem", r"\b(redeem|redemption|cash ?out|withdraw|payout|paypal|how long)\b", "How to redeem at {c} (and how fast it pays)", "Payout questions come from players already signed up; they trust whoever answers clearly."),
    ("review", r"\b(review|reviews|reddit|vs|compared|complaints|rating)\b", "{c} review: the good, the bad, the broke", "Review searches are high-intent comparison traffic."),
    ("app", r"\b(app|download|apk|login|ios|android)\b", "{c} app & login guide", "Navigational searches; lower value but easy to rank."),
    ("states", r"\b(state|states|legal|alabama|texas|florida|california|new york|georgia)\b", "Where is {c} legal? States list", "Legality-by-state is a top worry and you already track restricted states."),
]

GENERIC_TOPICS = [
    ("nodeposit", r"no deposit|free sc|free sweeps|free coins|free spins|sign ?up", "Every sweepstakes casino with a no deposit bonus (updated list)"),
    ("best", r"\bbest\b|\btop\b|fastest|highest|new\b", "Best new sweepstakes casinos this month (ranked by free SC)"),
    ("redeem", r"redeem|cash ?out|real money|paypal|payout|withdraw", "Sweepstakes casinos that actually pay out: redemption guide"),
    ("legal", r"legal|states|alabama|texas|florida|georgia|california|near me", "Are sweepstakes casinos legal in your state? (2026 list)"),
    ("howto", r"how|what|work|gold coins|vs|explained", "How sweepstakes casinos work (Gold Coins vs Sweeps Coins, explained)"),
    ("daily", r"daily|login bonus|every day|mail.?in|amoe|postal", "Free daily Sweeps Coins: login bonuses + mail-in (AMOE) guide"),
]


def main():
    casinos = load_casinos()
    names = []
    for c in casinos:
        n = re.sub(r"\s+(casino|cards)$", "", c["n"], flags=re.I) if c["n"].lower() not in ("sweepstakescasino",) else c["n"]
        names.append((c, c["n"].lower() if len(n) < 4 else n.lower()))
    raw = collections.OrderedDict()
    seeds = [(None, g) for g in GENERIC]
    for c, n in names:
        for m in MODS:
            seeds.append((c, f"{n} {m}"))
    log(len(seeds), "seeds")
    cache = os.environ.get("KW_RAW_CACHE")
    if cache and os.path.exists(cache):
        raw = collections.OrderedDict(json.load(open(cache))); seeds_to_run = []
    else:
        seeds_to_run = seeds
    for i, (c, q) in enumerate(seeds_to_run):
        for sug in suggest(q):
            raw.setdefault(sug.lower(), {"q": sug.lower(), "seed": q, "casino": c["id"] if c else None})
        time.sleep(0.35 + random.random() * 0.3)
        if i % 50 == 0: log(i, "/", len(seeds), len(raw), "suggestions")

    if cache and seeds_to_run:
        json.dump(list(raw.items()), open(cache, "w"))
    learn = fetch(SITE + "/learn.html")[3].decode("utf-8", "replace").lower()
    prev = load_json("keywords.json", {}) or {}
    prev_q = {k["q"] for k in prev.get("keywords", [])}
    drafted = {d.get("topic_key") for d in (load_json("drafts.json", {}) or {}).get("drafts", [])}

    # keep only suggestions that still mention the casino (or a sweeps term) -> drop junk like "legit vs legitimate"
    keep = []
    cmap = {c["id"]: (c, n) for c, n in names}
    for k in raw.values():
        q = k["q"]
        if k["casino"]:
            c, n = cmap[k["casino"]]
            full = c["n"].lower()
            if not any(x.replace(" ", "") in q.replace(" ", "") for x in {n, full}):
                continue
            if (c["id"] in AMBIGUOUS or len(n) <= 5) and not re.search(CONTEXT, q):
                continue
            if re.search(JUNK, q):
                continue
        elif not re.search(r"sweep|social casino|\bfree sc\b|gold coin|casino", q):
            continue
        k["new"] = q not in prev_q
        k["volume"] = "unknown"
        keep.append(k)

    topics = {}
    for k in keep:
        q = k["q"]
        if k["casino"]:
            c, n = cmap[k["casino"]]
            for key, rx, title, why in INTENTS:
                if re.search(rx, q):
                    tk = f"{c['id']}:{key}"
                    t = topics.setdefault(tk, {"key": tk, "casino": c["id"], "casino_name": c["n"], "intent": key,
                                                "title": title.format(c=c["n"]), "why": why.format(c=c["n"]), "keywords": [], "bonus": c.get("w")})
                    t["keywords"].append(q)
                    break
        else:
            for key, rx, title in GENERIC_TOPICS:
                if re.search(rx, q):
                    tk = f"general:{key}"
                    t = topics.setdefault(tk, {"key": tk, "casino": None, "casino_name": None, "intent": key, "title": title,
                                                "why": "Broad money keyword for the whole directory; one strong hub page can pull long-tail traffic for all 67 casinos.", "keywords": []})
                    t["keywords"].append(q)
                    break
    for t in topics.values():
        t["keywords"] = sorted(set(t["keywords"]))
        # score = autocomplete breadth (how many distinct suggestions Google offered), not volume
        aff_bonus = 3 if (t["casino"] and cmap[t["casino"]][0].get("aff")) else 0
        intent_w = {"legit": 3, "nodeposit": 3, "promo": 3, "redeem": 2, "review": 2, "states": 2, "best": 3, "legal": 2, "howto": 1, "daily": 2, "app": 0}.get(t["intent"], 1)
        covered = bool(t["casino_name"] and t["casino_name"].lower() in learn and t["intent"] in ("redeem", "howto"))
        t["score"] = len(t["keywords"]) * 2 + intent_w * 2 + aff_bonus - (5 if covered else 0)
        t["has_referral"] = bool(aff_bonus)
        t["already_drafted"] = t["key"] in drafted
        t["volume"] = "unknown"
        t["slug"] = slugify(t["title"])
        if aff_bonus: t["why"] += " You have a referral link for this one, so traffic can actually pay you."
    ranked = sorted(topics.values(), key=lambda t: -t["score"])

    ai_note = None
    if ai_available() and ranked:
        txt = ai_chat("You are an SEO strategist for a sweepstakes casino bonus directory. Reply with JSON only.",
                      "Here are blog topic clusters built from real Google Autocomplete suggestions (no volume data exists, never invent volumes). "
                      "Pick the 5 best quick wins for a brand-new, low-authority site and give a one-sentence reason each. "
                      'Return {"picks":[{"key":"...","reason":"..."}]}.\n' + json.dumps([{k: t[k] for k in ("key", "title", "keywords")} for t in ranked[:40]])[:12000],
                      max_tokens=800, temperature=0.3, want_json=True)
        j = parse_json_loose(txt)
        if j and j.get("picks"):
            ai_note = j["picks"]
            for p in j["picks"]:
                for t in ranked:
                    if t["key"] == p.get("key"): t["ai_pick"] = p.get("reason")

    out = {"generated": now_iso(), "seeds": len(seeds), "suggestions": len(keep),
           "new_this_week": sum(1 for k in keep if k["new"]), "volume_note": "Search volume: unknown. Google Autocomplete only shows that people DO search these, not how many. No free source gives real volumes, so none are invented here.",
           "topics": ranked, "ai_picks": ai_note, "keywords": keep}
    save_json("keywords.json", out)
    print(f"{len(seeds)} seeds -> {len(keep)} keywords -> {len(ranked)} topics")


if __name__ == "__main__":
    main()
