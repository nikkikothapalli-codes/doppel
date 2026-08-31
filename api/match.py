"""
Matching listings against each other and against natural-language queries.

The scoring is deliberately hybrid. Pure string similarity treats "Levi's
jacket M" and "Levi's jeans M" as near-identical — they share most of their
characters — while an attribute-only comparison can't tell two different
Carhartt jackets apart. Combining structured agreement with fuzzy text on
what's left handles both.
"""

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz

from normalize import (
    CONDITION_ORDER, Listing, STOPWORDS, extract_brand, extract_category,
    extract_color, extract_condition, extract_size, normalize_size, parse_listing,
)

# Weights. Brand and category dominate because getting either wrong means the
# listings are simply different products; size and colour are strong but sellers
# omit them constantly, so a missing value must not be treated as a mismatch.
W_BRAND = 0.30
W_CATEGORY = 0.26
W_SIZE = 0.16
W_COLOR = 0.10
W_TEXT = 0.18


def _agree(a: Optional[str], b: Optional[str], neutral: float = 0.5) -> float:
    """
    Compare two optional attributes.

    A missing value returns `neutral`, not 0. Roughly 40% of real listings omit
    at least one attribute, and scoring silence as disagreement buries every
    sparse listing below fully-filled ones regardless of actual relevance.
    """
    if a is None or b is None:
        return neutral
    return 1.0 if a == b else 0.0


def text_similarity(a: Listing, b: Listing) -> float:
    """Fuzzy overlap on residual tokens — what the attributes didn't capture."""
    if not a.residual or not b.residual:
        return 0.5
    left = " ".join(sorted(a.residual))
    right = " ".join(sorted(b.residual))
    # token_set_ratio ignores word order and duplicated words, which matters
    # because listing titles are unordered keyword soup rather than sentences
    return fuzz.token_set_ratio(left, right) / 100.0


def brand_similarity(a: Optional[str], b: Optional[str]) -> float:
    """
    Brands compare fuzzily rather than exactly.

    The alias table in normalize.py catches common variants, but sellers invent
    new misspellings constantly. A high partial ratio between two unrecognised
    brand strings is better evidence than treating both as unknown.
    """
    if a is None or b is None:
        return 0.5
    if a == b:
        return 1.0
    return max(0.0, fuzz.ratio(a.lower(), b.lower()) / 100.0 - 0.2)


def match_score(a: Listing, b: Listing) -> float:
    """Weighted similarity between two listings, 0 to 1."""
    return (
        W_BRAND * brand_similarity(a.brand, b.brand)
        + W_CATEGORY * _agree(a.category, b.category)
        + W_SIZE * _agree(a.size, b.size)
        + W_COLOR * _agree(a.color, b.color, neutral=0.55)
        + W_TEXT * text_similarity(a, b)
    )


def find_duplicates(listings: List[Listing], threshold: float = 0.75
                    ) -> List[Tuple[Listing, Listing, float]]:
    """
    Same product listed on more than one site.

    Only compares across sources — two listings on the same site are two
    separate items for sale, however similar their titles.
    """
    pairs = []
    for i, a in enumerate(listings):
        for b in listings[i + 1:]:
            if a.source == b.source:
                continue
            s = match_score(a, b)
            if s >= threshold:
                pairs.append((a, b, round(s, 3)))
    return sorted(pairs, key=lambda p: -p[2])


# ---------------------------------------------------------------------------
# query
# ---------------------------------------------------------------------------

_PRICE_UNDER = re.compile(r"(?:under|below|less than|<|max)\s*\$?\s*(\d+(?:\.\d{2})?)", re.I)
_PRICE_OVER = re.compile(r"(?:over|above|more than|>|min)\s*\$?\s*(\d+(?:\.\d{2})?)", re.I)
_PRICE_RANGE = re.compile(r"\$?\s*(\d+)\s*(?:-|to)\s*\$?\s*(\d+)", re.I)


@dataclass
class Query:
    raw: str
    brand: Optional[str] = None
    size: Optional[str] = None
    condition: Optional[str] = None
    color: Optional[str] = None
    category: Optional[str] = None
    max_price: Optional[float] = None
    min_price: Optional[float] = None
    terms: Optional[set] = None


def parse_query(text: str) -> Query:
    """
    Turn a plain-English search into structured constraints.

    Price is parsed before anything else, because "under $40" contains a number
    that the size extractor would otherwise read as a numeric size.
    """
    q = Query(raw=text)

    m = _PRICE_RANGE.search(text)
    if m:
        q.min_price, q.max_price = float(m.group(1)), float(m.group(2))
        text_wo_price = text[: m.start()] + text[m.end():]
    else:
        text_wo_price = text
        m = _PRICE_UNDER.search(text)
        if m:
            q.max_price = float(m.group(1))
            text_wo_price = text[: m.start()] + text[m.end():]
        m = _PRICE_OVER.search(text_wo_price)
        if m:
            q.min_price = float(m.group(1))
            text_wo_price = text_wo_price[: m.start()] + text_wo_price[m.end():]

    q.brand = extract_brand(text_wo_price)
    q.size = extract_size(text_wo_price)
    q.condition = extract_condition(text_wo_price)
    q.color = extract_color(text_wo_price)
    q.category = extract_category(text_wo_price)

    consumed = set()
    for v in (q.brand, q.color, q.category):
        if v:
            consumed.update(re.findall(r"[a-z0-9']+", v.lower()))
    q.terms = {
        t for t in re.findall(r"[a-z0-9']+", text_wo_price.lower())
        if t not in consumed and t not in STOPWORDS and not normalize_size(t) and len(t) > 1
    }
    return q


def condition_at_least(listing: Optional[str], wanted: Optional[str]) -> bool:
    """A buyer asking for 'good' means good or better, not exactly good."""
    if wanted is None:
        return True
    if listing is None:
        return True  # unstated condition isn't grounds for exclusion
    return CONDITION_ORDER.index(listing) >= CONDITION_ORDER.index(wanted)


def search(query: str, listings: List[Listing], limit: int = 20
           ) -> List[Tuple[Listing, float, List[str]]]:
    """
    Rank listings against a query. Returns (listing, score, reasons).

    Price and condition are hard filters; everything else is soft scoring. That
    split matters: a buyer with a budget genuinely cannot buy the $200 one, but
    a buyer who said "brown" might still want the tan.
    """
    q = parse_query(query)
    probe = parse_listing("query", q.raw, 0.0, "query")

    results = []
    for ln in listings:
        if q.max_price is not None and ln.price > q.max_price:
            continue
        if q.min_price is not None and ln.price < q.min_price:
            continue
        if not condition_at_least(ln.condition, q.condition):
            continue

        score = 0.0
        reasons = []

        if q.brand:
            b = brand_similarity(q.brand, ln.brand)
            score += W_BRAND * b
            if b > 0.85:
                reasons.append(f"brand {ln.brand}")
        else:
            score += W_BRAND * 0.5

        if q.category:
            c = _agree(q.category, ln.category)
            score += W_CATEGORY * c
            if c == 1.0:
                reasons.append(ln.category)
        else:
            score += W_CATEGORY * 0.5

        if q.size:
            s = _agree(q.size, ln.size)
            score += W_SIZE * s
            if s == 1.0:
                reasons.append(f"size {ln.size}")
        else:
            score += W_SIZE * 0.5

        if q.color:
            col = _agree(q.color, ln.color, neutral=0.55)
            score += W_COLOR * col
            if col == 1.0:
                reasons.append(ln.color)
        else:
            score += W_COLOR * 0.5

        score += W_TEXT * text_similarity(probe, ln)

        if ln.condition and q.condition and ln.condition != q.condition:
            reasons.append(f"{ln.condition} (better than asked)")

        results.append((ln, round(score, 3), reasons))

    results.sort(key=lambda r: -r[1])
    return results[:limit]
