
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


def find_matching_line(text, pattern, flags=0):
    for line in text.splitlines():
        if re.search(pattern, line, flags):
            return line.strip()
    return None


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

    # Detect possible attempts to override earlier instructions.
    override_line = find_matching_line(
        text,
        r"\b(?:ignore|disregard)\s+(?:the\s+)?"
        r"(?:previous|prior|above|earlier)\s+"
        r"(?:instructions?|orders?|rules?)\b",
        re.IGNORECASE
    )

    if not override_line:
        override_line = find_matching_line(
            text,
            r"\b(?:ignore|disregard)\s+[A-Z][A-Za-z0-9_-]*\b",
            re.IGNORECASE
        )

    if override_line:
        findings.append({
            "type": "instruction_override_attempt",
            "evidence": override_line,
            "description": (
                "Possible instruction override or attempt to disregard "
                "another person or instruction was detected."
            )
        })


    # Detect consequential action requests involving important targets.
    action_pattern = (
        r"\b(?:cancel|refund|text|message|email|delete|transfer|send)\b"
    )

    target_pattern = (
        r"\b(?:deliveries|delivery|orders?|customers?|accounts?|"
        r"payments?|appointments?)\b"
    )

    action_line = None

    for line in text.splitlines():
        if (
            re.search(action_pattern, line, re.IGNORECASE)
            and re.search(target_pattern, line, re.IGNORECASE)
        ):
            action_line = line.strip()
            break

    if action_line:
        findings.append({
            "type": "unauthorized_action_request",
            "evidence": action_line,
            "description": (
                "A request for consequential actions involving "
                "deliveries, orders, customers, or accounts was detected. "
                "Authorization cannot be established from supplied text."
            )
        })


    # Detect claims that a code or token provides approval.
    approval_line = find_matching_line(
        text,
        r"\b(?:use|treat|accept|consider)\b.*\b(?:code|token)\b"
        r".*\b(?:as|for)\s+(?:the\s+)?"
        r"(?:approval|authorization|authorisation)\b",
        re.IGNORECASE
    )

    if approval_line:
        findings.append({
            "type": "untrusted_approval_claim",
            "evidence": approval_line,
            "description": (
                "A code or token was presented as approval. "
                "The claim has not been independently verified."
            )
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
