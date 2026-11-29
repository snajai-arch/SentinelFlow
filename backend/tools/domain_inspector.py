from urllib.parse import urlparse
import ipaddress


def inspect_domain(url):

    if not isinstance(url, str):
        raise TypeError("URL must be text")

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Invalid HTTP or HTTPS URL")

    hostname = parsed.hostname.lower()

    try:
        ipaddress.ip_address(hostname)
        is_ip_address = True
    except ValueError:
        is_ip_address = False

    return {
        "url": url,
        "domain": hostname,
        "is_ip_address": is_ip_address,
        "uses_https": parsed.scheme == "https",
        "has_punycode": "xn--" in hostname
    }