"""
AI Service — Gemini API integration for email intelligence.
Handles: summarization, intent classification, action extraction, department detection.
"""
import json
import re
from typing import List, Dict, Any, Optional
from config import settings

# Try to import Gemini; fall back to mock if key not configured
try:
    import google.generativeai as genai
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "your_gemini_api_key_here":
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _model = genai.GenerativeModel("gemini-pro")
        _gemini_available = True
    else:
        _gemini_available = False
except ImportError:
    _gemini_available = False


def _call_gemini(prompt: str) -> str:
    """Call Gemini API and return text response."""
    if not _gemini_available:
        return ""
    try:
        response = _model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[AI Service] Gemini error: {e}")
        return ""


def _extract_json_from_response(text: str) -> Any:
    """Safely parse JSON from LLM response."""
    if not text:
        return None
    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try extracting JSON block
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass
    # Try to find first JSON object or array
    match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    return None


# ─── Intent Classification ────────────────────────────────────────────────────

VALID_INTENTS = [
    "Informational", "Action Required", "Approval Required",
    "Compliance", "Financial", "Urgent", "Unknown"
]

VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]


def classify_intent(subject: str, body: str) -> Dict[str, str]:
    """
    Classify the email intent and priority.
    Returns: {"intent": ..., "priority": ...}
    """
    prompt = f"""
You are an AI assistant for institutional email governance.
Classify the following email.

EMAIL SUBJECT: {subject}
EMAIL BODY (first 1000 chars): {body[:1000]}

Respond with ONLY a JSON object like:
{{
  "intent": "<one of: Informational | Action Required | Approval Required | Compliance | Financial | Urgent>",
  "priority": "<one of: Low | Medium | High | Critical>"
}}

Rules:
- Urgent = time-sensitive, deadline < 24h, emergency
- Action Required = something must be done by a recipient
- Approval Required = explicit sign-off or permission needed
- Financial = budget, funds, payment, invoice related
- Compliance = policy, regulation, audit, accreditation
- Informational = general notice, FYI, announcement
"""
    raw = _call_gemini(prompt)
    result = _extract_json_from_response(raw)

    if result and isinstance(result, dict):
        intent = result.get("intent", "Unknown")
        priority = result.get("priority", "Medium")
        if intent not in VALID_INTENTS:
            intent = _keyword_intent_fallback(subject, body)
        if priority not in VALID_PRIORITIES:
            priority = "Medium"
        return {"intent": intent, "priority": priority}

    # Fallback: keyword-based classification
    return {
        "intent": _keyword_intent_fallback(subject, body),
        "priority": _keyword_priority_fallback(subject, body),
    }


def _keyword_intent_fallback(subject: str, body: str) -> str:
    text = (subject + " " + body).lower()
    if any(w in text for w in ["urgent", "immediately", "asap", "emergency", "critical"]):
        return "Urgent"
    if any(w in text for w in ["approve", "approval", "sign off", "authorize", "permission"]):
        return "Approval Required"
    if any(w in text for w in ["comply", "compliance", "regulation", "audit", "policy", "nba", "naac"]):
        return "Compliance"
    if any(w in text for w in ["budget", "payment", "invoice", "fund", "finance", "cost", "expenditure"]):
        return "Financial"
    if any(w in text for w in ["please", "submit", "complete", "deadline", "action", "required", "must"]):
        return "Action Required"
    return "Informational"


def _keyword_priority_fallback(subject: str, body: str) -> str:
    text = (subject + " " + body).lower()
    if any(w in text for w in ["urgent", "emergency", "immediately", "asap", "critical"]):
        return "Critical"
    if any(w in text for w in ["deadline", "tomorrow", "today", "pending", "important"]):
        return "High"
    if any(w in text for w in ["please", "request", "required", "submit"]):
        return "Medium"
    return "Low"


# ─── Email Summarization ──────────────────────────────────────────────────────

def summarize_email(subject: str, body: str, sender_role: Optional[str] = None) -> str:
    """Generate a 3-4 line summary of the email."""
    role_ctx = f"from the {sender_role}" if sender_role else ""
    prompt = f"""
You are summarizing an official institutional email {role_ctx}.

SUBJECT: {subject}
BODY: {body[:2000]}

Write a concise 3-4 sentence summary for the institutional mediator.
Focus on: who sent it, what it requires, any deadlines, and which departments are involved.
Be formal and factual. No bullet points, just prose.
"""
    result = _call_gemini(prompt)
    if result:
        return result

    # Fallback: structured summary
    first_200 = body[:200].replace("\n", " ").strip()
    return (
        f"Email regarding '{subject}' received from {sender_role or 'an institutional authority'}. "
        f"Content preview: {first_200}... "
        f"Please review the full email for complete details and required actions."
    )


# ─── Action Extraction ────────────────────────────────────────────────────────

def extract_actions(subject: str, body: str) -> List[str]:
    """Extract a list of actionable items from the email."""
    prompt = f"""
Extract ALL action items from this institutional email.

SUBJECT: {subject}
BODY: {body[:2000]}

Respond with ONLY a JSON array of action strings. Example:
["Submit attendance report by Friday", "Schedule meeting with HOD", "Update curriculum document"]

If no actions found, return [].
"""
    raw = _call_gemini(prompt)
    result = _extract_json_from_response(raw)
    if isinstance(result, list):
        return [str(a) for a in result if a]

    # Fallback: sentence-based extraction
    actions = []
    sentences = body.split(".")
    action_words = ["submit", "complete", "send", "forward", "schedule", "arrange",
                    "prepare", "update", "notify", "inform", "review", "approve",
                    "confirm", "ensure", "provide", "attend", "fill"]
    for sentence in sentences:
        s = sentence.strip()
        if len(s) > 10 and any(w in s.lower() for w in action_words):
            actions.append(s + ".")
    return actions[:5]  # Max 5 action items


# ─── Deadline Extraction ──────────────────────────────────────────────────────

def extract_deadlines(subject: str, body: str) -> List[str]:
    """Extract deadlines and time-sensitive information."""
    prompt = f"""
Extract all deadlines and time references from this email.

SUBJECT: {subject}
BODY: {body[:2000]}

Respond with ONLY a JSON array of deadline strings. Example:
["Submit report by 15 March 2025", "Meeting on 20th Feb at 3pm", "Response expected within 48 hours"]

If none found, return [].
"""
    raw = _call_gemini(prompt)
    result = _extract_json_from_response(raw)
    if isinstance(result, list):
        return [str(d) for d in result if d]

    # Fallback: date/time pattern matching
    import re
    patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:,\s*\d{4})?\b",
        r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        r"\b(?:today|tomorrow|by end of day|within \d+ (?:hours?|days?|weeks?))\b",
    ]
    deadlines = []
    for pattern in patterns:
        matches = re.findall(pattern, body, re.IGNORECASE)
        deadlines.extend(matches)
    return list(set(deadlines))[:5]


# ─── Department Detection ─────────────────────────────────────────────────────

DEPARTMENT_KEYWORDS: Dict[str, List[str]] = {
    "Computer Science": ["cse", "computer science", "programming", "software", "it department", "coding", "algorithm"],
    "Electronics": ["ece", "electronics", "circuit", "signal processing", "vlsi", "embedded"],
    "Mechanical": ["mechanical", "thermodynamics", "manufacturing", "cad", "machine design"],
    "Civil": ["civil", "structural", "construction", "surveying", "concrete"],
    "Management": ["mba", "management", "business", "marketing", "finance department", "hr"],
    "Sciences": ["physics", "chemistry", "biology", "mathematics", "biochemistry"],
    "Arts & Humanities": ["history", "literature", "philosophy", "sociology", "english"],
    "Library": ["library", "books", "journals", "catalogue", "librarian"],
    "Examination": ["examination", "exam", "result", "marks", "grade", "evaluation", "assessment"],
    "Finance": ["finance", "budget", "fund", "salary", "payment", "fee", "accounts", "expenditure"],
    "Administration": ["admin", "administration", "office", "staff", "clerical"],
    "Research": ["research", "phd", "thesis", "project", "publication", "journal"],
    "Hostel": ["hostel", "dormitory", "warden", "accommodation", "resident"],
    "Sports": ["sports", "athletics", "gymnasium", "games", "tournament"],
    "Student Affairs": ["student", "undergraduate", "graduate", "admission", "scholarship", "welfare"],
}


def detect_departments(subject: str, body: str, keyword_map: Optional[Dict[str, str]] = None) -> List[str]:
    """Detect relevant departments from email content."""
    prompt = f"""
Identify which institutional departments are relevant to this email.

SUBJECT: {subject}
BODY: {body[:1500]}

Choose ONLY from these departments:
{', '.join(DEPARTMENT_KEYWORDS.keys())}

Respond with ONLY a JSON array. Example: ["Examination", "Finance"]
If none clearly apply, return [].
"""
    raw = _call_gemini(prompt)
    result = _extract_json_from_response(raw)
    if isinstance(result, list):
        valid = [d for d in result if d in DEPARTMENT_KEYWORDS]
        if valid:
            return valid

    # Fallback: keyword matching
    text = (subject + " " + body).lower()
    found = []
    # Check custom keyword map first
    if keyword_map:
        for kw, dept in keyword_map.items():
            if kw.lower() in text and dept not in found:
                found.append(dept)
    # Then built-in keywords
    for dept, keywords in DEPARTMENT_KEYWORDS.items():
        if any(kw in text for kw in keywords) and dept not in found:
            found.append(dept)
    return found[:4]  # Max 4 departments


# ─── Full Analysis Pipeline ───────────────────────────────────────────────────

def analyze_email_full(
    subject: str,
    body: str,
    sender_role: Optional[str] = None,
    keyword_map: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Run the complete AI analysis pipeline on an email.
    Returns all analysis results in a single dict.
    """
    # Run all analyses
    classification = classify_intent(subject, body)
    summary = summarize_email(subject, body, sender_role)
    actions = extract_actions(subject, body)
    deadlines = extract_deadlines(subject, body)
    departments = detect_departments(subject, body, keyword_map)

    return {
        "intent": classification["intent"],
        "priority": classification["priority"],
        "ai_summary": summary,
        "extracted_actions": actions,
        "extracted_deadlines": deadlines,
        "detected_departments": departments,
    }
