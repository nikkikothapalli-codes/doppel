"""HTTP layer over the matcher."""

from typing import List, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from match import find_duplicates, parse_query, search
from normalize import parse_listing
from seed import load

app = FastAPI(title="Resale matcher", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])

CATALOG = load()


class SearchIn(BaseModel):
    q: str = Field(..., max_length=300)
    limit: int = 20


class ListingOut(BaseModel):
    id: str
    title: str
    price: float
    source: str
    brand: Optional[str]
    size: Optional[str]
    condition: Optional[str]
    color: Optional[str]
    category: Optional[str]


def _out(ln) -> ListingOut:
    return ListingOut(id=ln.id, title=ln.title, price=ln.price, source=ln.source,
                      brand=ln.brand, size=ln.size, condition=ln.condition,
                      color=ln.color, category=ln.category)


@app.get("/health")
def health():
    return {"ok": True, "catalog_size": len(CATALOG)}


@app.get("/listings")
def listings():
    return {"listings": [_out(l) for l in CATALOG]}


@app.post("/search")
def do_search(body: SearchIn):
    q = parse_query(body.q)
    hits = search(body.q, CATALOG, limit=body.limit)
    return {
        "parsed": {"brand": q.brand, "size": q.size, "condition": q.condition,
                   "color": q.color, "category": q.category,
                   "max_price": q.max_price, "min_price": q.min_price},
        "results": [{"listing": _out(l), "score": s, "reasons": r} for l, s, r in hits],
    }


@app.get("/duplicates")
def duplicates(threshold: float = 0.75):
    pairs = find_duplicates(CATALOG, threshold=threshold)
    return {"pairs": [{"a": _out(a), "b": _out(b), "score": s} for a, b, s in pairs]}
