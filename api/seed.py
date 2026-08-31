"""Seeded catalog. Titles are written in the styles real sellers use —
abbreviations, missing punctuation, inconsistent size notation — because the
matcher exists to handle exactly that and clean data would not exercise it."""

from normalize import parse_listing

RAW = [
    ("t1", "Vintage Levis Trucker Jacket Medium Denim", 48.00, "thriftly"),
    ("t2", "levi's type III sherpa jkt - sz M, good condition", 52.00, "swapshop"),
    ("t3", "LEVIS DENIM JACKET sz 38 excellent", 61.00, "swapshop"),
    ("t4", "Carhartt Detroit Jacket Brown Large NWT", 145.00, "thriftly"),
    ("t5", "carhart detroit jkt lg brown new with tags", 139.00, "swapshop"),
    ("t6", "The North Face Nuptse Puffer Black M like new", 180.00, "thriftly"),
    ("t7", "tnf nuptse 700 black medium mint", 175.00, "swapshop"),
    ("t8", "Patagonia Better Sweater Fleece Navy Small", 62.00, "thriftly"),
    ("t9", "patgonia better sweater navy sz s vgc", 58.00, "swapshop"),
    ("t10", "Levis 501 Jeans W32 L30 faded", 38.00, "thriftly"),
    ("t11", "Champion Reverse Weave Hoodie Grey XL used", 44.00, "thriftly"),
    ("t12", "champion reverse weave hoody grey extra large worn", 41.00, "swapshop"),
    ("t13", "Dickies 874 Work Pants Black 34 good", 24.00, "thriftly"),
    ("t14", "J.Crew Oxford Button Up Shirt White M", 22.00, "swapshop"),
    ("t15", "Nike Air Force 1 White sz 10 pre-owned", 65.00, "thriftly"),
    ("t16", "New Balance 990v5 Grey 10 excellent condition", 120.00, "swapshop"),
    ("t17", "Ralph Lauren Polo Sweater Cable Knit Cream L", 55.00, "thriftly"),
    ("t18", "polo rl cable knit sweater cream large gently used", 49.00, "swapshop"),
    ("t19", "Uniqlo Flannel Shirt Red Small", 14.00, "thriftly"),
    ("t20", "Arc'teryx Beta AR Shell Olive M excellent", 285.00, "swapshop"),
    ("t21", "Levis Trucker Jacket Black Large fair some wear", 29.00, "thriftly"),
    ("t22", "L.L.Bean Flannel Lined Shirt Jacket Green XL", 42.00, "swapshop"),
    ("t23", "Wrangler Denim Jacket Medium Blue distressed", 26.00, "thriftly"),
    ("t24", "Columbia Fleece Pullover Navy M good condition", 19.00, "swapshop"),
]

def load():
    return [parse_listing(i, t, p, s) for i, t, p, s in RAW]
