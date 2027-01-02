"""Shared helpers for the Chump Change growth bot. Python stdlib only, so the
GitHub Actions runner needs no pip install."""
import json, os, re, sys, time, urllib.request, urllib.error, urllib.parse, datetime, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "data")
DRAFTS = os.path.join(ROOT, "docs", "drafts")
CONFIG = json.load(open(os.path.join(ROOT, "config.json")))
SITE = CONFIG["site"].rstrip("/")
UA_BROWSER = "Mozilla/5.0 (compatible; ChumpChangeGrowthBot/1.0; +https://chumpchange.win)"
UA_REDDIT = "script:chumpchange-growth:v1.0 (by /u/chumpchangewin; +https://chumpchange.win)"

VOICE = (
    "You write as Cassie, the founder of Chump Change (chumpchange.win), a FREE directory "
    "of social sweepstakes sites and their free Sweeps Coin (SC) signup offers. Voice: bold, sassy, funny. "
    "Short punchy sentences, real talk, Southern charm. Always honest: no purchase necessary, prizes are not guaranteed, not "
    "available in every state, 18+ (21+ where required), play for fun, never chase losses. Never claim guaranteed "
    "winnings, never invent numbers. Only use coin amounts given to you in the data. "
    "Never use these words or their variations: bet, wager, gamble, bonus, casino, deposit, withdraw, cash out, win cash, payout, real casino. "
    "Never state dollar values for Sweeps Coins. Use social games site, social sweepstakes site, free coins, offers, and redeem prizes instead."
)


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(*a):
    print(*a, file=sys.stderr, flush=True)


class _CI(dict):
    """Case-insensitive header lookup (servers differ on Content-Type vs Content-type)."""
    def __init__(self, h=None):
        super().__init__({k.lower(): v for k, v in dict(h or {}).items()})
    def get(self, k, default=None):
        return super().get(k.lower(), default)
    def __getitem__(self, k):
        return super().__getitem__(k.lower())


def _ci(h):
    return _CI(h)


def fetch(url, timeout=20, ua=UA_BROWSER, method="GET", headers=None, data=None, max_bytes=5_000_000):
    """Return (status, final_url, headers, body_bytes). Never raises for HTTP errors."""
    h = {"User-Agent": ua, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.8"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h, method=method, data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(max_bytes) if method != "HEAD" else b""
            return r.status, r.geturl(), _ci(r.headers), body
    except urllib.error.HTTPError as e:
        try:
            body = e.read(200_000)
        except Exception:
            body = b""
        return e.code, url, _ci(e.headers), body
    except Exception as e:
        return 0, url, {"error": f"{type(e).__name__}: {e}"}, b""


def get_json(url, **kw):
    s, _, _, b = fetch(url, **kw)
    if s != 200:
        return s, None
    try:
        return s, json.loads(b.decode("utf-8", "replace"))
    except Exception:
        return s, None


def save_json(name, obj):
    os.makedirs(DATA, exist_ok=True)
    p = os.path.join(DATA, name)
    with open(p, "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    log("wrote", p)
    return p


def load_json(name, default=None):
    p = os.path.join(DATA, name)
    try:
        return json.load(open(p))
    except Exception:
        return default


def slugify(s, n=70):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:n].rstrip("-")


def esc(s):
    return html.escape(str(s or ""), quote=True)


# ---------- casino data pulled live from the site ----------

def load_casinos():
    """Pull the casino list straight from chumpchange.win/common.js so the bot
    always matches what is live. Returns list of dicts with id, n, w, sc, url, aff."""
    s, _, _, b = fetch(CONFIG["casino_data_url"])
    if s != 200:
        log("could not load casino data", s)
        return []
    js = b.decode("utf-8", "replace")
    if js.lstrip().startswith("["):
        try:
            rows = json.loads(js)
        except ValueError:
            log("could not parse casino data")
            return []
        out, seen = [], set()
        for row in rows:
            if not isinstance(row, dict) or not row.get("id") or row["id"] in seen:
                continue
            c = dict(row)
            c["aff"] = c.get("affiliate") or c.get("aff") or ""
            c["link"] = c["aff"] or c.get("url", "")
            out.append(c)
            seen.add(c["id"])
        return out
    aff = dict(re.findall(r'"([a-z0-9]+)":\s*\'([^\']*)\'', js))
    out = []
    for m in re.finditer(r'\{"id":\s*"[^"]+".*?\}(?=,\s*\n|\s*\n\s*\])', js):
        raw = m.group(0)
        raw = re.sub(r':\s*STAKE\b', ': ""', raw)
        try:
            c = json.loads(raw)
        except Exception:
            continue
        c["aff"] = aff.get(c["id"], "")
        c["link"] = c["aff"] or c.get("url", "")
        out.append(c)
    seen, uniq = set(), []
    for c in out:
        if c["id"] not in seen:
            seen.add(c["id"]); uniq.append(c)
    return uniq


# ---------- free AI (any OpenAI-compatible endpoint) ----------
# GitHub Models was retired on 2026-07-30, so the default is Google AI Studio's
# free Gemini tier through its OpenAI-compatible endpoint. Any OpenAI-compatible
# provider works: set AI_BASE_URL + AI_API_KEY (+ AI_MODEL) as repo secrets.
DEFAULT_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
_model_cache = None


def ai_available():
    return bool(os.environ.get("AI_API_KEY"))


def _pick_model(base, key):
    global _model_cache
    if os.environ.get("AI_MODEL"):
        return os.environ["AI_MODEL"]
    if _model_cache:
        return _model_cache
    s, j = get_json(base + "/models", headers={"Authorization": f"Bearer {key}"})
    ids = [m.get("id", "") for m in (j or {}).get("data", [])]
    ids = [i.split("/")[-1] for i in ids]
    bad = ("preview", "exp", "image", "tts", "live", "audio", "embedding", "vision", "thinking", "pro")
    def score(i):
        nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", i)] or [0]
        return (("flash-lite" in i) * 2 + ("flash" in i), nums[0])
    good = sorted([i for i in ids if "flash" in i and not any(b in i for b in bad)], key=score, reverse=True)
    _model_cache = good[0] if good else (ids[0] if ids else "gemini-flash-lite-latest")
    log("AI model:", _model_cache)
    return _model_cache


def ai_chat(system, user, max_tokens=1800, temperature=0.8, want_json=False):
    """Return text or None (no key / error). Callers must have a non-AI fallback."""
    key = os.environ.get("AI_API_KEY")
    if not key:
        return None
    base = (os.environ.get("AI_BASE_URL") or DEFAULT_BASE).rstrip("/")
    model = _pick_model(base, key)
    body = {"model": model, "temperature": temperature, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if want_json:
        body["response_format"] = {"type": "json_object"}
    if "generativelanguage" in base:
        body["reasoning_effort"] = "low"   # Gemini 3+/4 always "think"; keep it cheap
        body["max_tokens"] = max_tokens + 2000
    for attempt in range(3):
        s, _, _, b = fetch(base + "/chat/completions", method="POST", timeout=120,
                           headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                           data=json.dumps(body).encode())
        if s == 200:
            try:
                return json.loads(b)["choices"][0]["message"]["content"]
            except Exception as e:
                log("AI parse error", e); return None
        log("AI error", s, b[:300])
        if s == 429:
            time.sleep(30 * (attempt + 1)); continue
        if s == 400 and ("reasoning_effort" in body or "response_format" in body):
            body.pop("reasoning_effort", None) if "reasoning_effort" in body else body.pop("response_format", None); continue
        return None
    return None


def parse_json_loose(text):
    if not text:
        return None
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        return json.loads(t)
    except Exception:
        m = re.search(r"[\[{].*[\]}]", t, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None
