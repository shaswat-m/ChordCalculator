import ipaddress
import socket
from urllib.parse import urlparse


def _is_ip_private_or_local(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
        )
    except ValueError:
        return True


def validate_public_http_url(url: str) -> None:
    """
    Raises ValueError if URL is not http(s) or resolves to private/local IP ranges.
    """
    u = urlparse(url)
    if u.scheme not in ("http", "https"):
        raise ValueError("Only http(s) URLs are allowed.")
    if not u.hostname:
        raise ValueError("URL must include a hostname.")

    # Resolve hostname to IPs and block private/local ranges
    try:
        infos = socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80))
    except socket.gaierror:
        raise ValueError("Could not resolve hostname.")

    for info in infos:
        ip_str = info[4][0]
        if _is_ip_private_or_local(ip_str):
            raise ValueError("Blocked host (resolves to private/local IP).")
