from . import db
from .extract import extract, meeting_prep
from .search import RETRY, gather
from .validate import NotACompany, clean_company, mentioned
from .verify import verify_all

def research(company, hint=""):
    company = clean_company(company)  # raises NotACompany for junk input
    sources = gather(company, hint)
    if not mentioned(company, sources):
        raise NotACompany(f"I couldn't find web results about “{company[:40]}”. "
                          "Check the spelling, or add a hint such as the city.")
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