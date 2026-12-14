# Company Research Agent (FuelON Bharat)

An AI-powered B2B company research and sales meeting-prep agent built with **FastAPI**, **Gemini**, **Tavily**, and **SQLAlchemy**. Enter a company name (or upload a CSV batch) to generate a source-verified meeting brief tailored to **FuelON Bharat**, export it as PDF/CSV/JSON, and test inbound/outbound delivery via WhatsApp or the built-in WhatsApp simulator.

---

## Key Features

- **Source-Verified Research & Hallucination Guard:** Every extracted fact is cross-checked against retrieved web sources and tagged as `Verified`, `Inferred`, or `Not found` with clickable source links and expandable **Show proof** quotes.
- **Business Model Classification:** Classifies prospects as `B2B`, `B2C`, `Both`, or `Unknown` with plain-language supporting evidence.
- **Structured Company Profile:** Extracts company summary, size, locations, recent news, 2–3 closest competitors, and leadership/decision-makers.
- **FuelON Bharat Sales Qualification & Meeting Prep:** Generates an honest fit assessment, 3 tailored discovery questions, and 2 likely objections with suggested responses.
- **Single & Batch CSV Research:** Research individual companies (with an optional website/city hint) or upload a CSV (`company,hint`) of up to 5 companies at once.
- **History & Multi-Format Export:** Saves all generated briefs to PostgreSQL (or local SQLite) and exports any brief to **PDF**, **CSV**, or **JSON**.
- **WhatsApp Cloud API + Simulator Fallback:**
  - Implements Meta WhatsApp Cloud API outbound messaging (`/send/{brief_id}`) and HMAC-SHA256 verified webhooks (`/webhook`).
  - Includes a built-in **WhatsApp simulator** (`/simulate`) and automatic simulator fallback (`WA_SIMULATE=true`) so anyone can test inbound and outbound WhatsApp flows without needing a whitelisted Meta sandbox number.

---

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, HTTPX
- **AI & Search:** Google Gemini (`gemini-3.5-flash-lite`), Tavily Web Search API
- **Database:** SQLAlchemy + PostgreSQL (`psycopg[binary]` / Neon) with automatic SQLite fallback locally
- **Frontend & Exports:** Jinja2 templates (`app/templates/page.html`), `fpdf2` (PDF), CSV, JSON
- **Deployment:** Render

---

## Project Structure

```text
research-agent/
├── app/
│   ├── main.py          # FastAPI routes (UI, research, CSV batch, export, WhatsApp)
│   ├── agent.py         # Orchestrates search, extraction, verification & meeting prep
│   ├── search.py        # Web search & source retrieval
│   ├── extract.py       # Gemini JSON extraction & FuelON Bharat meeting prep prompts
│   ├── verify.py        # Quote/source verification and confidence tagging
│   ├── export.py        # PDF, CSV, and JSON brief exporters
│   ├── whatsapp.py      # Meta Cloud API client, HMAC verification & simulator fallback
│   └── templates/
│       └── page.html    # Web UI (research form, brief cards, WhatsApp simulator, history)
├── requirements.txt
└── .env.example