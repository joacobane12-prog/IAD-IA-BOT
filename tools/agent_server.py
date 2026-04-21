import os
import uuid
import json
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Local imports
import sys
sys.path.insert(0, str(Path(__file__).parent))

from claude_agent import chat, get_session
from lead_capture import save_lead
from notify_lead import notify_new_lead
from whatsapp_handler import parse_twilio_webhook, send_whatsapp_message, phone_to_session_id

# Paths
BASE_DIR = Path(__file__).parent.parent
FRONTEND_DIR = BASE_DIR / "frontend" / "widget"

PORT = int(os.getenv("PORT", "8000"))

# Track contact quality per session: 0=nada, 1=rubro, 2=teléfono/email, 3=nombre+contacto
_session_contact_score: dict[str, int] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"\n✅ iad AI Agent Server corriendo en http://localhost:{PORT}")
    print("   Chat:      http://localhost:{PORT}/")
    print("   WhatsApp:  POST http://localhost:{PORT}/whatsapp\n")
    yield


app = FastAPI(title="iad AI Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static frontend files
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# ─── Models ─────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    session_id: str = ""
    channel: str = "web"


class ChatResponse(BaseModel):
    response: str
    session_id: str
    lead_detected: bool = False


# ─── Routes ─────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_chat():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return HTMLResponse(content=index_file.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>iad AI Agent</h1><p>Frontend not found. Run the full setup.</p>")


@app.get("/style.css")
async def serve_css():
    css_file = FRONTEND_DIR / "style.css"
    if css_file.exists():
        return FileResponse(str(css_file), media_type="text/css")
    return JSONResponse({"error": "CSS not found"}, status_code=404)


@app.get("/embed.js")
@app.get("/widget.js")
async def serve_widget():
    widget_file = FRONTEND_DIR / "widget.js"
    if widget_file.exists():
        return FileResponse(str(widget_file), media_type="application/javascript")
    return JSONResponse({"error": "Widget not found"}, status_code=404)


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest, background_tasks: BackgroundTasks):
    session_id = req.session_id or str(uuid.uuid4())

    result = chat(session_id=session_id, user_message=req.message)

    if result["lead_detected"] or _message_has_contact_info(req.message):
        background_tasks.add_task(
            _process_lead,
            session_id=session_id,
            user_message=req.message,
            channel=req.channel,
        )

    return ChatResponse(
        response=result["response"],
        session_id=session_id,
        lead_detected=result["lead_detected"],
    )


@app.post("/whatsapp")
async def whatsapp_webhook(request: Request, background_tasks: BackgroundTasks):
    """Twilio WhatsApp webhook endpoint."""
    form_data = dict(await request.form())
    parsed = parse_twilio_webhook(form_data)

    if not parsed["body"]:
        return JSONResponse({"status": "empty message"})

    session_id = phone_to_session_id(parsed["from_number"])
    result = chat(session_id=session_id, user_message=parsed["body"])

    # Send reply via Twilio
    background_tasks.add_task(
        send_whatsapp_message,
        to_number=parsed["from_number"],
        message=result["response"],
    )

    if result["lead_detected"] or _message_has_contact_info(parsed["body"]):
        background_tasks.add_task(
            _process_lead,
            session_id=session_id,
            user_message=parsed["body"],
            channel="whatsapp",
            phone=parsed["from_number"],
        )

    # Return TwiML empty response (Twilio expects this)
    return HTMLResponse(
        content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
        media_type="text/xml",
    )


@app.get("/health")
async def health():
    return {"status": "ok", "service": "iad AI Agent"}


# ─── Background tasks ────────────────────────────────────────────────────────

def _contact_score(contact: dict) -> int:
    score = 0
    if contact.get("rubro"): score += 1
    if contact.get("phone") or contact.get("email"): score += 1
    if contact.get("name"): score += 1
    return score


def _message_has_contact_info(message: str) -> bool:
    import re
    has_phone = bool(re.search(r"\b\d{8,}\b", message))
    has_email = bool(re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", message))
    return has_phone or has_email


def _process_lead(
    session_id: str,
    user_message: str,
    channel: str,
    phone: str = "",
):
    """Save lead and notify. Re-fires if contact info quality improved."""
    history = get_session(session_id)
    contact = _extract_contact_with_claude(history, phone)
    new_score = _contact_score(contact)

    prev_score = _session_contact_score.get(session_id, -1)
    if new_score <= prev_score:
        return  # No new info, skip
    _session_contact_score[session_id] = new_score

    snippet_lines = []
    for msg in history[-8:]:
        role = "Usuario" if msg["role"] == "user" else "Agente"
        snippet_lines.append(f"{role}: {msg['content'][:300]}")
    snippet = "\n".join(snippet_lines)

    save_lead(
        name=contact.get("name", ""),
        email=contact.get("email", ""),
        phone=contact.get("phone", ""),
        rubro=contact.get("rubro", ""),
        channel=channel,
        first_message=user_message,
        session_id=session_id,
    )

    notify_new_lead(
        name=contact.get("name", ""),
        email=contact.get("email", ""),
        phone=contact.get("phone", ""),
        rubro=contact.get("rubro", ""),
        channel=channel,
        conversation_snippet=snippet,
        session_id=session_id,
    )


def _extract_contact_with_claude(history: list[dict], fallback_phone: str = "") -> dict:
    """Use Claude Haiku to extract name, email, phone and rubro from conversation."""
    import re
    from claude_agent import client

    full_conv = "\n".join(
        f"{'Usuario' if m['role'] == 'user' else 'Agente'}: {m['content'][:300]}"
        for m in history[-14:]
    )

    prompt = f"""Extraé los datos de contacto del usuario de esta conversación.
Respondé SOLO con JSON válido, sin texto adicional:
{{"name": "nombre completo o cadena vacía", "email": "email o cadena vacía", "phone": "teléfono o cadena vacía", "rubro": "tipo de negocio o cadena vacía"}}

Conversación:
{full_conv}"""

    try:
        result = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=150,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = result.content[0].text.strip()
        start, end = raw.find("{"), raw.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(raw[start:end])
            if fallback_phone and not data.get("phone"):
                data["phone"] = fallback_phone
            return data
    except Exception as e:
        print(f"[extract_contact] Error: {e}")

    # Regex fallback
    contact = {"name": "", "email": "", "phone": fallback_phone, "rubro": ""}
    full_text = " ".join(m["content"] for m in history if m["role"] == "user")
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", full_text)
    if email_match:
        contact["email"] = email_match.group()
    phone_match = re.search(r"\b\d{8,}\b", full_text)
    if phone_match:
        contact["phone"] = phone_match.group()
    return contact


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("agent_server:app", host="0.0.0.0", port=PORT, reload=True)
