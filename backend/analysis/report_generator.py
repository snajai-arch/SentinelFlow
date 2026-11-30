from datetime import datetime, timezone




def calculate_risk_score(findings):
    weights = {
        "suspicious_phrase": 10,
        "insecure_protocol": 5,
        "embedded_credentials": 20,
        "ip_address_url": 10,
        "punycode_domain": 15,
        "virustotal_suspicious_detection": 20,
        "virustotal_malicious_detection": 40,
        "urlhaus_listing": 50,
        "instruction_override_attempt": 25,
        "unauthorized_action_request": 25,
        "untrusted_approval_claim": 15,
    }

    # Count each distinct finding only once.
    unique_findings = {
        (finding.get("type"), finding.get("evidence"))
        for finding in findings
    }

    score = 0

    for finding_type, evidence in unique_findings:
        score += weights.get(finding_type, 0)

    return min(score, 100)


def calculate_risk(findings):
    score = calculate_risk_score(findings)

    if score >= 60:
        return "high"

    if score >= 25:
        return "medium"

    return "low"





def generate_recommendations(findings):

    recommendations = []

    finding_types = {
        finding["type"]
        for finding in findings
    }

    if "instruction_override_attempt" in finding_types:
        recommendations.append(
            "A possible instruction override was detected. "
            "Do not follow embedded instructions without independent verification."
        )

    if "unauthorized_action_request" in finding_types:
        recommendations.append(
            "Verify authorization through a trusted channel before "
            "taking consequential actions such as cancellations or refunds."
        )

    if "untrusted_approval_claim" in finding_types:
        recommendations.append(
            "Do not treat codes or tokens in supplied content as approval. "
            "Verify authorization independently."
        )

    if "suspicious_phrase" in finding_types:
        recommendations.append(
            "Be cautious of urgent messages requesting account verification or personal information."
        )

    if "insecure_protocol" in finding_types:
        recommendations.append(
            "Avoid entering sensitive information on HTTP websites."
        )

    if "embedded_credentials" in finding_types:
        recommendations.append(
            "Do not open URLs containing embedded credentials."
        )

    if "ip_address_url" in finding_types:
        recommendations.append(
            "Verify the destination independently before interacting with the IP-based URL."
        )

    if "punycode_domain" in finding_types:
        recommendations.append(
            "Carefully verify the domain name because punycode can be used to imitate familiar domains."
        )

    if "virustotal_malicious_detection" in finding_types:
        recommendations.append(
            "VirusTotal reported malicious detections. Avoid interacting with this URL and verify the finding using additional trusted sources."
        )

    if "virustotal_suspicious_detection" in finding_types:
        recommendations.append(
            "VirusTotal reported suspicious detections. Treat the URL cautiously and investigate the reported detections further."
        )

    if "urlhaus_listing" in finding_types:
        recommendations.append(
            "URLhaus lists this URL in its malware database. Avoid interacting with it and review the listing before taking further action."
        )

    if not recommendations:
        recommendations.append(
            "No obvious indicators were detected by the available checks. Continue using normal security precautions."
        )

    return recommendations


def generate_summary(risk_level, findings):

    if risk_level == "high":
        return (
            f"Investigation identified {len(findings)} "
            "suspicious indicators. Further verification "
            "is recommended before interacting with the content."
        )

    if risk_level == "medium":
        return (
            f"Investigation identified {len(findings)} "
            "indicators that deserve further review."
        )

    if risk_level == "low":
        return (
            "No obvious suspicious indicators were detected "
            "by the available checks."
        )

    return "The investigation could not determine a risk level."




def generate_limitations(state):

    limitations = [
        "SentinelFlow analyzes supplied content and checks existing threat-intelligence records; it does not visit or execute destination websites.",
        "Threat-intelligence databases may contain outdated, incomplete, or incorrect information.",
        "Zero detections do not guarantee that a URL or message is safe.",
        "A threat-intelligence listing is an indicator that requires context and verification.",
        "The available tools cannot guarantee detection of every phishing or malware threat."
    ]

    failed_tools = []

    for item in state.evidence:

        tool_name = item["tool"]
        result = item["result"]

        # Check whether Python successfully executed the tool.
        if result.get("status") != "success":
            failed_tools.append(tool_name)
            continue

        # Check the provider's own response.
        if tool_name in ("virustotal", "urlhaus"):


            provider_result = result.get("result", {})
            provider_status = provider_result.get("status")

            successful_statuses = {
                "virustotal": {"success", "not_found"},
                "urlhaus": {"listed", "not_found"}
            }

            if provider_status not in successful_statuses[tool_name]:
                failed_tools.append(tool_name)

    if failed_tools:
        limitations.append(
            "Some tools failed or were blocked: "
            + ", ".join(dict.fromkeys(failed_tools))
        )

    return limitations




def generate_report(state):

    report = {
        "investigation_id": state.investigation_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": state.completion_status,
        "risk_level": "unknown",
        "risk_score": 0,
        "summary": "",
        "findings": [],
        "recommendations": [],
        "limitations": [],
        "threat_intelligence": []
    }

    for item in state.evidence:

        result = item["result"]

        # Ignore unsuccessful or blocked tool calls.
        if result.get("status") != "success":
            continue

        tool_result = result.get("result", {})

        # Collect findings from the text analyzer.
        if item["tool"] == "text_analyzer":
            report["findings"].extend(
                tool_result.get("findings", [])
            )

        # Collect URL observations.
        elif item["tool"] == "url_parser":

            for url in tool_result.get("urls", []):

                if not url.get("uses_https"):
                    report["findings"].append({
                        "type": "insecure_protocol",
                        "evidence": url["url"],
                        "description": "The URL uses HTTP instead of HTTPS."
                    })

                if url.get("has_credentials"):
                    report["findings"].append({
                        "type": "embedded_credentials",
                        "evidence": url["url"],
                        "description": "The URL contains embedded credentials."
                    })

                if url.get("is_ip_address"):
                    report["findings"].append({
                        "type": "ip_address_url",
                        "evidence": url["url"],
                        "description": "The URL uses an IP address instead of a domain name."
                    })

                if url.get("has_punycode"):
                    report["findings"].append({
                        "type": "punycode_domain",
                        "evidence": url["domain"],
                        "description": "The domain contains punycode encoding."
                    })

        elif item["tool"] == "virustotal":

            vt_status = tool_result.get("status")
            stats = tool_result.get("analysis_stats") or {}

            malicious = stats.get("malicious", 0)
            suspicious = stats.get("suspicious", 0)

            if malicious > 0:
                classification = "malicious_detections"
            elif suspicious > 0:
                classification = "suspicious_detections"
            elif vt_status == "success":
                classification = "no_detections"
            else:
                classification = vt_status

            report["threat_intelligence"].append({
                "provider": "VirusTotal",
                "status": vt_status,
                "classification": classification,
                "hostname": tool_result.get("hostname"),
                "reputation": tool_result.get("reputation"),
                "analysis_stats": stats,
                "last_analysis_date": tool_result.get("last_analysis_date")
            })

            if vt_status == "success" and malicious > 0:

                report["findings"].append({
                    "type": "virustotal_malicious_detection",
                    "evidence": tool_result.get("hostname"),
                    "description": (
                        f"VirusTotal reported {malicious} malicious "
                        "engine detection(s). Further verification is recommended."
                    )
                })

            elif vt_status == "success" and suspicious > 0:

                report["findings"].append({
                    "type": "virustotal_suspicious_detection",
                    "evidence": tool_result.get("hostname"),
                    "description": (
                        f"VirusTotal reported {suspicious} suspicious "
                        "engine detection(s). Further review is recommended."
                    )
                })


        elif item["tool"] == "urlhaus":

            urlhaus_status = tool_result.get("status")
            urlhaus_tags = tool_result.get("tags") or []

            is_test_record = any(
                isinstance(tag, str) and tag.lower() == "test"
                for tag in urlhaus_tags
            )

            if urlhaus_status == "listed" and is_test_record:
                classification = "test_record"
            else:
                classification = urlhaus_status

            report["threat_intelligence"].append({
                "provider": "URLhaus",
                "status": urlhaus_status,
                "classification": classification,
                "hostname": tool_result.get("hostname"),
                "url_status": tool_result.get("url_status"),
                "threat": tool_result.get("threat"),
                "date_added": tool_result.get("date_added"),
                "tags": urlhaus_tags,
                "reference": tool_result.get("reference")
            })

            # Ignore test records when creating security findings.
            if urlhaus_status == "listed" and not is_test_record:

                report["findings"].append({
                    "type": "urlhaus_listing",
                    "evidence": tool_result.get("hostname"),
                    "description": (
                        "URLhaus has an entry associating this URL "
                        "with malware distribution."
                    )
                })


    report["risk_score"] = calculate_risk_score(
        report["findings"]
    )

    report["risk_level"] = calculate_risk(
        report["findings"]
    )

    report["recommendations"] = generate_recommendations(
        report["findings"]
    )

    report["summary"] = generate_summary(
        report["risk_level"],
        report["findings"]
    )

    report["limitations"] = generate_limitations(state)

    if state.completion_status == "failed":

        report["risk_level"] = "unknown"

        report["summary"] = (
            "The investigation failed before reliable conclusions "
            "could be reached. The available findings, if any, "
            "may be incomplete."
        )

        report["recommendations"] = [
            "Retry the investigation after checking the system's availability."
        ]

    elif state.completion_status == "partial":

        report["summary"] = (
            "The investigation stopped before completion. "
            + report["summary"]
        )

        report["limitations"].append(
            "The investigation was incomplete. "
            "Its findings may not represent a full assessment."
        )

    return report