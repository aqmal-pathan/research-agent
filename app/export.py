import csv
import io
from fpdf import FPDF

def rows(b):
    """Flatten a brief into (section, value, tag, url) rows."""
    model = b["business_model"]
    yield "Business model", model["type"], model["tag"], ""
    for f in model["evidence"]:
        yield "Evidence", f["value"], f["tag"], f["url"]
    for key in ("summary", "size", "locations", "news", "competitors", "people"):
        for f in b[key] if isinstance(b[key], list) else [b[key]]:
            value = f["value"] + (f" ({f['role']})" if f.get("role") else "")
            yield key.title(), value, f["tag"], f["url"] or ""
    for q in b["meeting_prep"].get("questions", []):
        yield "Discovery question", q, "Inferred", ""
    for o in b["meeting_prep"].get("objections", []):
        yield "Objection", f"{o['objection']} Response: {o['response']}", "Inferred", ""

def to_csv(b):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["section", "value", "confidence", "source"])
    for row in rows(b):  # the quote mark stops spreadsheet formula injection
        writer.writerow(["'" + str(x) if str(x)[:1] in ("=", "+", "-", "@") else x for x in row])
    return out.getvalue()

def to_pdf(b):
    pdf = FPDF()
    pdf.add_page()

    def line(s, size=10):
        pdf.set_font("Helvetica", size=size)
        safe = s.encode("latin-1", "replace").decode("latin-1")  # built-in fonts are Latin-1 only
        pdf.multi_cell(0, 6, safe, new_x="LMARGIN", new_y="NEXT")

    line(b["company"], 16)
    for section, value, tag, url in rows(b):
        line(f"{section}: {value} [{tag}] {url}")
    return bytes(pdf.output())
