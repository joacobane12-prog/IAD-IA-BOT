import os
from dotenv import load_dotenv

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")


def parse_twilio_webhook(form_data: dict) -> dict:
    """
    Parse incoming Twilio WhatsApp webhook payload.
    Returns: { from_number, body, media_url }
    """
    return {
        "from_number": form_data.get("From", ""),
        "body": form_data.get("Body", "").strip(),
        "media_url": form_data.get("MediaUrl0", None),
        "profile_name": form_data.get("ProfileName", ""),
    }


def send_whatsapp_message(to_number: str, message: str) -> bool:
    """
    Send a WhatsApp message via Twilio.
    to_number should be in format: whatsapp:+1234567890
    Returns True on success.
    """
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        print(f"[whatsapp] Twilio no configurado. Mensaje para {to_number}:\n{message}")
        return False

    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        # Ensure proper format
        if not to_number.startswith("whatsapp:"):
            to_number = f"whatsapp:{to_number}"

        # Split long messages (WhatsApp limit ~4096 chars)
        chunks = _split_message(message, max_length=1500)
        for chunk in chunks:
            client.messages.create(
                from_=TWILIO_WHATSAPP_FROM,
                to=to_number,
                body=chunk,
            )

        print(f"[whatsapp] Mensaje enviado a {to_number}")
        return True
    except Exception as e:
        print(f"[whatsapp] Error enviando mensaje: {e}")
        return False


def _split_message(text: str, max_length: int = 1500) -> list[str]:
    """Split a long message into chunks at sentence boundaries."""
    if len(text) <= max_length:
        return [text]

    chunks = []
    while len(text) > max_length:
        split_at = text.rfind("\n", 0, max_length)
        if split_at == -1:
            split_at = text.rfind(". ", 0, max_length)
        if split_at == -1:
            split_at = max_length
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()

    if text:
        chunks.append(text)
    return chunks


def phone_to_session_id(from_number: str) -> str:
    """Convert WhatsApp number to a stable session ID."""
    clean = from_number.replace("whatsapp:", "").replace("+", "").replace(" ", "")
    return f"wa_{clean}"
