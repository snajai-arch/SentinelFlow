
from email import policy
from email.parser import Parser
from email.utils import parseaddr


def analyze_email(raw_email):

    if not isinstance(raw_email, str):
        raise TypeError("Email input must be text")

    if not raw_email.strip():
        raise ValueError("Email input cannot be empty")

    message = Parser(policy=policy.default).parsestr(raw_email)

    sender = message.get("From", "")
    reply_to = message.get("Reply-To", "")
    subject = message.get("Subject", "")

    sender_address = parseaddr(sender)[1]
    reply_address = parseaddr(reply_to)[1]

    sender_domain = (
        sender_address.rsplit("@", 1)[-1].lower()
        if "@" in sender_address else None
    )

    reply_domain = (
        reply_address.rsplit("@", 1)[-1].lower()
        if "@" in reply_address else None
    )

    reply_mismatch = (
        sender_domain is not None
        and reply_domain is not None
        and sender_domain != reply_domain
    )

    authentication_results = message.get_all(
        "Authentication-Results", []
    )

    received_headers = message.get_all("Received", [])

    findings = []

    if reply_mismatch:
        findings.append({
            "type": "reply_to_mismatch",
            "description": "The Reply-To domain differs from the sender domain."
        })

    if not sender_address:
        findings.append({
            "type": "missing_sender",
            "description": "No valid sender address was found."
        })

    return {
        "tool": "email_analyzer",
        "subject": str(subject),
        "sender": sender_address,
        "sender_domain": sender_domain,
        "reply_to": reply_address,
        "reply_to_domain": reply_domain,
        "reply_to_mismatch": reply_mismatch,
        "authentication_results": [
            str(value) for value in authentication_results
        ],
        "received_header_count": len(received_headers),
        "findings": findings,
        "finding_count": len(findings)
    }
