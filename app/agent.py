from . import db
from .extract import extract, meeting_prep
from .search import RETRY, gather
from .verify import verify_all

def research(company, hint=""):
    sources = gather(company, hint)
    brief = verify_all(extract(company, hint, sources), sources)
    # The "agent" step: notice gaps and search once more
    gaps = {}
    for key, query in RETRY.items():
        first = brief[key][0] if isinstance(brief[key], list) else brief[key]
        if first["tag"] == "Not found":
            gaps[key] = query
    if gaps:
        sources = gather(company, hint, gaps, sources)
        brief = verify_all(extract(company, hint, sources), sources)
    brief["meeting_prep"] = meeting_prep(company, brief)
    brief["company"] = company
    brief["id"] = db.save(brief)
    return brief
