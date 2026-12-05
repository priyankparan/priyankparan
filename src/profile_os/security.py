"""Shared security utilities: URL/SSRF validation, path confinement, and ref sanitization."""

from __future__ import annotations

import ipaddress
import re
import socket
import urllib.parse
from pathlib import Path
from typing import BinaryIO, Iterable

SAFE_GIT_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$")
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


class SecurityError(ValueError):
    """Raised when an input violates a security boundary."""


def resolve_confined_path(root: Path, relative_path: str) -> Path:
    """Resolve a relative path strictly inside root, blocking traversal and symlinks outside root."""
    if not relative_path or "\x00" in relative_path:
        raise SecurityError("Invalid path")
    root_resolved = root.resolve()
    candidate = (root_resolved / relative_path).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise SecurityError(f"Path escapes repository root: {relative_path!r}") from exc
    return candidate


def _is_disallowed_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_safe_https_url(
    url: str,
    *,
    allowed_hosts: Iterable[str] | None = None,
    resolve_dns: bool = True,
) -> str:
    """Validate that a URL is HTTPS and targets a public host (blocks private/loopback/metadata IPs)."""
    if not isinstance(url, str) or not url.strip():
        raise SecurityError("Empty URL")
    cleaned = url.strip()
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme.lower() != "https":
        raise SecurityError(f"Only https:// URLs are permitted (got {parsed.scheme!r})")
    if parsed.username or parsed.password:
        raise SecurityError("Credentials in URLs are not permitted")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise SecurityError(f"Blocked host: {host!r}")

    # Direct IP literal check
    ip_literal = None
    try:
        ip_literal = ipaddress.ip_address(host)
    except ValueError:
        ip_literal = None
    if ip_literal is not None and _is_disallowed_ip(host):
        raise SecurityError(f"Blocked non-public IP address: {host}")

    if allowed_hosts is not None:
        allowed = {h.strip().lower().rstrip(".") for h in allowed_hosts}
        if not any(host == a or host.endswith(f".{a}") for a in allowed):
            raise SecurityError(f"Host {host!r} is not in allowlist")

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise SecurityError(f"Unable to resolve host {host!r}") from exc
        if not infos:
            raise SecurityError(f"Host {host!r} resolved to no addresses")
        for info in infos:
            ip_addr = str(info[4][0])
            if _is_disallowed_ip(ip_addr):
                raise SecurityError(f"Host {host!r} resolves to non-public address {ip_addr}")

    return cleaned


def sanitize_http_url(url: str, fallback: str = "") -> str:
    """Permit only http(s) URLs for rendered href/link attributes (blocks javascript:/data:)."""
    if not isinstance(url, str):
        return fallback
    cleaned = url.strip()
    if not cleaned:
        return fallback
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme.lower() not in ("https", "http") or not parsed.netloc:
        return fallback
    return cleaned


def validate_git_ref_name(name: str, label: str = "git ref") -> str:
    """Ensure branch or remote names cannot inject git CLI options or traversal sequences."""
    if not isinstance(name, str) or not SAFE_GIT_REF_RE.match(name) or ".." in name or name.startswith("-"):
        raise SecurityError(f"Invalid {label}: {name!r}")
    return name


def read_bounded_response(resp: BinaryIO, max_bytes: int) -> bytes:
    """Read an HTTP response stream up to max_bytes, failing closed if larger."""
    data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise SecurityError(f"Response exceeds maximum allowed size ({max_bytes} bytes)")
    return data
