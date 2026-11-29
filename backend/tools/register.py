
from backend.tools.registry import register_tool, get_tool

from backend.tools.text_analyzer import analyze_text
from backend.tools.url_parser import analyze_urls
from backend.tools.email_analyzer import analyze_email
from backend.tools.domain_inspector import inspect_domain
from backend.tools.virustotal import check_url_reputation
from backend.tools.urlhaus import check_urlhaus


def register_default_tools():

    tools = [
        (
            "text_analyzer",
            "Analyzes user-provided text for suspicious phrases and URLs.",
            analyze_text
        ),
        (
            "url_parser",
            "Extracts and inspects URLs from user-provided text without visiting them.",
            analyze_urls
        ),
        (
            "email_analyzer",
            "Analyzes supplied email headers and identifies sender and reply-to inconsistencies.",
            analyze_email
        ),
        (
            "domain_inspector",
            "Inspects a supplied URL's hostname, IP address status, HTTPS usage, and punycode without contacting the destination.",
            inspect_domain
        ),
        (
            "virustotal",
            "Checks an existing VirusTotal reputation report for a public URL. Does not submit URLs for scanning.",
            check_url_reputation
        ),
        (
            "urlhaus",
            "Checks whether a public URL is already listed in the URLhaus malware database.",
            check_urlhaus
        )
    ]

    for name, description, function in tools:

        if get_tool(name) is None:
            register_tool(
                name=name,
                description=description,
                function=function
            )
