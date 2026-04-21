import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

RESEND_API_KEY     = os.getenv("RESEND_API_KEY", "")
NOTIFICATION_EMAIL = os.getenv("NOTIFICATION_EMAIL", "joacobane12@gmail.com")
FROM_EMAIL         = "iad AI <onboarding@resend.dev>"


def notify_new_lead(
    name: str = "",
    email: str = "",
    phone: str = "",
    rubro: str = "",
    channel: str = "web",
    conversation_snippet: str = "",
    session_id: str = "",
) -> bool:
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M")
    subject   = f"🔥 Nuevo lead iad AI — {name or 'Sin nombre'} ({rubro or 'Sin rubro'})"

    html = f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#f4f5f7;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f5f7;padding:32px 16px;">
  <tr><td align="center">
    <table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,0.08);">

      <!-- Header -->
      <tr><td style="background:#0D1B2A;padding:28px 32px;">
        <p style="margin:0;font-size:22px;font-weight:800;color:#F5A623;letter-spacing:-0.5px;">iad AI</p>
        <p style="margin:6px 0 0;font-size:13px;color:#7a8a9a;">Nuevo lead · {timestamp}</p>
      </td></tr>

      <!-- Alert bar -->
      <tr><td style="background:#FFF8EC;padding:14px 32px;border-left:4px solid #F5A623;">
        <p style="margin:0;font-size:14px;color:#92580a;font-weight:600;">
          ⚡ Acción requerida: contactar en las próximas horas para coordinar la demo.
        </p>
      </td></tr>

      <!-- Lead data -->
      <tr><td style="padding:28px 32px 0;">
        <p style="margin:0 0 16px;font-size:11px;font-weight:700;color:#9aa3ae;letter-spacing:0.08em;text-transform:uppercase;">Datos del lead</p>
        <table width="100%" cellpadding="0" cellspacing="0">
          {_row("Nombre",   name  or "—")}
          {_row("Email",    email or "—")}
          {_row("Teléfono", phone or "—")}
          {_row("Rubro",    rubro or "—")}
          {_row("Canal",    channel.capitalize())}
        </table>
      </td></tr>

      <!-- Conversation -->
      {"" if not conversation_snippet else f'''
      <tr><td style="padding:24px 32px 0;">
        <p style="margin:0 0 10px;font-size:11px;font-weight:700;color:#9aa3ae;letter-spacing:0.08em;text-transform:uppercase;">Conversación</p>
        <div style="background:#f7f8fa;border-radius:8px;padding:16px;font-size:13px;color:#444;line-height:1.6;white-space:pre-wrap;">{conversation_snippet}</div>
      </td></tr>'''}

      <!-- Footer -->
      <tr><td style="padding:28px 32px;border-top:1px solid #eef0f3;margin-top:24px;">
        <p style="margin:0;font-size:12px;color:#b0b8c4;">Session ID: {session_id}</p>
      </td></tr>

    </table>
  </td></tr>
</table>
</body>
</html>"""

    if not RESEND_API_KEY:
        _console_fallback(name, email, phone, rubro, channel, timestamp)
        return True

    try:
        import resend
        resend.api_key = RESEND_API_KEY
        params: resend.Emails.SendParams = {
            "from": FROM_EMAIL,
            "to": [NOTIFICATION_EMAIL],
            "subject": subject,
            "html": html,
        }
        resp = resend.Emails.send(params)
        print(f"[notify_lead] Email enviado ✅  id={resp.get('id')}  → {NOTIFICATION_EMAIL}")
        return True
    except Exception as e:
        print(f"[notify_lead] Error Resend: {e}")

    _console_fallback(name, email, phone, rubro, channel, timestamp)
    return False


def _row(label: str, value: str) -> str:
    return f"""<tr>
      <td style="padding:8px 0;font-size:13px;color:#6b7280;width:110px;vertical-align:top;">{label}</td>
      <td style="padding:8px 0;font-size:13px;color:#111827;font-weight:500;">{value}</td>
    </tr>"""


def _console_fallback(name, email, phone, rubro, channel, timestamp):
    print(f"\n{'='*50}\nNUEVO LEAD IAD AI — {timestamp}")
    print(f"  Nombre:   {name or '—'}")
    print(f"  Email:    {email or '—'}")
    print(f"  Teléfono: {phone or '—'}")
    print(f"  Rubro:    {rubro or '—'}")
    print(f"  Canal:    {channel}\n{'='*50}\n")


if __name__ == "__main__":
    print("Enviando email de prueba...")
    result = notify_new_lead(
        name="Nicolas Piaggio",
        email="test@example.com",
        phone="097572591",
        rubro="Barbería",
        channel="web",
        conversation_snippet="Usuario: Hola, tengo una barbería\nAgente: ¡Genial! ¿Cómo gestionás los turnos hoy?\nUsuario: Por WhatsApp, quiero automatizarlo",
        session_id="test-resend-001",
    )
    print("Resultado:", "✅ OK" if result else "❌ Falló")
