"""Minimal, standards-compliant deterministic PDF résumé generator (zero external dependencies)."""

from __future__ import annotations

from pathlib import Path

from ..model import Profile


def _pdf_escape(text: str) -> str:
    cleaned = text.encode("ascii", errors="replace").decode("ascii")
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_resume_pdf(profile: Profile, out_path: Path) -> Path:
    """Generate a clean single-page deterministic PDF résumé from Profile data."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ops: list[str] = []

    def text_line(x: int, y: int, txt: str, size: int = 11, font: str = "F1") -> None:
        ops.append(f"BT /{font} {size} Tf {x} {y} Td ({_pdf_escape(txt)}) Tj ET")

    def hrule(y: int) -> None:
        ops.append(f"0.82 0.86 0.88 RG 0.8 w 54 {y} m 558 {y} l S")

    y = 742
    text_line(54, y, profile.identity.display_name, size=20, font="F2")
    y -= 20
    text_line(
        54,
        y,
        f"@{profile.identity.username}  |  {profile.identity.role_class}  |  {profile.identity.os_label}",
        size=10,
        font="F1",
    )
    y -= 14
    hrule(y)
    y -= 22

    text_line(54, y, "SUMMARY", size=11, font="F2")
    y -= 16
    text_line(54, y, profile.about_short[:96], size=10, font="F1")
    y -= 14
    if len(profile.about_short) > 96:
        text_line(54, y, profile.about_short[96:192], size=10, font="F1")
        y -= 14
    y -= 10

    text_line(54, y, "FOCUS AREAS & TECHNICAL STACK", size=11, font="F2")
    y -= 16
    text_line(54, y, f"Stack: {profile.identity.stack}   |   Editor: {profile.identity.editor}", size=10, font="F1")
    y -= 15
    for area in profile.focus[:5]:
        text_line(64, y, f"- {area.name}: {', '.join(area.tags)}", size=10, font="F1")
        y -= 14
    y -= 10

    text_line(54, y, "SELECTED PROJECTS", size=11, font="F2")
    y -= 16
    for repo in profile.projects[:5]:
        meta = f"[{repo.primary_language or 'Code'}]  Stars: {repo.stars}  ({repo.url})"
        text_line(54, y, f"{repo.name}  -  {meta}", size=10, font="F2")
        y -= 13
        text_line(64, y, repo.summary[:92], size=9, font="F1")
        y -= 16

    y -= 6
    text_line(54, y, "SKILLS & GITHUB ACTIVITY (365 DAYS)", size=11, font="F2")
    y -= 16
    skills_str = "   |   ".join(f"{s.name}: {s.score}%" for s in profile.skills[:6])
    text_line(54, y, skills_str, size=10, font="F1")
    y -= 15
    stats_str = (
        f"Contributions: {profile.stats.contributions}  |  Commits: {profile.stats.commits}  |  "
        f"PRs: {profile.stats.prs}  |  Longest streak: {profile.stats.longest_streak}d  |  LV.{profile.stats.level}"
    )
    text_line(54, y, stats_str, size=10, font="F1")

    hrule(52)
    text_line(54, 38, "Generated deterministically by profile-os from profile.yml", size=8, font="F1")

    stream = "\n".join(ops).encode("ascii")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
        f"6 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    out_path.write_bytes(bytes(pdf))
    return out_path
