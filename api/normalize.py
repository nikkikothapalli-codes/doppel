"""
Pulling structured attributes out of resale listing titles.

Listings are written by hand by thousands of unrelated sellers, so the same
jacket appears as "Levis Trucker Jacket M", "levi's type III sherpa - medium",
and "LEVIS DENIM JKT sz 38". No amount of string similarity resolves those
reliably, because the parts that matter (size, brand, condition) are short
tokens buried in noise.

Extracting them first, then matching on structure plus remaining text, works
much better than throwing the whole string at a similarity metric.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

# ---------------------------------------------------------------------------
# sizes
# ---------------------------------------------------------------------------
# Clothing sizes are the worst case: 'M', 'Med', 'Medium', and a numeric 38
# can all be the same garment. Mapping them onto one scale is what lets a
# query for "medium" match a listing that only says 38.

_ALPHA_SIZES = {
    "xxs": "XXS", "xs": "XS", "extra small": "XS", "x-small": "XS", "x small": "XS",
    "s": "S", "sm": "S", "small": "S",
    "m": "M", "med": "M", "medium": "M",
    "l": "L", "lg": "L", "large": "L",
    "xl": "XL", "extra large": "XL", "x-large": "XL", "x large": "XL",
    "xxl": "XXL", "2xl": "XXL", "xxxl": "XXXL", "3xl": "XXXL",
}

# Chest measurement in inches -> alpha size. Approximate on purpose; sellers
# are approximate too, and a false near-match beats a missed one here.
_NUMERIC_SIZE_BANDS = [
    (30, 33, "XS"), (34, 36, "S"), (37, 39, "M"),
    (40, 42, "L"), (43, 45, "XL"), (46, 50, "XXL"),
]

# Ordered longest-first. 'extra large' has to be tried before the single-letter
# alternation, or the regex engine matches the trailing 'large' and returns L
# for a garment that is XL — a silent one-size error on every such listing.
_SIZE_PATTERNS = [
    re.compile(r"\b(extra\s+small|extra\s+large|x-large|x-small)\b", re.I),
    re.compile(r"\bsz\.?\s*([0-9]{1,2}|[a-z]{1,4})\b", re.I),
    re.compile(r"\bsize\s*[:\-]?\s*([0-9]{1,2}|[a-z]{1,4})\b", re.I),
    re.compile(r"\b(xxs|xs|sm|s|med|m|lg|l|xl|xxl|xxxl|2xl|3xl|small|medium|large)\b", re.I),
    re.compile(r"\b([0-9]{2})\s*(?:in|inch|\")?\b"),
]


def normalize_size(token: str) -> Optional[str]:
    t = token.strip().lower().replace(".", "")
    if t in _ALPHA_SIZES:
        return _ALPHA_SIZES[t]
    if t.isdigit():
        n = int(t)
        for lo, hi, label in _NUMERIC_SIZE_BANDS:
            if lo <= n <= hi:
                return label
    return None


def extract_size(text: str) -> Optional[str]:
    for pat in _SIZE_PATTERNS:
        for m in pat.finditer(text):
            size = normalize_size(m.group(1))
            if size:
                return size
    return None


# ---------------------------------------------------------------------------
# condition
# ---------------------------------------------------------------------------
# Ordered worst to best so comparisons can be directional: a buyer asking for
# "good or better" should match excellent, not just good.

CONDITION_ORDER = ["poor", "fair", "good", "very good", "excellent", "new"]

_CONDITION_TERMS = {
    "new": ["nwt", "new with tags", "bnwt", "deadstock", "dead stock", "brand new", "unworn"],
    "excellent": ["excellent", "like new", "mint", "nwot", "barely worn", "pristine"],
    "very good": ["very good", "vgc", "great condition", "gently used"],
    "good": ["good condition", "good", "used", "pre-owned", "preowned", "worn"],
    "fair": ["fair", "some wear", "well worn", "distressed", "faded"],
    "poor": ["poor", "damaged", "for parts", "as-is", "as is", "stained", "torn", "holes"],
}


def extract_condition(text: str) -> Optional[str]:
    low = text.lower()
    # scan best-first so 'like new' isn't swallowed by a bare 'new'
    for label in reversed(CONDITION_ORDER):
        for term in _CONDITION_TERMS[label]:
            if re.search(rf"\b{re.escape(term)}\b", low):
                return label
    return None


# ---------------------------------------------------------------------------
# brands
# ---------------------------------------------------------------------------
# Brand aliases are one-directional noise: sellers drop apostrophes, abbreviate,
# and misspell. A canonical map handles the common forms; fuzzy matching in
# match.py picks up the rest.

BRAND_ALIASES = {
    "levis": "Levi's", "levi": "Levi's", "levi's": "Levi's", "levies": "Levi's",
    "carhartt": "Carhartt", "carhart": "Carhartt", "carharrt": "Carhartt",
    "patagonia": "Patagonia", "patgonia": "Patagonia", "pata": "Patagonia",
    "the north face": "The North Face", "north face": "The North Face", "tnf": "The North Face",
    "nike": "Nike", "adidas": "Adidas", "new balance": "New Balance", "nb": "New Balance",
    "ralph lauren": "Ralph Lauren", "polo": "Ralph Lauren", "rl": "Ralph Lauren",
    "champion": "Champion", "dickies": "Dickies", "wrangler": "Wrangler",
    "lee": "Lee", "gap": "Gap", "jcrew": "J.Crew", "j crew": "J.Crew", "j.crew": "J.Crew",
    "uniqlo": "Uniqlo", "arcteryx": "Arc'teryx", "arc'teryx": "Arc'teryx",
    "columbia": "Columbia", "eddie bauer": "Eddie Bauer", "ll bean": "L.L.Bean",
    "l.l.bean": "L.L.Bean", "llbean": "L.L.Bean",
}


def extract_brand(text: str) -> Optional[str]:
    low = " " + re.sub(r"[^a-z0-9'\s.]", " ", text.lower()) + " "
    # longest alias first, so 'north face' doesn't win over 'the north face'
    for alias in sorted(BRAND_ALIASES, key=len, reverse=True):
        if f" {alias} " in low:
            return BRAND_ALIASES[alias]
    return None


# ---------------------------------------------------------------------------
# colours and categories
# ---------------------------------------------------------------------------

COLORS = {
    "black", "white", "grey", "gray", "navy", "blue", "red", "green", "olive",
    "brown", "tan", "beige", "cream", "burgundy", "maroon", "pink", "purple",
    "yellow", "orange", "khaki", "denim", "indigo", "charcoal",
}

CATEGORIES = {
    "jacket": ["jacket", "jkt", "coat", "parka", "windbreaker", "bomber", "anorak",
                "puffer", "shell", "trucker"],
    "jeans": ["jeans", "denim pants", "501", "505", "511", "dungarees"],
    "shirt": ["shirt", "button up", "button-up", "oxford", "flannel"],
    "tee": ["tee", "t-shirt", "tshirt", "t shirt"],
    "hoodie": ["hoodie", "hoody", "hooded sweatshirt", "pullover hoodie"],
    "sweater": ["sweater", "knit", "cardigan", "jumper", "crewneck", "fleece", "pullover"],
    "pants": ["pants", "trousers", "chinos", "slacks", "cargo"],
    "shoes": ["shoes", "sneakers", "trainers", "boots", "loafers"],
    "bag": ["bag", "backpack", "tote", "duffel", "rucksack"],
}


def extract_color(text: str) -> Optional[str]:
    for tok in re.findall(r"[a-z]+", text.lower()):
        if tok in COLORS:
            return "grey" if tok == "gray" else tok
    return None


def extract_category(text: str) -> Optional[str]:
    low = text.lower()
    best, best_len = None, 0
    for cat, terms in CATEGORIES.items():
        for t in terms:
            if re.search(rf"\b{re.escape(t)}\b", low) and len(t) > best_len:
                best, best_len = cat, len(t)
    return best


# ---------------------------------------------------------------------------
# assembled record
# ---------------------------------------------------------------------------

# Words that carry no matching signal. Stripping them stops "the" and "vintage"
# from inflating similarity between unrelated listings — 'vintage' appears in
# roughly a third of resale titles and means almost nothing.
STOPWORDS = {
    "the", "a", "an", "and", "or", "with", "for", "in", "of", "to", "by",
    "vintage", "rare", "authentic", "genuine", "real", "original", "og",
    "mens", "men", "womens", "women", "unisex", "adult", "free", "shipping",
    "fast", "ship", "nwt", "nwot", "vtg", "euc", "read", "description",
}


@dataclass
class Listing:
    id: str
    title: str
    price: float
    source: str
    url: str = ""
    brand: Optional[str] = None
    size: Optional[str] = None
    condition: Optional[str] = None
    color: Optional[str] = None
    category: Optional[str] = None
    residual: Set[str] = field(default_factory=set)

    def label(self) -> str:
        bits = [self.brand or "", self.color or "", self.category or ""]
        return " ".join(b for b in bits if b) or self.title


def parse_listing(id: str, title: str, price: float, source: str, url: str = "") -> Listing:
    """Extract every attribute we can, and keep what's left over as residual text."""
    brand = extract_brand(title)
    size = extract_size(title)
    condition = extract_condition(title)
    color = extract_color(title)
    category = extract_category(title)

    # residual = tokens not already accounted for by an attribute. This is what
    # the fuzzy matcher works on, so removing the structured parts stops them
    # being counted twice.
    consumed = set()
    for value in (brand, color, category):
        if value:
            consumed.update(re.findall(r"[a-z0-9']+", value.lower()))
    if condition:
        for term in _CONDITION_TERMS[condition]:
            consumed.update(term.split())

    tokens = re.findall(r"[a-z0-9']+", title.lower())
    residual = {
        t for t in tokens
        if t not in consumed and t not in STOPWORDS and not normalize_size(t) and len(t) > 1
    }

    return Listing(id=id, title=title, price=price, source=source, url=url,
                   brand=brand, size=size, condition=condition, color=color,
                   category=category, residual=residual)
