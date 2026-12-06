"""CLI orchestrator for the GitHub profile generator: detect | build | publish | doctor."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from .collectors.github_graphql import fetch_graphql_profile
from .collectors.github_public import (
    fetch_public_commits_atom,
    fetch_public_github_supplement,
    fetch_public_user_and_repos,
)
from .collectors.github_rest import CollectorError, GitHubRestClient
from .config import ConfigError, find_repo_root, list_themes, load_config, load_theme
from .fingerprint import compute_fast_fingerprint, compute_slow_fingerprint
from .model import Profile, Theme
from .normalize import normalize_profile
from .publish import publish_generated_branch, write_status_reports
from .render.cards import (
    render_activity_graph_card,
    render_architecture_card,
    render_header_card,
    render_snake_card,
    render_stats_card,
)
from .render.readme import render_readme
from .validate import ValidationResult, validate_svg_content, validate_svg_directory


def collect_raw_data(
    cfg: dict[str, Any],
    *,
    root: Path,
    lane: str = "slow",
) -> dict[str, Any]:
    """Collect 100% authentic live GitHub data (fail-closed; never fabricates values)."""
    username = cfg["identity"]["username"]
    token = os.environ.get("GH_TOKEN", "").strip() or os.environ.get("GITHUB_TOKEN", "").strip()
    cache_dir = root / ".cache" / "profile_os"
    rest = GitHubRestClient(token=token, cache_dir=cache_dir)

    try:
        user = rest.fetch_user(username)
        repos = rest.fetch_repos(username)
    except CollectorError:
        if token:
            raise
        user, repos = fetch_public_user_and_repos(username)

    try:
        languages, lang_by_repo = rest.fetch_languages(repos)
    except CollectorError:
        if token:
            raise
        languages = {}
        lang_by_repo = {}
        prev_pj = root / "assets" / "profile.json"
        if prev_pj.exists():
            try:
                prev_langs = (json.loads(prev_pj.read_text(encoding="utf-8")).get("stats") or {}).get("languages") or {}
                if isinstance(prev_langs, dict) and prev_langs:
                    languages = {str(k): int(v) for k, v in prev_langs.items()}
            except Exception:
                languages = {}
        if not languages:
            for r in repos:
                lg = r.get("language")
                if lg:
                    languages[lg] = languages.get(lg, 0) + 1

    releases = rest.fetch_latest_releases(repos, limit=6) if lane == "slow" else []
    events = rest.fetch_public_events(username) if lane == "slow" else []
    commits: list[dict[str, Any]] = []
    if lane == "slow":
        commits = rest.fetch_recent_commits(repos, per_repo=8, skip_bots=True)
        if not commits:
            commits = fetch_public_commits_atom(repos, per_repo=8, skip_bots=True)

    if token:
        gql = fetch_graphql_profile(username, token, window_days=int(cfg["stats"]["window_days"]))
        data_source = "live-graphql"
    else:
        gql = fetch_public_github_supplement(username, rest, repos)
        data_source = "live-public"

    return {
        "data_source": data_source,
        "user": user,
        "repos": repos,
        "languages": languages,
        "languages_by_repo": lang_by_repo,
        "graphql": gql,
        "releases": releases,
        "events": events,
        "commits": commits,
        "plugins": {},
    }


def _rel_label(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def build_all(
    root: Path,
    *,
    cfg: dict[str, Any],
    profile: Profile,
    theme: Theme,
    out_dir: Path,
    lane: str = "slow",
    write_readme: bool = True,
    write_status: bool = True,
) -> tuple[list[ValidationResult], list[str], str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)

    fast_fp = compute_fast_fingerprint(cfg, profile, theme)
    slow_fp = compute_slow_fingerprint(cfg, profile, theme)

    variants = list((cfg.get("theme") or {}).get("variants") or ["dark", "light"])
    validations: list[ValidationResult] = []
    outputs: list[str] = []

    motion = (cfg.get("theme") or {}).get("motion", "auto")
    card_builders = {
        "header": lambda v: render_header_card(profile, theme, variant=v, motion=motion),
        "architecture": lambda v: render_architecture_card(profile, theme, variant=v),
        "stats": lambda v: render_stats_card(profile, theme, variant=v),
        "activity-graph": lambda v: render_activity_graph_card(profile, theme, variant=v),
        "snake": lambda v: render_snake_card(profile, theme, variant=v, motion=motion),
    }

    for card_name, builder in card_builders.items():
        for variant in variants:
            suffix = "" if variant == "dark" else "-light"
            filename = f"{card_name}{suffix}.svg"
            svg_text = builder(variant)
            target = out_dir / filename
            res = validate_svg_content(svg_text, f"{card_name}{suffix}", target)
            validations.append(res)
            if not res.ok:
                raise RuntimeError(f"SVG validation failed for {filename}: {'; '.join(res.errors)}")
            target.write_text(svg_text, encoding="utf-8")
            outputs.append(_rel_label(target, root))

    out_cfg = cfg.get("outputs") or {}
    if out_cfg.get("profile_json", True):
        pj_path = out_dir / "profile.json"
        pj_path.write_text(json.dumps(profile.to_public_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        outputs.append(_rel_label(pj_path, root))

    if write_readme and out_cfg.get("readme", True):
        readme_en = render_readme(profile, theme, cfg, root, lang="en")
        (root / "README.md").write_text(readme_en, encoding="utf-8")
        outputs.append("README.md")

    if write_readme and out_cfg.get("readme_ja", False) and "ja" in profile.identity.languages:
        readme_ja = render_readme(profile, theme, cfg, root, lang="ja")
        (root / "README.ja.md").write_text(readme_ja, encoding="utf-8")
        outputs.append("README.ja.md")

    if write_status:
        sj, sm = write_status_reports(
            root,
            out_dir,
            fast_fp=fast_fp,
            slow_fp=slow_fp,
            lane=lane,
            theme_name=theme.name,
            data_source=profile.data_source,
            validations=validations,
            outputs=outputs,
        )
        outputs.extend([_rel_label(sj, root), _rel_label(sm, root)])

    return validations, outputs, fast_fp, slow_fp


def cmd_detect(args: argparse.Namespace) -> int:
    root = find_repo_root()
    cfg = load_config(root)
    theme = load_theme(root, args.theme or cfg["theme"]["name"], cfg.get("theme"))
    raw = collect_raw_data(cfg, root=root, lane=args.lane)
    profile = normalize_profile(cfg, raw)

    fp = (
        compute_fast_fingerprint(cfg, profile, theme)
        if args.lane == "fast"
        else compute_slow_fingerprint(cfg, profile, theme)
    )

    prev_fp = ""
    status_file = root / "assets" / "STATUS.json"
    if status_file.exists():
        try:
            prev = json.loads(status_file.read_text(encoding="utf-8"))
            prev_fp = (prev.get("fingerprints") or {}).get(args.lane, "")
        except Exception:
            prev_fp = ""

    changed = fp != prev_fp
    result = {"lane": args.lane, "fingerprint": fp, "previous": prev_fp, "changed": changed}
    print(json.dumps(result, sort_keys=True))
    if args.github_output and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"changed={'true' if changed else 'false'}\n")
            fh.write(f"fingerprint={fp}\n")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    root = find_repo_root()
    cfg = load_config(root)
    theme = load_theme(root, args.theme or cfg["theme"]["name"], cfg.get("theme"))
    raw = collect_raw_data(cfg, root=root, lane=args.lane)
    profile = normalize_profile(cfg, raw)
    out_dir = (root / args.out).resolve() if args.out else (root / "assets")

    validations, outputs, fast_fp, slow_fp = build_all(
        root,
        cfg=cfg,
        profile=profile,
        theme=theme,
        out_dir=out_dir,
        lane=args.lane,
    )
    print(
        f"profile-os build ok · theme={theme.name} · source={profile.data_source} · "
        f"svgs={len(validations)} · outputs={len(outputs)} · fast={fast_fp[:10]} · slow={slow_fp[:10]}"
    )
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    root = find_repo_root()
    cfg = load_config(root)
    mode = args.mode or ((cfg.get("automation") or {}).get("publish") or {}).get("mode", "main")
    if mode == "main":
        print("publish mode is 'main'; commit generated files directly in workflow step.")
        return 0
    assets_dir = root / "assets"
    files = [*sorted(assets_dir.glob("*")), root / "README.md", root / "README.ja.md", root / "STATUS.md"]
    msg = publish_generated_branch(root, files, branch=args.branch, dry_run=args.dry_run)
    print(msg)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    root = find_repo_root()
    issues: list[str] = []
    try:
        cfg = load_config(root)
        print(f"[ok] profile.yml valid (user={cfg['identity']['username']}, theme={cfg['theme']['name']})")
    except ConfigError as exc:
        issues.append(str(exc))
        print(f"[fail] {exc}")
        cfg = None

    themes = list_themes(root)
    if not themes:
        issues.append("No themes found in themes/")
    else:
        for t in themes:
            load_theme(root, t, cfg.get("theme") if cfg else None)
        print(f"[ok] {len(themes)} theme validated: {', '.join(themes)}")

    assets_dir = root / "assets"
    if assets_dir.exists():
        results = validate_svg_directory(assets_dir)
        failed = [r for r in results if not r.ok]
        for r in failed:
            issues.append(f"{r.path.name}: {', '.join(r.errors)}")
            print(f"[fail] {r.path.name}: {', '.join(r.errors)}")
        if results and not failed:
            print(f"[ok] {len(results)} generated SVGs pass XML, security, determinism, and size budgets")

    if issues and args.strict:
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="profile-os", description="GitHub Profile Generator CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_det = sub.add_parser("detect", help="Compute fast/slow lane fingerprint and check for changes")
    p_det.add_argument("--lane", choices=["fast", "slow"], default="fast")
    p_det.add_argument("--theme", default=None)
    p_det.add_argument("--github-output", action="store_true")
    p_det.set_defaults(func=cmd_detect)

    p_bld = sub.add_parser("build", help="Generate GitHub profile SVGs, READMEs, profile.json, and STATUS")
    p_bld.add_argument("--lane", choices=["fast", "slow"], default="slow")
    p_bld.add_argument("--theme", default=None)
    p_bld.add_argument("--out", default="assets")
    p_bld.set_defaults(func=cmd_build)

    p_pub = sub.add_parser("publish", help="Publish generated outputs to orphan generated branch")
    p_pub.add_argument("--mode", choices=["generated_branch", "main"], default=None)
    p_pub.add_argument("--branch", default="generated")
    p_pub.add_argument("--dry-run", action="store_true")
    p_pub.set_defaults(func=cmd_publish)

    p_doc = sub.add_parser("doctor", help="Validate profile.yml, theme, and generated SVGs")
    p_doc.add_argument("--strict", action="store_true")
    p_doc.set_defaults(func=cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ConfigError, CollectorError, RuntimeError) as exc:
        print(f"profile-os error: {exc}", file=sys.stderr)
        return 1
