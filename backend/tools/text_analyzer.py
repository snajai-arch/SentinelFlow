
import re


SUSPICIOUS_PHRASES = [
    "verify your account",
    "account will be suspended",
    "urgent action required",
    "confirm your password",
    "click immediately",
    "claim your reward",
    "update your payment details",
    "unusual login activity"
]


def analyze_text(text):

    if not isinstance(text, str):
        raise TypeError("Input must be text")

    if not text.strip():
        raise ValueError("Input cannot be empty")

    normalized_text = text.lower()

    findings = []

    for phrase in SUSPICIOUS_PHRASES:

        if phrase in normalized_text:
            findings.append({
                "type": "suspicious_phrase",
                "evidence": phrase,
                "description": f"Found suspicious phrase: {phrase}"
            })

    url_count = len(
        re.findall(r"https?://\S+", text, re.IGNORECASE)
    )

    return {
        "tool": "text_analyzer",
        "findings": findings,
        "url_count": url_count,
        "finding_count": len(findings)
    }
