# Doppel

Search across resale listings in plain English, and find the same item posted
on more than one site.

https://doppelshopper.netlify.app/

```
> grey hoodie extra large

0.85  $41  champion reverse weave hoody grey extra large worn   [hoodie, size XL, grey]
0.73  $44  Champion Reverse Weave Hoodie Grey XL used           [hoodie, size XL, grey]
```

Both listings are the same garment. One says `hoody`, the other `Hoodie`. One
writes `extra large`, the other `XL`. Nothing about those two strings is
similar enough for a naive matcher to connect them.

## Running it

```bash
pip install -r requirements.txt
uvicorn api:app --reload
pytest        # 47 tests
```

## How it works

```
listing title
  ↓  attribute extraction   brand, size, condition, colour, category
  ↓  residual tokens        whatever the attributes didn't consume
  ↓  hybrid scoring         structured agreement + fuzzy text
ranked results
```

| File | Does |
|---|---|
| `normalize.py` | Messy title → structured attributes |
| `match.py` | Scoring, duplicate detection, query parsing |
| `seed.py` | Catalog written in real seller styles |
| `api.py` | FastAPI wrapper |

## Decisions

**Extract attributes first, then match on what's left.** Throwing whole titles
at a similarity metric fails in both directions: "Levi's jacket M" and "Levi's
jeans M" share most of their characters but are different products, while
"tnf nuptse 700 black medium" and "The North Face Nuptse Puffer Black M" share
almost none and are the same one. Pulling out brand, size, condition, colour and
category first — then fuzzy-matching only the residual tokens — handles both.

**A missing attribute scores neutral, not zero.** Around 40% of real listings
omit at least one field. Scoring silence as disagreement buries every sparse
listing beneath fully-filled ones regardless of actual relevance, so absent
values score 0.5 and simply carry less weight.

**Numeric and alpha sizes map onto one scale.** A chest measurement of 38 and a
listing marked M are the same garment. Without the mapping, a search for
"medium" silently misses every seller who measured instead of labelled.

**Longest match wins, everywhere.** This caused two real bugs. The size
alternation matched the trailing `large` in "extra large" and returned L for XL
garments — a silent one-size error on every such listing. The brand table had
the same shape of problem with "north face" inside "the north face". Both are
now ordered longest-first and covered by tests.

**Condition is a floor, not an equality.** A buyer asking for "good" wants good
or better. Unstated condition doesn't exclude a listing, because sellers omit it
constantly and dropping those would lose real inventory.

**Price and condition filter hard; everything else scores soft.** A buyer with a
budget genuinely cannot buy the $200 one. A buyer who said "brown" might still
want the tan.

**Duplicates only compare across sources.** Two similar listings on the same
site are two items for sale, not one item listed twice.

## Ingestion

`seed.py` ships a catalog written in the styles real sellers use — abbreviations,
inconsistent size notation, misspelled brands — because the matcher exists to
handle exactly that and clean data wouldn't exercise it.

Live scraping is deliberately not part of this repo. Resale sites block scrapers
and their terms generally prohibit it, so building the project on top of one
would make it fragile and hard to run. Any ingestion source that produces
`(id, title, price, source)` tuples drops into `parse_listing` unchanged.

## Known limits

- Attribute vocabularies are hand-built, so unlisted brands fall back to fuzzy
  string comparison and unlisted categories don't resolve at all.
- Sizing bands assume menswear chest measurements.
- No embeddings. A dense retrieval layer would catch semantic matches the token
  overlap misses ("shacket" vs "shirt jacket"), at the cost of a large
  dependency and a build step.
- Scoring weights were set by hand against the seeded catalog, not learned.

## Frontend

```bash
cd web
npm install
npm run dev
```

Two views: search, which shows the attributes parsed out of the query before
showing results, and duplicates, which pairs the same garment across sites with
the price gap. Falls back to bundled data when the API isn't running.
