"""Publishing utilities: STATUS.json/STATUS.md health reporting and generated-branch publishing."""

from __future__ import annotations

import datetime
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .security import validate_git_ref_name
from .validate import ValidationResult


def write_status_reports(
    root: Path,
    assets_dir: Path,
    *,
    fast_fp: str,
    slow_fp: str,
    lane: str,
    theme_name: str,
    data_source: str,
    validations: list[ValidationResult],
    outputs: list[str],
    timestamp_utc: str | None = None,
) -> tuple[Path, Path]:
    """Write STATUS.json (machine-readable) and STATUS.md (human health summary).

    Note: Timestamps live ONLY here — never inside generated SVGs.
    """
    ts = timestamp_utc or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    all_ok = all(v.ok for v in validations)

    status_payload: dict[str, Any] = {
        "schema_version": 1,
        "status": "healthy" if all_ok else "degraded",
        "generated_at": ts,
        "lane": lane,
        "theme": theme_name,
        "data_source": data_source,
        "fingerprints": {
            "fast": fast_fp,
            "slow": slow_fp,
        },
        "outputs": sorted(outputs),
        "svg_checks": [
            {
                "file": v.path.name,
                "size_kb": round(v.size_bytes / 1024.0, 1),
                "budget_kb": round(v.budget_bytes / 1024.0, 1),
                "ok": v.ok,
                "errors": list(v.errors),
            }
            for v in validations
        ],
    }

    status_json_path = assets_dir / "STATUS.json"
    status_json_path.write_text(json.dumps(status_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    md_lines = [
        "# Living Profile Engine — Status & Health",
        "",
        f"- **State**: `{'HEALTHY' if all_ok else 'DEGRADED'}`",
        f"- **Last build**: `{ts}`",
        f"- **Active lane**: `{lane}` · **Theme**: `{theme_name}` · **Data source**: `{data_source}`",
        f"- **Fast fingerprint**: `{fast_fp[:16]}`",
        f"- **Slow fingerprint**: `{slow_fp[:16]}`",
        "",
        "## SVG Validation & Size Budgets",
        "",
        "| Artifact | Size | Budget | Status |",
        "| :--- | ---: | ---: | :---: |",
    ]
    for v in validations:
        st = "PASS" if v.ok else "FAIL"
        md_lines.append(f"| `{v.path.name}` | {v.size_bytes / 1024.0:.1f} KB | {v.budget_bytes / 1024.0:.0f} KB | {st} |")

    md_lines.extend(
        [
            "",
            "## Generated Surfaces",
            "",
            *[f"- `{o}`" for o in sorted(outputs)],
            "",
            "_Note: Timestamps appear only in `STATUS.md` and `STATUS.json`. All SVGs are byte-deterministic._",
        ]
    )

    status_md_path = root / "STATUS.md"
    status_md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return status_json_path, status_md_path


def publish_generated_branch(
    root: Path,
    files_to_publish: list[Path],
    *,
    branch: str = "generated",
    remote: str = "origin",
    dry_run: bool = False,
) -> str:
    """Publish outputs to an orphan branch (zero git history growth on main)."""
    branch = validate_git_ref_name(branch, "branch")
    remote = validate_git_ref_name(remote, "remote")
    existing = [p for p in files_to_publish if p.exists()]
    if dry_run:
        return f"dry-run: would force-push {len(existing)} artifacts to orphan branch '{branch}'"

    with tempfile.TemporaryDirectory(prefix="profile-os-pub-") as tmp:
        tmp_dir = Path(tmp)
        for src in existing:
            rel = src.resolve().relative_to(root.resolve())
            dest = tmp_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read_bytes())

        remote_url = subprocess.check_output(
            ["git", "-C", str(root), "remote", "get-url", remote], text=True
        ).strip()

        def git(*args: str) -> None:
            subprocess.check_call(["git", "-C", str(tmp_dir), *args])

        git("init", "-b", branch)
        git("config", "user.name", "github-actions[bot]")
        git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
        git("add", ".")
        git("commit", "-m", "chore(profile-os): publish deterministic artifacts")
        git("remote", "add", remote, remote_url)
        git("push", "--force", remote, branch)

    return f"Published {len(existing)} artifacts to orphan branch '{branch}'"
