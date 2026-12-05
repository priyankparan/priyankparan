"""Evidence-based skill bar derivation supporting derived, manual, and hybrid modes."""

from __future__ import annotations

import math
from typing import Any

from ..model import Repo, SkillScore


def derive_skills(
    skills_cfg: dict[str, Any],
    languages: dict[str, int],
    repos: list[Repo],
    contributions: int,
) -> tuple[SkillScore, ...]:
    mode = skills_cfg.get("mode", "hybrid")
    overrides: dict[str, int] = dict(skills_cfg.get("overrides") or {})
    evidence_map: dict[str, dict[str, list[str]]] = dict(skills_cfg.get("evidence") or {})

    total_bytes = max(sum(languages.values()), 1)
    lang_lower = {k.lower(): v for k, v in languages.items()}
    all_topics: dict[str, int] = {}
    for repo in repos:
        for topic in repo.topics:
            key = topic.lower()
            all_topics[key] = all_topics.get(key, 0) + 1

    ordered_names: list[str] = list(evidence_map.keys())
    for k in overrides:
        if k not in ordered_names:
            ordered_names.append(k)

    results: list[SkillScore] = []
    for name in ordered_names:
        if mode == "manual" or (mode == "hybrid" and name in overrides):
            val = max(0, min(100, int(overrides.get(name, 50))))
            results.append(
                SkillScore(
                    name=name,
                    score=val,
                    source="manual" if mode == "manual" else "hybrid",
                    evidence_summary="Configured override",
                )
            )
            continue

        ev = evidence_map.get(name, {})
        target_langs = [l.lower() for l in ev.get("languages", [])]
        target_topics = [t.lower() for t in ev.get("topics", [])]

        matched_bytes = sum(lang_lower.get(l, 0) for l in target_langs)
        matched_topics = sum(all_topics.get(t, 0) for t in target_topics)

        share = matched_bytes / total_bytes
        lang_pts = min(52.0, math.sqrt(share) * 68.0) if matched_bytes > 0 else 0.0
        topic_pts = min(32.0, matched_topics * 11.0)
        activity_pts = (
            min(16.0, math.log10(max(contributions, 1) + 1) * 6.0)
            if (matched_bytes > 0 or matched_topics > 0)
            else 0.0
        )
        raw_score = (
            int(round(36 + lang_pts + topic_pts + activity_pts))
            if (matched_bytes > 0 or matched_topics > 0)
            else int(overrides.get(name, 40))
        )
        score = max(10, min(98, raw_score))

        evidence_bits: list[str] = []
        if matched_bytes > 0:
            evidence_bits.append(f"{int(round(share * 100))}% code share")
        if matched_topics > 0:
            evidence_bits.append(f"{matched_topics} repo topic matches")
        results.append(
            SkillScore(
                name=name,
                score=score,
                source="derived",
                evidence_summary=", ".join(evidence_bits) or "Baseline profile signal",
            )
        )
    return tuple(results)
