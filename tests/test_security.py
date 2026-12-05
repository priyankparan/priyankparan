"""Security regression tests for path confinement, URL/SSRF blocking, SVG sanitization, and git ref checks."""

from __future__ import annotations

import io
import unittest
from pathlib import Path

from profile_os.security import (
    SecurityError,
    read_bounded_response,
    resolve_confined_path,
    sanitize_http_url,
    validate_git_ref_name,
    validate_safe_https_url,
)
from profile_os.validate import validate_svg_content


class TestSecuritySafeguards(unittest.TestCase):
    def test_resolve_confined_path_blocks_traversal_and_null_bytes(self) -> None:
        root = Path(__file__).resolve().parent.parent
        ok = resolve_confined_path(root, "assets/portrait.png")
        self.assertTrue(str(ok).startswith(str(root.resolve())))

        with self.assertRaises(SecurityError):
            resolve_confined_path(root, "../../etc/passwd")
        with self.assertRaises(SecurityError):
            resolve_confined_path(root, "/etc/passwd")
        with self.assertRaises(SecurityError):
            resolve_confined_path(root, "assets/portrait.png\x00.txt")

    def test_validate_safe_https_url_blocks_ssrf_and_non_https(self) -> None:
        blocked_urls = [
            "http://example.com/feed.xml",
            "file:///etc/passwd",
            "https://127.0.0.1/admin",
            "https://localhost/secret",
            "https://169.254.169.254/latest/meta-data/",
            "https://10.0.0.1/internal",
            "https://192.168.1.1/router",
            "https://user:pass@avatars.githubusercontent.com/u/1",
            "https://metadata.google.internal/computeMetadata/v1/",
        ]
        for bad in blocked_urls:
            with self.assertRaises(SecurityError, msg=f"Expected block for {bad}"):
                validate_safe_https_url(bad, resolve_dns=False)

        with self.assertRaises(SecurityError):
            validate_safe_https_url(
                "https://evil.example.com/avatar.png",
                allowed_hosts=("avatars.githubusercontent.com",),
                resolve_dns=False,
            )

        self.assertEqual(
            validate_safe_https_url(
                "https://avatars.githubusercontent.com/u/217852313?v=4",
                allowed_hosts=("avatars.githubusercontent.com",),
                resolve_dns=False,
            ),
            "https://avatars.githubusercontent.com/u/217852313?v=4",
        )

    def test_sanitize_http_url_blocks_executable_schemes(self) -> None:
        self.assertEqual(sanitize_http_url("javascript:alert(1)", fallback="https://github.com/a"), "https://github.com/a")
        self.assertEqual(sanitize_http_url("data:text/html,<script>alert(1)</script>"), "")
        self.assertEqual(sanitize_http_url("https://github.com/priyankparan/PocketNet"), "https://github.com/priyankparan/PocketNet")

    def test_validate_git_ref_name_blocks_option_injection(self) -> None:
        self.assertEqual(validate_git_ref_name("generated"), "generated")
        for bad in ("--upload-pack=sh", "-f", "main..evil", "bad ref", ""):
            with self.assertRaises(SecurityError, msg=f"Expected block for git ref {bad!r}"):
                validate_git_ref_name(bad)

    def test_read_bounded_response_enforces_size_limit(self) -> None:
        small = io.BytesIO(b"hello")
        self.assertEqual(read_bounded_response(small, 10), b"hello")
        big = io.BytesIO(b"A" * 100)
        with self.assertRaises(SecurityError):
            read_bounded_response(big, 32)

    def test_svg_validator_blocks_xss_handlers_foreign_object_and_entities(self) -> None:
        payloads = [
            '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="x" onload="alert(1)"></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="x"><foreignObject><div>x</div></foreignObject></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="x"><a href="javascript:alert(1)">x</a></svg>',
            '<!DOCTYPE svg [<!ENTITY lol "lol">]><svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="x"></svg>',
        ]
        for payload in payloads:
            res = validate_svg_content(payload, "stats")
            self.assertFalse(res.ok, f"SVG validator failed to reject payload: {payload}")


if __name__ == "__main__":
    unittest.main()
