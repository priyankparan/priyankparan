"""SVG & output validation: XML well-formedness, size budgets, zero external refs, accessibility."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BUDGETS_KB: dict[str, int] = {
    "header": 32,
    "architecture": 48,
    "featured-repos": 64,
    "github-stats": 48,
    "languages-d3": 64,
    "heatmap": 96,
    "stats": 48,
    "activity-graph": 48,
    "recent-activity": 48,
    "snake": 96,
    "skills": 48,
}

EXTERNAL_URL_RE = re.compile(r"""(?:href|src)\s*=\s*["']https?://""", re.IGNORECASE)
EVENT_HANDLER_RE = re.compile(r"""\bon[a-z]+\s*=""", re.IGNORECASE)
DANGEROUS_URI_RE = re.compile(r"""(?:javascript|vbscript)\s*:|data\s*:\s*text/html""", re.IGNORECASE)
FORBIDDEN_TAG_RE = re.compile(r"""<\s*(?:script|foreignObject|iframe|object|embed)\b""", re.IGNORECASE)
XML_ENTITY_RE = re.compile(r"""<!(?:DOCTYPE|ENTITY)\b""", re.IGNORECASE)
TIMESTAMP_RE = re.compile(r"\bSYNC\s+\d{4}-\d{2}-\d{2}\b")


@dataclass(frozen=True)
class ValidationResult:
    path: Path
    size_bytes: int
    budget_bytes: int
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def validate_svg_content(content: str, card_key: str, path: Path | None = None) -> ValidationResult:
    errors: list[str] = []
    size_bytes = len(content.encode("utf-8"))
    base_key = card_key.replace("-light", "")
    budget_kb = DEFAULT_BUDGETS_KB.get(base_key, 128)
    budget_bytes = budget_kb * 1024

    if XML_ENTITY_RE.search(content):
        errors.append("Forbidden DOCTYPE/ENTITY declaration inside SVG")
        return ValidationResult(path or Path(f"{card_key}.svg"), size_bytes, budget_bytes, tuple(errors))

    try:
        root = ET.fromstring(content.encode("utf-8"))
    except ET.ParseError as exc:
        errors.append(f"Invalid XML: {exc}")
        return ValidationResult(path or Path(f"{card_key}.svg"), size_bytes, budget_bytes, tuple(errors))

    if not root.tag.endswith("svg"):
        errors.append(f"Root tag must be <svg>, found {root.tag}")
    if root.attrib.get("role") != "img":
        errors.append('Missing accessibility attribute role="img"')
    if not root.attrib.get("aria-label"):
        errors.append("Missing accessibility attribute aria-label")

    if FORBIDDEN_TAG_RE.search(content):
        errors.append("Forbidden active tag (<script>/<foreignObject>/<iframe>) inside SVG")
    if EVENT_HANDLER_RE.search(content):
        errors.append("Forbidden inline event handler attribute inside SVG")
    if DANGEROUS_URI_RE.search(content):
        errors.append("Forbidden executable URI scheme inside SVG")
    if EXTERNAL_URL_RE.search(content):
        errors.append("Forbidden external http(s) reference inside SVG")
    if TIMESTAMP_RE.search(content):
        errors.append("Non-deterministic SYNC timestamp found inside SVG")
    if size_bytes > budget_bytes:
        errors.append(f"Size {size_bytes // 1024} KB exceeds budget {budget_kb} KB")

    return ValidationResult(path or Path(f"{card_key}.svg"), size_bytes, budget_bytes, tuple(errors))


def validate_svg_directory(assets_dir: Path) -> list[ValidationResult]:
    results: list[ValidationResult] = []
    for svg_path in sorted(assets_dir.glob("*.svg")):
        content = svg_path.read_text(encoding="utf-8")
        results.append(validate_svg_content(content, svg_path.stem, svg_path))
    return results
