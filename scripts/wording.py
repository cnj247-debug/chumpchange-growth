"""Sitewide wording rules for the offer text visitors read.

Official brand names, URLs and file paths are kept. Real prices for paid coin
packages are kept unless the price is presented as the value of prize coins.
"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

PAID_OFFER = 'Discounted first coin pack, see the official site'
PAID_GENERIC = 'Optional paid offer, see the official site'
FREE_SIGNUP = 'Free Sweeps Coins on sign-up'
WELCOME = 'Welcome offer, see the official site'

BANNED = re.compile(
    r'\b(?:bet(?:s|ting|tor|tors|ted)?|wager(?:s|ed|ing)?|gambl(?:e|es|ed|ing|er|ers)|'
    r'bonus(?:es)?|casinos?|deposit(?:s|ed|ing)?|withdraw(?:s|n|al|als|ing)?|'
    r'cash(?:ing|ed)?[ -]?outs?|win(?:ning)? cash|pay[ -]?outs?)\b', re.I)

NUM = r'\d+(?:[,.]\d+)*(?:[KM]\b)?'
MONEY = re.compile(
    rf'(?:US)?\$\s*{NUM}|\b(?:USD|US\$)\s*{NUM}|\b{NUM}\s*(?:USD|US dollars?|dollars?|bucks)\b', re.I)

PROTECTED = re.compile(
    r'https?://[^\s<>"\']+|[\w.+-]+@[\w.-]+\.[a-z]{2,}|'
    r'(?<![\w/])(?:www\.)?[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|us|io|co|win|app|me|gg|bet|casino)(?:/[^\s<>"\']*)?|'
    r'(?<![\w/])/?[\w./-]*[\w-]+\.(?:html|json|js|css|xml|png|jpg|webp|svg)\b|'
    r'(?<![\w])/(?:bonus|casinos|data|assets|guides)/[^\s<>"\']*|(?<![\w])bonus/[a-z0-9_-]*/?',
    re.I)

PHRASES = [
    (r'\bno[ -]deposit\s+bonus(?:es)?\b', 'free sign-up offer'),
    (r'\bno[ -]deposit\b', 'no purchase'),
    (r'\bfree\s+bonus(?:es)?\b', 'free offer'),
    (r'\breal[ -]casinos?\b', 'traditional gaming venues'),
    (r'\bbonuses\b', 'offers'),
    (r'\bbonus\b', 'offer'),
    (r'\bsocial sweepstakes casino\b', 'social sweepstakes site'),
    (r'\bcasinos\b', 'social games sites'),
    (r'\bcasino\b', 'social games site'),
    (r'\bwin(?:ning)? cash\b', 'win prizes'),
    (r'\bcash(?:ing|ed)?[ -]?outs\b', 'redemptions'),
    (r'\bcashing[ -]?out\b', 'redeeming'),
    (r'\bcashed[ -]?out\b', 'redeemed'),
    (r'\bcash[ -]?out\b', 'redeem'),
    (r'\bpay[ -]?outs\b', 'prize redemptions'),
    (r'\bpay[ -]?out\b', 'prize redemption'),
    (r'\bwithdrawals?\b', 'redemption'),
    (r'\bwithdrawn\b', 'redeemed'),
    (r'\bwithdrawing\b', 'redeeming'),
    (r'\bwithdraws?\b', 'redeem'),
    (r'\bdeposits\b', 'purchases'),
    (r'\bdeposit(?:ed|ing)?\b', 'purchase'),
    (r'\bwagering requirements?\b', 'playthrough requirements'),
    (r'\bwagering\b', 'playthrough'),
    (r'\bwagers?\b', 'play'),
    (r'\bwagered\b', 'played'),
    (r'\bbetting\b', 'playing'),
    (r'\bbets\b', 'plays'),
    (r'\bbettors?\b', 'players'),
    (r'\bbetted\b', 'played'),
    (r'\bbet\b', 'play'),
    (r'\bgambling\b', 'play'),
    (r'\bgamblers?\b', 'players'),
    (r'\bgambled\b', 'played'),
    (r'\bgambles?\b', 'play'),
]

EXPLICIT_VALUE_BEFORE = re.compile(
    r'(?:=|\b(?:worth|value(?:d)?(?:\s+at)?|equal(?:s| to)?|equivalent(?:\s+to)?|'
    r'redeem(?:able)?(?:\s+(?:for|from|at))?|minimum|minimum redemption(?:\s+(?:of|is))?|'
    r'free|complimentary|up to)\s*[:=]?\s*)$', re.I)


def _case(original, replacement):
    if original.isupper() and len(original) > 1:
        return replacement.upper()
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def has_banned(text):
    return bool(BANNED.search(str(text or '')))


def _allowed_price(clause, match):
    """Keep the checkout price of a paid package, not a stated coin value."""
    before, after = clause[:match.start()], clause[match.end():]
    if EXPLICIT_VALUE_BEFORE.search(before):
        return False
    if re.match(r'\s*(?:in\s+)?(?:free|cash|sc\b|fc\b|rc\b|sweeps|prize|value|welcome|sign.?up|bonus)', after, re.I):
        return False
    if re.match(r'\s*(?:free|get)\b', before, re.I):
        return False
    # "$20 purchase: 60,000 GC ...", "$9.99 package ..."
    if re.match(r'\s*(?:gold coin\s+|coin\s+)?(?:purchase|package|pack|bundle)\b', after, re.I):
        return True
    # "Welcome pack is a $9.99 purchase", "buy $10 ..." handled below
    if re.search(r'\b(?:buy|purchase|cost(?:s)?|price(?:d)?(?:\s+at)?|pay)\s*(?:a|an|for|is|:)?\s*$', before, re.I):
        return True
    if re.search(r'\b(?:purchase|payment|buy|order)\s+(?:of|over|above|from|at least)\s*$', before, re.I):
        return True
    # "250 BS + 25 SC for $9.99", "100,000 GC for $4.99"
    if re.search(r'\b(?:GC|BS|SC|FC|RC|MC|coins?|pack|package|bundle)\s+for\s*$', before, re.I):
        return True
    return False


def _money_clause(clause, context, cid):
    matches = list(MONEY.finditer(clause))
    bad = [m for m in matches if context == 'redeem' or not _allowed_price(clause, m)]
    if not bad:
        return clause

    lead = clause[:len(clause) - len(clause.lstrip())]
    trail = clause[len(clause.rstrip()):]
    body = clause.strip()
    prefix = ''
    pm = re.match(r'((?:Fresh on the list\.\s*)?(?:New |New sign-up |Sign-up |Daily |Daily offer |Daily login |Purchase offer|Purchase )[^:]{0,25}:\s*)', body, re.I)
    if not pm:
        pm = re.match(r'((?:Daily login is live|New sign-up offer|Daily offer update):\s*)', body, re.I)
    if not pm:
        # Keep a short introductory label that contains no dollar amount.
        candidate = re.match(r'([^:]{1,60}:\s+)', body)
        if candidate and not MONEY.search(candidate.group(1)) and not re.search(r'\bfree\b', candidate.group(1), re.I):
            pm = candidate
    if pm:
        prefix = pm.group(1)
        body = body[len(prefix):]
    ending = ''
    if body.endswith('.') and not body.endswith('..'):
        ending = '.'
        body = body[:-1].rstrip()

    if context == 'redeem':
        return lead + prefix + 'See official site' + ending + trail

    if re.fullmatch(rf'\s*{NUM}\s+for\s+{MONEY.pattern}\s*', body, re.I):
        result = PAID_OFFER if cid in ('onyxodds', 'novig') else 'Paid offer, see the official site'
        return lead + prefix + result + ending + trail

    paid = bool(re.search(r'\b(?:purchase[sd]?|buy|paid|package|pack|match|deposit(?:s|ed|ing)?)\b|\bfor\s+\$', body, re.I))
    free = bool(re.search(r'\b(?:free|complimentary|no[ -]deposit|no purchase)\b', body, re.I))

    # Keep clearly listed coin amounts from the same message when possible.
    pieces = re.split(r'\s+\+\s+', body)
    kept = []
    if len(pieces) > 1:
        kept = [p.strip() for p in pieces if p.strip() and not MONEY.search(p)
                and re.search(r'\d[\d,.]*\s*[KM]?\s+(?:GC|SC|FC|RC|MC|BS|Gold Coins|Sweeps Coins|Fortune Coins|(?:free )?spins)\b', p, re.I)]
        if len(kept) != sum(1 for p in pieces if not MONEY.search(p)):
            kept = []

    if context == 'redeem' or re.search(r'\b(?:redeem|redemption|withdraw\w*|cash[ -]?out)\b', body, re.I):
        result = 'See official site for prize redemption details'
    elif re.search(r'(?:=|\bworth\b|\bvalued?\b|\bequivalent\b)', body, re.I):
        result = 'See official site for offer details'
    elif paid and not free:
        result = 'Paid offer, see the official site'
    elif context == 'daily':
        result = 'Free daily coins'
    elif free:
        result = FREE_SIGNUP if context == 'signup' else 'Free Sweeps Coins'
    else:
        result = WELCOME if context == 'signup' else 'See official site for offer details'

    if kept:
        result = ' + '.join(kept) + ' + ' + result[:1].lower() + result[1:]
    return lead + prefix + result + ending + trail


def clean(text, brands=(), cid='', context='general', allow_betzy=False):
    """Return visitor-facing text that follows the sitewide wording rules."""
    if not isinstance(text, str) or not text:
        return text
    saved = []

    def keep(m):
        saved.append(m.group(0))
        return f'\x00{len(saved) - 1}\x01'

    out = PROTECTED.sub(keep, text)
    if allow_betzy and cid == 'betzy':
        out = re.sub(r'\bsocial sweepstakes casino\b', keep, out, flags=re.I)
    names = sorted({str(b) for b in brands if b and BANNED.search(str(b))}, key=len, reverse=True)
    for b in names:
        out = re.sub(r'(?<!\w)' + re.escape(b) + r'(?!\w)', keep, out, flags=re.I)

    if MONEY.search(out):
        # Do not split decimals inside dollar amounts.
        parts = re.split(r'(;\s*|\.\s+(?=[A-Z$])|\n)', out)
        out = ''.join(p if i % 2 else _money_clause(p, context, cid) for i, p in enumerate(parts))

    for pattern, replacement in PHRASES:
        out = re.sub(pattern, lambda m, r=replacement: _case(m.group(0), r), out, flags=re.I)

    return re.sub(r'\x00(\d+)\x01', lambda m: saved[int(m.group(1))], out)


def brand_names(rows):
    return [str(r.get('n') or r.get('name') or '') for r in (rows or []) if isinstance(r, dict)]


def clean_parent(row, brands=()):
    parent = row.get('parent')
    if isinstance(parent, str) and parent:
        saved = parent
        for b in brands:
            if b:
                saved = saved.replace(str(b), '')
        if BANNED.search(saved):
            return ''
    return parent


ROW_FIELDS = {
    'w': 'signup', 'dailyAmt': 'daily', 'note': 'general', 'spins': 'general',
    'extra': 'general', 'cash': 'redeem', 'gift': 'redeem', 'crypto': 'redeem',
}


def clean_row(row, brands=()):
    """Clean a copy of one casino or daily record."""
    out = dict(row)
    cid = str(out.get('id') or '')
    names = list(brands)
    if out.get('n'):
        names.append(str(out['n']))
    for key, context in ROW_FIELDS.items():
        if isinstance(out.get(key), str):
            out[key] = clean(out[key], names, cid, context, allow_betzy=(key == 'note'))
    if 'parent' in out:
        out['parent'] = clean_parent(out, names)
    if isinstance(out.get('redeem'), dict):
        out['redeem'] = {
            k: clean(v, names, cid, 'redeem' if k in ('cash', 'gift', 'crypto', 'min', 'minimum') else 'general')
            if isinstance(v, str) else v
            for k, v in out['redeem'].items()
        }
    return out


def clean_html(fragment, rows=()):
    """Clean text nodes in a feed fragment without changing its tags or links."""
    import html
    rows = list(rows or [])
    names = brand_names(rows)
    ids = {str(r.get('n') or r.get('name') or ''): str(r.get('id') or '') for r in rows}
    out = []
    for part in re.split(r'(<[^>]*>)', fragment or ''):
        if not part or part.startswith('<'):
            out.append(part)
            continue
        text = html.unescape(part)
        cid = ''
        for name in ids:
            if name and text.startswith(name) and re.match(re.escape(name) + r'\s+(?:—|signup|daily)', text):
                cid = ids[name]
                break
        # Historical change entries show both sides of an offer change.
        change = re.fullmatch(r'(.+? (?:signup|daily free play): )(.*?)( → )(.*)', text)
        if change:
            context = 'signup' if change.group(1).endswith('signup: ') else 'daily'
            cleaned = (clean(change.group(1), names, cid) + clean(change.group(2), names, cid, context)
                       + change.group(3) + clean(change.group(4), names, cid, context))
        elif ' — added ' in text:
            bits = text.split(' — ')
            if len(bits) >= 3:
                cleaned = ' — '.join([clean(bits[0], names, cid), clean(bits[1], names, cid),
                                     clean(' — '.join(bits[2:]), names, cid, 'signup')])
            else:
                cleaned = clean(text, names, cid)
        else:
            cleaned = clean(text, names, cid)
        out.append(part if cleaned == text else html.escape(cleaned, quote=False))
    return ''.join(out)



HASHTAG = re.compile(r'(?<![\w/])#[\w]+')
HASHTAG_BANNED = re.compile(
    r'casino|bonus|wager|gambl|deposit|withdraw|cashout|wincash|payout|'
    r'(?:^#|_)bets?(?:$|_)|betting|freebets?|sportsbets?', re.I)


def clean_copy(text, brands=(), social=False):
    if not isinstance(text, str) or not text:
        return text
    import urllib.parse
    brands = list(brands or [])

    if social:
        def site_link(m):
            raw = m.group(0)
            url = raw.rstrip('.,;:!?)]}')
            suffix = raw[len(url):]
            parsed = urllib.parse.urlparse(url if '://' in url else 'https://' + url)
            if (parsed.hostname or '').lower() in ('chumpchange.win', 'www.chumpchange.win'):
                return raw
            return 'https://chumpchange.win' + suffix
        text = re.sub(r'(?:https?://|www\.)[^\s<>"\']+', site_link, text, flags=re.I)

    plain = PROTECTED.sub(' ', text)
    mentioned = [b for b in brands if b and re.search(r'(?<!\w)' + re.escape(b) + r'(?!\w)', plain, re.I)]
    specific_betzy = bool(re.search(r'\bBetzy\b', plain, re.I)) and all(b.lower() == 'betzy' for b in mentioned)

    def tag(m):
        value = m.group(0)
        if not HASHTAG_BANNED.search(value):
            return value
        low = value.lower()
        if 'nodeposit' in low or 'bonus' in low:
            return '#freesweepscoins'
        if 'casino' in low:
            return '#socialsweepstakes'
        return '#freeplay'

    chunks, last = [], 0
    for m in PROTECTED.finditer(text):
        chunks.extend([HASHTAG.sub(tag, text[last:m.start()]), m.group(0)])
        last = m.end()
    chunks.append(HASHTAG.sub(tag, text[last:]))
    text = ''.join(chunks)

    saved = []
    def keep(m):
        saved.append(m.group(0))
        return '\x02' + str(len(saved) - 1) + '\x03'

    if specific_betzy:
        text = re.sub(r'\bsocial sweepstakes casino\b', keep, text, flags=re.I)

    text = re.sub(r'\bwithdrew\b', 'redeemed', text, flags=re.I)
    out = clean(text, brands)
    return re.sub(r'\x02(\d+)\x03', lambda m: saved[int(m.group(1))], out)
