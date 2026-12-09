import re
from typing import TypedDict

from app.schemas.scam import SeverityLevel


class RuleMatch(TypedDict):
    rule_id: str
    severity: SeverityLevel
    matched_text: str
    explanation: str


def _first_line_for_match(jd_text: str, match: re.Match) -> str:
    """Return the trimmed line containing the match, or the exact matched substring."""
    start = jd_text.rfind("\n", 0, match.start()) + 1
    end = jd_text.find("\n", match.end())
    if end == -1:
        end = len(jd_text)
    line = jd_text[start:end].strip()
    if line and len(line) <= 220:
        return line
    return match.group(0).strip()


def _check_regex_rules(jd_text: str) -> list[RuleMatch]:
    rules: list[tuple[str, SeverityLevel, list[str], str]] = [
        (
            "payment_fee",
            "high",
            [
                r"\b(?:pay|deposit|fee|fees|charges?|payment)\b[^\n.]{0,50}\b(?:registration|training|security|processing|onboarding|kit|id\s*card|verification|seat|joining)\b",
                r"\b(?:registration|training|security|processing|onboarding|application|kit|joining)\s*(?:fee|fees|deposit|charges?)\b",
                r"\b(?:fee|fees|charges?|deposit)\s*(?:of\s*)?(?:rs\.?|inr|₹|\$)\s*\d[\d,]*\b",
                r"\b(?:rs\.?|inr|₹|\$)\s*\d[\d,]*\s*(?:registration|training|security|processing|deposit|fee)\b",
                r"\b(?:pay|transfer|send)\s*(?:rs\.?|inr|₹|\$)\s*\d[\d,]*\b",
                r"\brefundable\s+(?:security\s+)?deposit\b",
            ],
            "Legitimate employers do not ask candidates to pay registration, training, or security fees.",
        ),
        (
            "personal_email_hr",
            "medium",
            [
                r"\b[a-zA-Z0-9._%+-]+@(?:gmail|yahoo|outlook|hotmail|rediffmail|ymail)\.(?:com|in|co\.in)\b",
            ],
            "Uses a free personal email domain instead of an official company domain for recruitment.",
        ),
        (
            "messaging_only_contact",
            "high",
            [
                r"\b(?:contact|reach|message|ping|dm|apply|send\s+(?:your\s+)?(?:resume|cv|details))\s+(?:us\s+)?(?:on|via|at)\s+(?:whatsapp|telegram)\b",
                r"\b(?:whatsapp|telegram)\s*(?:only|number|no\.?)\b",
                r"\bt\.me/[a-zA-Z0-9_]+\b",
                r"\bwa\.me/\d+\b",
            ],
            "Requests applying or communicating exclusively over WhatsApp or Telegram.",
        ),
        (
            "guaranteed_job",
            "high",
            [
                r"\b(?:100%\s*)?guaranteed\s+(?:job|placement|hiring|selection|offer)\b",
                r"\bdirect\s+joining\s+without\s+interview\b",
                r"\bno\s+interview\s+(?:required|needed)\b",
                r"\binstant\s+offer\s+letter\b",
            ],
            "Promises guaranteed placement or hiring without a real interview process.",
        ),
        (
            "unrealistic_fresher_salary",
            "high",
            [
                r"\b(?:fresher|freshers|0\s*-\s*1\s*year|no\s+experience|entry\s*level|intern)\b[^\n]{0,90}\b(?:rs\.?|inr|₹)\s*(?:[6-9]\d,\d{3}|[1-9]\d{2},\d{3}|\d+\s*lakh)\s*(?:/|per\s+)?(?:month|mo|week|wk)\b",
                r"\b(?:earn|salary|package)\b[^\n]{0,40}\b(?:rs\.?|inr|₹)\s*(?:[5-9]\d,\d{3}|[1-9]\d{2},\d{3})\s*(?:/|per\s+)?(?:week|wk|day)\b",
                r"\b(?:fresher|freshers|no\s+experience)\b[^\n]{0,90}\b(?:1[5-9]|[2-9]\d)\s*lpa\b",
            ],
            "Advertises unrealistically high compensation for a fresher or no-experience role.",
        ),
        (
            "urgency_pressure",
            "medium",
            [
                r"\bapply\s+(?:with)?in\s+\d+\s*(?:hours?|hrs?|minutes?|mins?)\b",
                r"\b(?:only\s+\d+\s+slots?\s+left|limited\s+(?:seats?|slots?)\s+(?:left|available))\b",
                r"\b(?:offer|vacancy)\s+expires\s+today\b",
                r"\b(?:urgent\s+hiring|immediate\s+joining)\s+(?:today\s+only|within\s+\d+\s+hours?)\b",
                r"\bfirst\s+\d+\s+applicants?\s+(?:only|selected)\b",
            ],
            "Uses artificial urgency to pressure candidates into acting before verifying the employer.",
        ),
        (
            "sensitive_documents_early",
            "high",
            [
                r"\b(?:aadhaar|aadhar|pan\s*card|bank\s*(?:account|details)|ifsc|upi\s*pin|otp|cvv|debit\s*card|credit\s*card|passbook)\b",
            ],
            "Requests sensitive identity, banking, or OTP information at the application stage.",
        ),
    ]

    matches: list[RuleMatch] = []
    for rule_id, severity, patterns, explanation in rules:
        for pattern in patterns:
            match = re.search(pattern, jd_text, flags=re.IGNORECASE)
            if match:
                matches.append(
                    RuleMatch(
                        rule_id=rule_id,
                        severity=severity,
                        matched_text=_first_line_for_match(jd_text, match),
                        explanation=explanation,
                    )
                )
                break
    return matches


def _check_vague_company(jd_text: str) -> RuleMatch | None:
    """Flag vague unnamed-company phrasing or missing company + website."""
    vague_patterns = [
        r"\b(?:a\s+)?(?:leading|reputed|top|well-known)\s+(?:mnc|company|it\s+firm|organization|enterprise)\b",
        r"\bcompany(?:\s+name)?\s*[:\-]\s*(?:confidential|not\s+disclosed|undisclosed|tbd|n/a)\b",
    ]
    for pattern in vague_patterns:
        match = re.search(pattern, jd_text, flags=re.IGNORECASE)
        if match:
            return RuleMatch(
                rule_id="vague_company",
                severity="medium",
                matched_text=_first_line_for_match(jd_text, match),
                explanation="Uses vague or undisclosed employer descriptions instead of a verifiable company name.",
            )

    has_company_label = bool(
        re.search(
            r"\b(?:company|organization|employer|about\s+us|about)\s*[:\-]\s*[A-Z][A-Za-z0-9&.,\s]{2,}",
            jd_text,
        )
    )
    has_website = bool(
        re.search(
            r"\bhttps?://(?!(?:wa\.me|t\.me|chat\.whatsapp\.com))[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
            jd_text,
            flags=re.IGNORECASE,
        )
    )
    has_corporate_email = bool(
        re.search(
            r"\b[a-zA-Z0-9._%+-]+@(?!(?:gmail|yahoo|outlook|hotmail|rediffmail|ymail)\.)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
            jd_text,
            flags=re.IGNORECASE,
        )
    )
    has_at_company = bool(
        re.search(r"\b(?:at|join)\s+[A-Z][A-Za-z0-9&]+(?:\s+[A-Z][A-Za-z0-9&]+){0,3}\b", jd_text)
    )

    if not (has_company_label or has_website or has_corporate_email or has_at_company):
        first_line = next((line.strip() for line in jd_text.splitlines() if line.strip()), jd_text[:120].strip())
        return RuleMatch(
            rule_id="vague_company",
            severity="medium",
            matched_text=first_line,
            explanation="No verifiable company name, official website, or corporate email was found in the posting.",
        )

    return None


def _check_poor_grammar(jd_text: str) -> RuleMatch | None:
    """Detect low-severity spammy formatting or poor grammar markers."""
    grammar_patterns = [
        r"[!?]{3,}",
        r"\bkindly\s+do\s+the\s+needful\b",
        r"\b(?:URGENTLY\s+REQUIRED|HIRING\s+FAST|EARN\s+HUGE|WORK\s+FROM\s+HOME\s+DAILY)\b",
        r"\b(?:u|ur|pls|plz)\s+(?:can|will|send|contact|apply)\b",
    ]
    for pattern in grammar_patterns:
        match = re.search(pattern, jd_text)
        if match:
            return RuleMatch(
                rule_id="poor_grammar_markers",
                severity="low",
                matched_text=_first_line_for_match(jd_text, match),
                explanation="Contains informal shorthand, excessive punctuation, or spam-style capitalization.",
            )
    return None


def run_rule_checks(jd_text: str) -> list[RuleMatch]:
    """Run all deterministic scam/red-flag checks against a job description."""
    if not jd_text or not jd_text.strip():
        raise ValueError("Job description text (jd_text) cannot be empty.")

    matches = _check_regex_rules(jd_text)

    vague = _check_vague_company(jd_text)
    if vague is not None:
        matches.append(vague)

    grammar = _check_poor_grammar(jd_text)
    if grammar is not None:
        matches.append(grammar)

    return matches
