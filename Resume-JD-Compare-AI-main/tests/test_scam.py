import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.scam.llm_check import run_llm_scam_check
from app.services.scam.rules import run_rule_checks
from app.services.scam.scorer import score_scam_signals

SCAM_JDS = [
    (
        "WhatsApp + Registration Fee",
        "Hiring Data Entry Executive! Pay Rs 2000 registration fee, contact on WhatsApp at 9876543210. "
        "Apply in 2 hours for direct joining.",
        {"payment_fee", "messaging_only_contact", "urgency_pressure"},
    ),
    (
        "Guaranteed Placement + Personal Email",
        "100% guaranteed job for freshers at a leading MNC. Send your resume to hr.fastjobs99@gmail.com. "
        "Training fee of Rs 5000 refundable deposit applies.",
        {"guaranteed_job", "personal_email_hr", "vague_company", "payment_fee"},
    ),
    (
        "Sensitive Documents + Telegram",
        "Immediate remote hiring at a reputed company! Share Aadhaar, PAN card, bank details and OTP "
        "on Telegram t.me/fastjoboffers for verification.",
        {"sensitive_documents_early", "messaging_only_contact", "vague_company"},
    ),
    (
        "Unrealistic Fresher Pay + Urgency + Hype",
        "URGENTLY REQUIRED!!! Freshers earn Rs 95,000/month from home with no experience! "
        "Limited slots left, apply within 3 hours. Kindly do the needful today.",
        {"unrealistic_fresher_salary", "urgency_pressure", "poor_grammar_markers", "vague_company"},
    ),
    (
        "No Interview + Kit Fee + Outlook HR",
        "Instant offer letter and no interview required! Onboarding kit fee Rs 1500. "
        "Send details to recruiter.team@outlook.com.",
        {"guaranteed_job", "payment_fee", "personal_email_hr", "vague_company"},
    ),
]

GENUINE_JDS = [
    (
        "Acme Backend Engineer",
        """Job Title: Backend Engineer
Company: Acme Cloud Technologies (https://acmecloud.io)
Location: Bengaluru

Responsibilities:
- Build REST APIs using Python and FastAPI.
- Write unit tests with pytest and manage PostgreSQL migrations.

Requirements:
- 1-3 years of experience with Python, SQL, and Git.
Apply at careers@acmecloud.io.""",
    ),
    (
        "Northstar Frontend Intern",
        """Role: Frontend Engineering Intern
Organization: Northstar Labs
Website: https://northstarlabs.dev

What you will do:
- Develop accessible React and TypeScript interfaces with Tailwind CSS.
- Collaborate with product designers during weekly code reviews.

Qualifications:
- Familiarity with JavaScript, React, and REST APIs.""",
    ),
    (
        "FinLedger Data Analyst",
        """Job Title: Junior Data Analyst at FinLedger Analytics
Location: Hybrid (Pune)

About Us:
FinLedger Analytics builds financial reporting tools for mid-market teams.

Requirements:
- Strong SQL and Python data analysis skills.
- Experience creating dashboards and documenting data pipelines.
Contact: talent@finledger.com""",
    ),
]


def test_five_scam_jds_rules_without_llm():
    for label, jd_text, expected_rules in SCAM_JDS:
        matches = run_rule_checks(jd_text)
        found_ids = {m["rule_id"] for m in matches}
        assert expected_rules.issubset(found_ids), f"{label} missing {expected_rules - found_ids}"
        scored = score_scam_signals(matches, [])
        assert scored.risk_score >= 55, f"{label} expected high risk score, got {scored.risk_score}"
        assert scored.verdict == "Likely scam"


def test_three_genuine_jds_rules_without_llm():
    for label, jd_text in GENUINE_JDS:
        matches = run_rule_checks(jd_text)
        scored = score_scam_signals(matches, [])
        assert scored.risk_score < 25, f"{label} unexpectedly scored {scored.risk_score}: {matches}"
        assert scored.verdict == "Looks OK"


def test_llm_check_drops_non_verbatim_quotes(monkeypatch):
    jd_text = "Join SwiftPay Systems. Must buy company laptop upfront via personal link before onboarding."
    llm_payload = json.dumps({
        "flags": [
            {
                "rule": "upfront_equipment_scam",
                "severity": "high",
                "quote": "Must buy company laptop upfront via personal link",
                "explanation": "Asks candidates to purchase equipment via an unofficial link.",
            },
            {
                "rule": "hallucinated_flag",
                "severity": "high",
                "quote": "This exact quote does not appear anywhere in the JD",
                "explanation": "Should be dropped.",
            },
        ]
    })

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **_kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content=llm_payload))]
                )
            )
        )
    )
    monkeypatch.setattr("app.services.scam.llm_check.get_llm_client", lambda: fake_client)

    flags = run_llm_scam_check(jd_text)
    assert len(flags) == 1
    assert flags[0].rule == "upfront_equipment_scam"
    assert flags[0].quote in jd_text


def test_api_scam_check_endpoint_scam_and_normal(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))

    empty_llm = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **_kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content='{"flags": []}'))]
                )
            )
        )
    )
    monkeypatch.setattr("app.services.scam.llm_check.get_llm_client", lambda: empty_llm)

    app = create_app()
    with TestClient(app) as client:
        scam_resp = client.post(
            "/api/scam-check",
            json={"jd_text": "pay Rs 2000 registration fee, contact on WhatsApp"},
        )
        assert scam_resp.status_code == 200
        scam_data = scam_resp.json()
        assert scam_data["risk_score"] >= 55
        assert scam_data["verdict"] == "Likely scam"
        assert any(flag["rule"] == "payment_fee" and flag["source"] == "rule" for flag in scam_data["flags"])
        assert any(flag["rule"] == "messaging_only_contact" for flag in scam_data["flags"])

        ok_resp = client.post(
            "/api/scam-check",
            json={"jd_text": GENUINE_JDS[0][1]},
        )
        assert ok_resp.status_code == 200
        ok_data = ok_resp.json()
        assert ok_data["risk_score"] < 25
        assert ok_data["verdict"] == "Looks OK"
