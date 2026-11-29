
import re
import ipaddress
from urllib.parse import urlparse


def extract_urls(text):

    if not isinstance(text, str):
        raise TypeError("Input must be text")

    url_pattern = r"https?://[^\s<>\"']+"

    return re.findall(url_pattern, text, re.IGNORECASE)


def inspect_url(url):

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Invalid HTTP or HTTPS URL")

    hostname = parsed.hostname

    try:
        ipaddress.ip_address(hostname)
        is_ip_address = True
    except ValueError:
        is_ip_address = False

    return {
        "url": url,
        "domain": hostname,
        "protocol": parsed.scheme,
        "uses_https": parsed.scheme == "https",
        "has_credentials": parsed.username is not None or parsed.password is not None,
        "is_ip_address": is_ip_address,
        "has_punycode": "xn--" in hostname.lower()
    }


def analyze_urls(text):

    urls = extract_urls(text)

    results = []

    for url in urls:
        try:
            results.append(inspect_url(url))
        except ValueError:
            continue

    return {
        "tool": "url_parser",
        "url_count": len(results),
        "urls": results
    }
