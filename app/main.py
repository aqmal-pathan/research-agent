import csv
import io
import json
import os
from pathlib import Path
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import PlainTextResponse
from fastapi.templating import Jinja2Templates
from . import db, export, whatsapp
from .agent import research
from .validate import NotACompany, clean_company

app = FastAPI()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
seen = set()  # WhatsApp message IDs already handled

def page(request, **data):
    return templates.TemplateResponse(request, "page.html", {"history": db.history(), **data})

def load(brief_id):
    brief = db.get(brief_id)
    if not brief:
        raise HTTPException(404, "Brief not found")
    return brief

@app.get("/")
def home(request: Request):
    return page(request)

@app.post("/research")
def run(request: Request, company: str = Form(""), hint: str = Form(""),
        file: UploadFile | None = File(None)):
    if file and file.filename:  # CSV: company,hint
        table = csv.reader(io.StringIO(file.file.read().decode("utf-8-sig")))
        jobs = [(r[0].strip(), r[1].strip() if len(r) > 1 else "") for r in table
                if r and r[0].strip() and r[0].strip().lower() != "company"]
    else:
        jobs = [(company.strip(), hint.strip())] if company.strip() else []
    briefs, errors = [], []
    for name, extra in jobs[:5]:
        try:
            briefs.append(research(name, extra))
        except NotACompany as e:  # a message meant for the user
            errors.append(str(e))
        except Exception as e:
            print(name, repr(e))  # details stay in the server log
            errors.append(f"{name}: research failed ({type(e).__name__}). Try again.")
    if len(jobs) > 5:
        errors.append("Only the first 5 companies were processed.")
    return page(request, briefs=briefs, errors=errors)

@app.get("/brief/{brief_id}")
def show(request: Request, brief_id: int):
    return page(request, briefs=[load(brief_id)])

@app.get("/export/{brief_id}.{fmt}")
def download(brief_id: int, fmt: str):
    brief = load(brief_id)
    makers = {"json": (lambda b: json.dumps(b, indent=2), "application/json"),
              "csv": (export.to_csv, "text/csv"),
              "pdf": (export.to_pdf, "application/pdf")}
    if fmt not in makers:
        raise HTTPException(404, "Unknown format")
    make, mime = makers[fmt]
    return Response(make(brief), media_type=mime,
                    headers={"Content-Disposition": f"attachment; filename=brief-{brief_id}.{fmt}"})

@app.post("/send/{brief_id}")
def send(request: Request, brief_id: int, number: str = Form(...)):
    brief = load(brief_id)
    clean_num = number.strip().lstrip("+")
    text = whatsapp.summary(brief)
    try:
        sent_live = whatsapp.send(clean_num, text)
        if sent_live:
            note = f"WhatsApp accepted the message for +{clean_num}."
        else:
            note = f"Simulated WhatsApp send to +{clean_num} (simulator mode)."
    except Exception as e:
        print(repr(e))
        note = f"Meta sandbox unavailable — simulated WhatsApp send to +{clean_num} instead."
    return page(request, briefs=[brief], errors=[note], reply=text)
@app.post("/simulate")
def simulate(request: Request, message: str = Form(...)):
    try:
        brief = research(message.strip())
    except NotACompany as e:  # show the same reply WhatsApp would get
        return page(request, errors=[str(e)], reply=str(e))
    return page(request, briefs=[brief], reply=whatsapp.summary(brief))

@app.get("/webhook")
def verify_webhook(request: Request):
    q = request.query_params
    token = os.getenv("WA_VERIFY_TOKEN")
    if token and q.get("hub.verify_token") == token:
        return PlainTextResponse(q.get("hub.challenge", ""))
    raise HTTPException(403)

def reply_to(sender, company):
    try:
        company = clean_company(company)  # reject junk before saying "Researching..."
        whatsapp.send(sender, f"Researching {company}. This takes about a minute.")
        whatsapp.send(sender, whatsapp.summary(research(company)))
    except NotACompany as e:
        whatsapp.send(sender, str(e))
    except Exception as e:
        print("WhatsApp job failed:", repr(e))

@app.post("/webhook")
async def incoming(request: Request, tasks: BackgroundTasks):
    raw = await request.body()
    if not whatsapp.valid_signature(raw, request.headers.get("x-hub-signature-256")):
        raise HTTPException(403)
    for msg_id, sender, body in whatsapp.messages(json.loads(raw)):
        if msg_id not in seen:  # Meta retries, so skip duplicates
            seen.add(msg_id)
            tasks.add_task(reply_to, sender, body.strip()[:100])
    return {"ok": True}  # answer fast, research in the background