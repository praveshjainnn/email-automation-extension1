"""
Gmail Service — Gmail API integration for reading and forwarding emails.
Uses OAuth2 credentials. Falls back to mock data in development.
"""
import base64
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from config import settings


def _build_gmail_service(credentials_json: Optional[str] = None):
    """Build an authorized Gmail API service instance."""
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        if not credentials_json:
            return None

        creds_data = json.loads(credentials_json)
        creds = Credentials(
            token=creds_data.get("access_token"),
            refresh_token=creds_data.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
        )
        service = build("gmail", "v1", credentials=creds)
        return service
    except Exception as e:
        print(f"[Gmail Service] Build error: {e}")
        return None


def get_email_list(
    credentials_json: str,
    max_results: int = 20,
    query: str = "in:inbox"
) -> List[Dict[str, Any]]:
    """
    Fetch a list of emails from user's Gmail inbox.
    Returns list of dicts with basic email metadata.
    """
    service = _build_gmail_service(credentials_json)
    if not service:
        return _mock_email_list()

    try:
        result = service.users().messages().list(
            userId="me",
            maxResults=max_results,
            q=query
        ).execute()

        messages = result.get("messages", [])
        emails = []

        for msg in messages:
            msg_data = service.users().messages().get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["Subject", "From", "To", "Cc", "Date"]
            ).execute()
            emails.append(_parse_message_metadata(msg_data))

        return emails

    except Exception as e:
        print(f"[Gmail Service] List error: {e}")
        return _mock_email_list()


def get_email_full(
    credentials_json: str,
    message_id: str
) -> Optional[Dict[str, Any]]:
    """
    Fetch full email content including body.
    """
    service = _build_gmail_service(credentials_json)
    if not service:
        return _mock_full_email(message_id)

    try:
        msg_data = service.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()
        return _parse_message_full(msg_data)
    except Exception as e:
        print(f"[Gmail Service] GetFull error: {e}")
        return _mock_full_email(message_id)


def forward_email(
    credentials_json: str,
    original_message_id: str,
    to_emails: List[str],
    cc_emails: List[str] = [],
    mediator_note: str = ""
) -> bool:
    """
    Forward an email to specified recipients with an optional mediator note.
    """
    service = _build_gmail_service(credentials_json)
    if not service:
        print(f"[Gmail Service] Mock forward to: {to_emails}")
        return True

    try:
        # Get the original message
        original = service.users().messages().get(
            userId="me", id=original_message_id, format="raw"
        ).execute()

        # Build forward message
        forward_body = _build_forward_body(original, to_emails, cc_emails, mediator_note)

        # Send
        service.users().messages().send(
            userId="me",
            body={"raw": forward_body}
        ).execute()

        return True
    except Exception as e:
        print(f"[Gmail Service] Forward error: {e}")
        return False


# ─── Parsing Helpers ──────────────────────────────────────────────────────────

def _parse_message_metadata(msg: Dict) -> Dict[str, Any]:
    """Extract headers from Gmail metadata format."""
    headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
    return {
        "message_id": msg.get("id"),
        "thread_id": msg.get("threadId"),
        "subject": headers.get("Subject", "(No Subject)"),
        "from": headers.get("From", ""),
        "to": _parse_email_list(headers.get("To", "")),
        "cc": _parse_email_list(headers.get("Cc", "")),
        "date": headers.get("Date", ""),
        "snippet": msg.get("snippet", ""),
        "labels": msg.get("labelIds", []),
    }


def _parse_message_full(msg: Dict) -> Dict[str, Any]:
    """Parse full Gmail message including body."""
    meta = _parse_message_metadata(msg)
    body = _extract_body(msg.get("payload", {}))
    meta["body"] = body
    return meta


def _extract_body(payload: Dict) -> str:
    """Recursively extract plain text body from Gmail payload."""
    mime_type = payload.get("mimeType", "")
    if mime_type == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore")
    elif "parts" in payload:
        for part in payload["parts"]:
            result = _extract_body(part)
            if result:
                return result
    return ""


def _parse_email_list(header_value: str) -> List[str]:
    """Parse comma-separated email addresses."""
    if not header_value:
        return []
    return [e.strip() for e in header_value.split(",") if e.strip()]


def _build_forward_body(original: Dict, to: List[str], cc: List[str], note: str) -> str:
    """Build a base64-encoded forward message."""
    import email.mime.text
    import email.mime.multipart

    msg = email.mime.multipart.MIMEMultipart()
    msg["To"] = ", ".join(to)
    if cc:
        msg["Cc"] = ", ".join(cc)
    msg["Subject"] = f"Fwd: [Mediated Communication]"

    body_text = f"[Mediator Note]: {note}\n\n--- Forwarded Message ---\n"
    msg.attach(email.mime.text.MIMEText(body_text, "plain"))

    return base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")


# ─── Mock Data (Development) ──────────────────────────────────────────────────

def _mock_email_list() -> List[Dict[str, Any]]:
    """Return mock emails for development/testing."""
    return [
        {
            "message_id": "mock_001",
            "subject": "NBA Accreditation Documents Submission — Deadline 28 Feb",
            "from": "registrar@institution.edu",
            "to": ["dean.engineering@institution.edu"],
            "cc": [],
            "date": "Thu, 20 Feb 2025 09:00:00 +0530",
            "snippet": "All departments must submit their NBA documentation by 28 February...",
        },
        {
            "message_id": "mock_002",
            "subject": "Budget Approval Required — Department Lab Equipment",
            "from": "hod.cse@institution.edu",
            "to": ["dean.engineering@institution.edu"],
            "cc": [],
            "date": "Thu, 20 Feb 2025 10:30:00 +0530",
            "snippet": "Requesting approval for lab equipment purchase of Rs. 2,50,000...",
        },
        {
            "message_id": "mock_003",
            "subject": "Faculty Meeting — Department Schedule Update",
            "from": "dean.engineering@institution.edu",
            "to": ["hod.cse@institution.edu", "hod.ece@institution.edu"],
            "cc": [],
            "date": "Thu, 20 Feb 2025 11:00:00 +0530",
            "snippet": "The faculty meeting scheduled for Friday has been rescheduled...",
        },
    ]


def _mock_full_email(message_id: str) -> Dict[str, Any]:
    """Return a mock full email for development."""
    mock_emails = {
        "mock_001": {
            "message_id": "mock_001",
            "subject": "NBA Accreditation Documents Submission — Deadline 28 Feb",
            "from": "registrar@institution.edu",
            "to": ["dean.engineering@institution.edu"],
            "cc": [],
            "date": "Thu, 20 Feb 2025 09:00:00 +0530",
            "body": (
                "Dear Dean,\n\n"
                "This is to inform you that all departments are required to submit their NBA "
                "accreditation documents by 28th February 2025.\n\n"
                "Please ensure the following are included:\n"
                "1. Course completion reports\n"
                "2. Faculty qualification certificates\n"
                "3. Lab utilization records\n\n"
                "Non-compliance will result in accreditation delays.\n\n"
                "Regards,\nRegistrar"
            ),
            "snippet": "All departments must submit their NBA documentation by 28 February...",
        }
    }
    return mock_emails.get(message_id, {
        "message_id": message_id,
        "subject": "Sample Email",
        "from": "sender@institution.edu",
        "to": [],
        "cc": [],
        "body": "This is a sample email body for testing.",
        "snippet": "Sample email body...",
    })
