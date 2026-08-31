"""
Tests pin the behaviours the matcher exists to provide: resolving the ways
sellers write the same thing differently.
"""

import pytest

from match import (brand_similarity, condition_at_least, find_duplicates,
                   match_score, parse_query, search)
from normalize import (extract_brand, extract_category, extract_color,
                       extract_condition, extract_size, normalize_size,
                       parse_listing)
from seed import load

CATALOG = load()


# --------------------------------------------------------------- sizes
@pytest.mark.parametrize("text,expected", [
    ("Jacket Medium", "M"),
    ("jkt sz M", "M"),
    ("sz 38", "M"),          # numeric chest measurement
    ("lg brown", "L"),
    ("Grey XL", "XL"),
    ("hoody extra large", "XL"),   # longest match must beat bare 'large'
    ("x-large tee", "XL"),
    ("size: s", "S"),
])
def test_size_extraction(text, expected):
    assert extract_size(text) == expected


def test_numeric_and_alpha_size_agree():
    assert normalize_size("38") == normalize_size("m")


# --------------------------------------------------------------- brands
@pytest.mark.parametrize("text,expected", [
    ("Vintage Levis Trucker", "Levi's"),
    ("levi's type III", "Levi's"),
    ("carhart detroit jkt", "Carhartt"),
    ("tnf nuptse 700", "The North Face"),
    ("the north face nuptse", "The North Face"),
    ("patgonia better sweater", "Patagonia"),
    ("polo rl cable knit", "Ralph Lauren"),
])
def test_brand_aliases(text, expected):
    assert extract_brand(text) == expected


def test_longest_brand_alias_wins():
    # 'north face' must not beat 'the north face'
    assert extract_brand("the north face jacket") == "The North Face"


def test_unknown_brands_compare_fuzzily():
    assert brand_similarity("Stussy", "Stussey") > 0.5


def test_missing_brand_is_neutral_not_zero():
    assert brand_similarity(None, "Levi's") == 0.5


# --------------------------------------------------------------- condition
@pytest.mark.parametrize("text,expected", [
    ("NWT", "new"),
    ("like new", "excellent"),
    ("vgc", "very good"),
    ("good condition", "good"),
    ("some wear", "fair"),
    ("for parts", "poor"),
])
def test_condition_extraction(text, expected):
    assert extract_condition(text) == expected


def test_like_new_not_swallowed_by_new():
    assert extract_condition("jacket like new") == "excellent"


def test_condition_floor_is_directional():
    assert condition_at_least("excellent", "good")
    assert not condition_at_least("fair", "good")


def test_unstated_condition_not_excluded():
    # sellers omit condition constantly; absence isn't a reason to drop a listing
    assert condition_at_least(None, "good")


# --------------------------------------------------------------- categories
@pytest.mark.parametrize("text,expected", [
    ("Denim Jacket", "jacket"),
    ("detroit jkt", "jacket"),
    ("Nuptse Puffer", "jacket"),
    ("reverse weave hoody", "hoodie"),
    ("Better Sweater Fleece", "sweater"),
    ("501 Jeans", "jeans"),
])
def test_category_extraction(text, expected):
    assert extract_category(text) == expected


# --------------------------------------------------------------- query
def test_price_ceiling_parsed():
    assert parse_query("levis jacket under $60").max_price == 60


def test_price_range_parsed():
    q = parse_query("jacket $40 to $80")
    assert (q.min_price, q.max_price) == (40, 80)


def test_price_number_not_read_as_size():
    # 'under $40' contains 40, which the size bands would otherwise claim
    assert parse_query("jacket under $40").size is None


def test_query_extracts_all_attributes():
    q = parse_query("black patagonia fleece medium excellent under $80")
    assert q.brand == "Patagonia"
    assert q.size == "M"
    assert q.color == "black"
    assert q.max_price == 80


# --------------------------------------------------------------- search
def test_price_filter_is_hard():
    hits = search("levis jacket under $50", CATALOG)
    assert all(l.price <= 50 for l, _, _ in hits)


def test_best_hit_matches_brand_and_size():
    hits = search("levis denim jacket medium", CATALOG)
    top = hits[0][0]
    assert top.brand == "Levi's" and top.category == "jacket"


def test_results_ranked_descending():
    hits = search("carhartt jacket large", CATALOG)
    scores = [s for _, s, _ in hits]
    assert scores == sorted(scores, reverse=True)


def test_reasons_given_for_top_hit():
    hits = search("carhartt jacket large new", CATALOG)
    assert hits[0][2], "top hit should explain why it matched"


def test_misspelled_brand_still_found():
    hits = search("carhartt detroit jacket", CATALOG)
    titles = [l.title.lower() for l, _, _ in hits[:2]]
    assert any("carhart " in t for t in titles), "misspelled listing should surface"


# --------------------------------------------------------------- duplicates
def test_cross_site_duplicates_found():
    pairs = find_duplicates(CATALOG, threshold=0.75)
    assert pairs, "seeded catalog contains deliberate cross-site duplicates"


def test_duplicates_never_same_source():
    for a, b, _ in find_duplicates(CATALOG, threshold=0.7):
        assert a.source != b.source


def test_tnf_pair_matched_across_naming():
    pairs = find_duplicates(CATALOG, threshold=0.75)
    joined = [(a.title.lower(), b.title.lower()) for a, b, _ in pairs]
    assert any("tnf" in a or "tnf" in b for a, b in joined)


def test_different_products_not_matched():
    a = parse_listing("x", "Levis 501 Jeans W32 blue", 40, "s1")
    b = parse_listing("y", "Levis Trucker Jacket M blue", 40, "s2")
    assert match_score(a, b) < 0.75
