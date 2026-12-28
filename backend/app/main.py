import re
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException,Request 
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.ai_analyst import explain_alert
from app.database import get_connection, init_db
from app.detection import analyze_logins
from app.geolocate import GeolocationError, lookup_ip
from app.predict import score_logins

app = FastAPI(title="TraceRoute")

init_db()


@app.get("/health")
def health():
    return {"status": "ok", "service": "traceroute"}


@app.get("/logins")
def list_logins():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM logins ORDER BY username, timestamp"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def load_alerts():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM logins ORDER BY timestamp, id"
    ).fetchall()
    conn.close()
    logins = [dict(row) for row in rows]
    alerts = analyze_logins(logins)
    if alerts:
        scores = score_logins(logins)
        for a in alerts:
            a["ml_score"] = scores[(a["username"], a["to_time"])]
    return alerts


@app.get("/alerts")
def list_alerts():
    return load_alerts()


EXPLANATION_CACHE = {}


@app.get("/alerts/explain")
def explain(username: str, to_time: str):
    key = f"{username}|{to_time}"
    if key in EXPLANATION_CACHE:
        return EXPLANATION_CACHE[key]

    match = next(
        (a for a in load_alerts()
         if a["username"] == username and a["to_time"] == to_time),
        None,
    )
    if match is None:
        raise HTTPException(status_code=404, detail="No such alert")

    result = explain_alert(match)
    if result["source"] == "ai":
        EXPLANATION_CACHE[key] = result
    return result


class LoginEvent(BaseModel):
    username: str
    ip_address: str
    timestamp: str | None = None


@app.post("/logins")
def add_login(event: LoginEvent, request: Request):
    username = event.username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.@-]{1,40}", username):
        raise HTTPException(
            status_code=422,
            detail="Username must be 1-40 characters: letters, numbers, _ . @ -",
        )

    if event.timestamp:
        try:
            when = datetime.fromisoformat(event.timestamp)
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail="Timestamp must look like 2026-11-14T09:30:00",
            )
        if when.tzinfo is not None:
            when = when.astimezone(timezone.utc).replace(tzinfo=None)
    else:
        when = datetime.now(timezone.utc).replace(tzinfo=None)
    timestamp = when.isoformat(timespec="seconds")

    try:
        place = lookup_ip(event.ip_address)
    except GeolocationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO logins
        (username, timestamp, ip_address,asn, user_agent, city, country, latitude, longitude)
        VALUES (?, ?, ?, ?, ?,?,?, ?, ?)
        """,
        (username, timestamp, place["ip_address"],place["asn"], request.headers.get("user-agent", "Unknown"),   place["city"],
         place["country"], place["latitude"], place["longitude"]),
    )
    conn.commit()
    conn.close()

    new_alerts = [
        a for a in load_alerts()
        if a["username"] == username and a["to_time"] == timestamp
    ]
    return {
        "stored": {
            "username": username,
            "timestamp": timestamp,
            "ip_address": place["ip_address"],
            "city": place["city"],
            "country": place["country"],
        },
        "alerts": new_alerts,
    }


FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")