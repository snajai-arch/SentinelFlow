
from backend.agent.state import AgentState
from backend.analysis.report_generator import generate_report


def test_simulated_high_risk_investigation():
    state = AgentState(
        investigation_id=999,
        input_text="Synthetic phishing test",
        allow_external_lookups=True
    )

    state.completion_status = "completed"

    # Simulated text analyzer findings.
    state.add_evidence(
        "text_analyzer",
        {
            "tool": "text_analyzer",
            "status": "success",
            "result": {
                "findings": [
                    {
                        "type": "suspicious_phrase",
                        "evidence": "urgent action required",
                        "description": "Urgent language detected."
                    },
                    {
                        "type": "suspicious_phrase",
                        "evidence": "verify your account",
                        "description": "Account verification request."
                    },
                    {
                        "type": "suspicious_phrase",
                        "evidence": "confirm your password",
                        "description": "Password request detected."
                    }
                ]
            }
        }
    )

    # Simulated URL parser result.
    state.add_evidence(
        "url_parser",
        {
            "tool": "url_parser",
            "status": "success",
            "result": {
                "urls": [
                    {
                        "url": "http://example.com/login",
                        "domain": "example.com",
                        "uses_https": False,
                        "has_credentials": False,
                        "is_ip_address": False,
                        "has_punycode": False
                    }
                ]
            }
        }
    )

    # Simulated VirusTotal response.
    state.add_evidence(
        "virustotal",
        {
            "tool": "virustotal",
            "status": "success",
            "result": {
                "tool": "virustotal",
                "status": "success",
                "hostname": "example.com",
                "reputation": -10,
                "analysis_stats": {
                    "malicious": 8,
                    "suspicious": 2,
                    "harmless": 10,
                    "undetected": 5
                }
            }
        }
    )

    # Simulated URLhaus response.
    state.add_evidence(
        "urlhaus",
        {
            "tool": "urlhaus",
            "status": "success",
            "result": {
                "tool": "urlhaus",
                "status": "listed",
                "hostname": "example.com",
                "url_status": "online",
                "threat": "malware_download",
                "tags": ["malware"]
            }
        }
    )

    report = generate_report(state)

    assert report["risk_score"] == 100
    assert report["risk_level"] == "high"
    assert len(report["threat_intelligence"]) == 2


if __name__ == "__main__":
    test_simulated_high_risk_investigation()
