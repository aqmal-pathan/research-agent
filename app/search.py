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

def tavily(query):
    r = httpx.post("https://api.tavily.com/search",
                   headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
                   json={"query": query, "max_results": 4,
                         "exclude_domains": ["tavily.com","scribd.com"]}, timeout=30)
    r.raise_for_status()
    return r.json()["results"]

def gather(company, hint="", queries=QUERIES, sources=None):
    """Return {"S1": {url, title, text}, ...} with no duplicate URLs."""
    sources = dict(sources or {})
    seen = {s["url"] for s in sources.values()}
    for template in queries.values():
        for hit in tavily(f"{template.format(c=company)} {hint}".strip()):
            if hit["url"] not in seen:
                seen.add(hit["url"])
                sources[f"S{len(sources) + 1}"] = {
                    "url": hit["url"], "title": hit["title"], "text": hit["content"][:1500]}
    return sources
