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
            yield ("Decision-makers" if key == "people" else key.title()), value, f["tag"], f["url"] or ""
    if b["meeting_prep"].get("fit"):
        yield "Fit", b["meeting_prep"]["fit"], "Inferred", ""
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
    teal, black = (15, 118, 110), (25, 25, 25)

    def line(s, size=10, style="", color=black):
        pdf.set_font("Helvetica", style, size)
        pdf.set_text_color(*color)
        safe = s.encode("latin-1", "replace").decode("latin-1")  # built-in fonts are Latin-1 only
        pdf.multi_cell(0, size * 0.52, safe, new_x="LMARGIN", new_y="NEXT")

    line(b["company"], 20, "B", teal)
    last = None
    for section, value, tag, url in rows(b):
        if section != last:
            pdf.ln(3)
            line(section, 12, "B", teal)
            last = section
        line(f"{value}  [{tag}]")
        if url:  # short clickable link under each fact
            pdf.set_font("Helvetica", "U", 8)
            pdf.set_text_color(90, 90, 90)
            short = url[:95].encode("latin-1", "replace").decode("latin-1")
            pdf.cell(0, 4, short, link=url, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    return bytes(pdf.output())
