import os
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SHEETS_ID = os.getenv("GOOGLE_SHEETS_ID", "")
SHEET_NAME = "iad_AI_Leads"
CREDENTIALS_FILE = Path(__file__).parent.parent / "credentials.json"
TOKEN_FILE = Path(__file__).parent.parent / "token.json"

HEADERS = [
    "Timestamp", "Nombre", "Email", "Telefono",
    "Rubro", "Canal", "Primer_Mensaje", "Session_ID"
]


def _get_sheet():
    """Return the gspread worksheet, creating headers if the sheet is new."""
    import gspread
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), scopes)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            from google_auth_oauthlib.flow import InstalledAppFlow
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), scopes)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())

    gc = gspread.authorize(creds)

    try:
        spreadsheet = gc.open_by_key(SHEETS_ID)
    except Exception:
        spreadsheet = gc.create("iad AI Leads")

    try:
        worksheet = spreadsheet.worksheet(SHEET_NAME)
    except Exception:
        worksheet = spreadsheet.add_worksheet(title=SHEET_NAME, rows=1000, cols=len(HEADERS))
        worksheet.append_row(HEADERS)

    # Add headers if sheet is empty
    if worksheet.row_count < 1 or not worksheet.row_values(1):
        worksheet.append_row(HEADERS)

    return worksheet


def save_lead(
    name: str = "",
    email: str = "",
    phone: str = "",
    rubro: str = "",
    channel: str = "web",
    first_message: str = "",
    session_id: str = "",
) -> bool:
    """
    Append a lead row to Google Sheets.
    Returns True on success, False on failure.
    Falls back to local JSON file if Sheets is unavailable.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = [timestamp, name, email, phone, rubro, channel, first_message[:300], session_id]

    # Try Google Sheets first
    if SHEETS_ID and (CREDENTIALS_FILE.exists() or TOKEN_FILE.exists()):
        try:
            ws = _get_sheet()
            ws.append_row(row)
            print(f"[lead_capture] Lead guardado en Google Sheets: {name} | {email}")
            return True
        except Exception as e:
            print(f"[lead_capture] Error con Google Sheets: {e}. Guardando en archivo local.")

    # Fallback: local JSON file
    return _save_lead_local(row)


def _save_lead_local(row: list) -> bool:
    """Fallback: save lead to .tmp/leads.json"""
    tmp_dir = Path(__file__).parent.parent / ".tmp"
    tmp_dir.mkdir(exist_ok=True)
    leads_file = tmp_dir / "leads.json"

    leads = []
    if leads_file.exists():
        try:
            leads = json.loads(leads_file.read_text())
        except Exception:
            leads = []

    leads.append(dict(zip(HEADERS, row)))
    leads_file.write_text(json.dumps(leads, ensure_ascii=False, indent=2))
    print(f"[lead_capture] Lead guardado localmente en {leads_file}")
    return True


if __name__ == "__main__":
    # Quick test
    result = save_lead(
        name="Test Usuario",
        email="test@example.com",
        phone="+598 99 123456",
        rubro="Barbería",
        channel="web",
        first_message="Hola, quiero saber más sobre el plan pro",
        session_id="test-session-001",
    )
    print("Resultado:", result)
