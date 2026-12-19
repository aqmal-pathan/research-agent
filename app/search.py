import os
import httpx

QUERIES = {
    "about": "{c} company overview employees headquarters",
    "model": "{c} products pricing customers",
    "news": "{c} latest news",
    "competitors": "{c} competitors alternatives",
    "people": "{c} founder CEO directors",
}
RETRY = {
    "size": "{c} LinkedIn company size",
    "people": "{c} LinkedIn founder director",
    "competitors": "companies similar to {c}",
}

def tavily(query, depth="basic"):
    r = httpx.post(
        "https://api.tavily.com/search",
        headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
        json={
            "query": query,
            "search_depth": depth,
            "max_results": 4,
            "exclude_domains": ["tavily.com", "scribd.com"],
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["results"]
FALLBACK = {
    "exact": '"{c}"',
    "registry": "{c} Private Limited directors CIN",
}

def gather(company, hint="", queries=QUERIES, sources=None):
    """Return {"S1": {url, title, text}, ...} with no duplicate URLs."""
    sources = dict(sources or {})
    seen = {s["url"] for s in sources.values()}

    def run_batch(batch, depth="basic"):
        for template in batch.values():
            q = f"{template.format(c=company)} {hint}".strip()
            for hit in tavily(q, depth=depth):
                if hit["url"] not in seen:
                    seen.add(hit["url"])
                    sources[f"S{len(sources) + 1}"] = {
                        "url": hit["url"],
                        "title": hit["title"],
                        "text": hit["content"][:1500],
                    }

    run_batch(queries)
    if not sources:
        # Clean suffix for fallback if user typed "pvt ltd"
        base = company.lower().replace("pvt ltd", "").replace("pvt. ltd.", "").strip()
        run_batch({k: v.replace("{c}", base) for k, v in FALLBACK.items()}, depth="advanced")
    return sources
