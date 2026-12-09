from app.schemas.scam import ScamCheckResponse, ScamFlag, ScamVerdict, SeverityLevel
from app.services.scam.llm_check import LLMScamFlag, run_llm_scam_check
from app.services.scam.rules import RuleMatch, run_rule_checks

RULE_WEIGHTS: dict[SeverityLevel, int] = {
    "high": 35,
    "medium": 18,
    "low": 8,
}

LLM_WEIGHTS: dict[SeverityLevel, int] = {
    "high": 25,
    "medium": 12,
    "low": 5,
}


def compute_verdict(risk_score: int) -> ScamVerdict:
    """Map a 0-100 risk score to a human-readable verdict."""
    if risk_score >= 55:
        return "Likely scam"
    if risk_score >= 25:
        return "Be careful"
    return "Looks OK"


def score_scam_signals(
    rule_matches: list[RuleMatch],
    llm_flags: list[LLMScamFlag],
) -> ScamCheckResponse:
    """Combine deterministic rule matches and LLM flags into a 0-100 risk score."""
    flags: list[ScamFlag] = []
    rule_points = 0
    llm_points = 0
    seen_quotes: set[str] = set()

    for match in rule_matches:
        quote = match["matched_text"]
        seen_quotes.add(quote.strip().lower())
        rule_points += RULE_WEIGHTS[match["severity"]]
        flags.append(
            ScamFlag(
                rule=match["rule_id"],
                severity=match["severity"],
                quote=quote,
                explanation=match["explanation"],
                source="rule",
            )
        )

    for llm_flag in llm_flags:
        normalized_quote = llm_flag.quote.strip().lower()
        # Avoid double-counting an identical quote already flagged by a deterministic rule.
        if normalized_quote in seen_quotes:
            continue
        seen_quotes.add(normalized_quote)
        llm_points += LLM_WEIGHTS[llm_flag.severity]
        flags.append(
            ScamFlag(
                rule=llm_flag.rule,
                severity=llm_flag.severity,
                quote=llm_flag.quote,
                explanation=llm_flag.explanation,
                source="llm",
            )
        )

    risk_score = min(100, rule_points + llm_points)
    verdict = compute_verdict(risk_score)

    severity_counts = {"high": 0, "medium": 0, "low": 0}
    for flag in flags:
        severity_counts[flag.severity] += 1

    return ScamCheckResponse(
        risk_score=risk_score,
        verdict=verdict,
        flags=flags,
        breakdown={
            "rule_points": rule_points,
            "llm_points": llm_points,
            "rule_flag_count": sum(1 for f in flags if f.source == "rule"),
            "llm_flag_count": sum(1 for f in flags if f.source == "llm"),
            "severity_counts": severity_counts,
        },
    )


def analyze_scam_jd(jd_text: str) -> ScamCheckResponse:
    """Run deterministic rules and LLM red-flag detection on a job description."""
    rule_matches = run_rule_checks(jd_text)
    llm_flags = run_llm_scam_check(jd_text)
    return score_scam_signals(rule_matches, llm_flags)
