import json
import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, text

# SQLite on your laptop, Postgres (Neon) when DATABASE_URL is set
engine = create_engine(os.getenv("DATABASE_URL") or "sqlite:///briefs.db", pool_pre_ping=True)
ID = "SERIAL PRIMARY KEY" if engine.name == "postgresql" else "INTEGER PRIMARY KEY"
with engine.begin() as c:
    c.execute(text(f"CREATE TABLE IF NOT EXISTS briefs (id {ID}, company TEXT, created TEXT, data TEXT)"))

def save(brief):
    with engine.begin() as c:
        return c.execute(text("INSERT INTO briefs (company, created, data) VALUES (:c, :t, :d) RETURNING id"),
                         {"c": brief["company"], "d": json.dumps(brief),
                          "t": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}).scalar()

def get(brief_id):
    with engine.connect() as c:
        data = c.execute(text("SELECT data FROM briefs WHERE id = :i"), {"i": brief_id}).scalar()
    return {**json.loads(data), "id": brief_id} if data else None

def history():
    with engine.connect() as c:
        return c.execute(text("SELECT id, company, created FROM briefs ORDER BY id DESC LIMIT 50")).fetchall()
