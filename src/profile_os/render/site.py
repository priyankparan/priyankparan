"""GitHub Pages portfolio & Living Profile Engine studio HTML generator."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from ..model import Profile, Theme
from ..security import sanitize_http_url
from ..validate import ValidationResult


def _esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def render_portfolio_site(
    profile: Profile,
    theme: Theme,
    cfg: dict[str, Any],
    root: Path,
    *,
    fast_fp: str,
    slow_fp: str,
    validations: list[ValidationResult],
) -> str:
    """Render deterministic static HTML for /site/index.html."""
    idn = profile.identity
    st = profile.stats
    default_theme = theme.name
    default_mode = (cfg.get("portrait") or {}).get("mode", "dot-matrix")
    projects_h = 196 if len(profile.projects[:6]) <= 3 else 326
    timeline_h = max(160, 82 + min(len(profile.activity), 5) * 28)

    readme_en = (root / "README.md").read_text(encoding="utf-8") if (root / "README.md").exists() else ""
    readme_ja = (root / "README.ja.md").read_text(encoding="utf-8") if (root / "README.ja.md").exists() else ""
    profile_json = json.dumps(profile.to_public_dict(), indent=2, sort_keys=True)

    project_cards_html: list[str] = []
    fallback_gh = f"https://github.com/{idn.username}"
    for repo in profile.projects:
        meta_bits = [b for b in (repo.display_domain, repo.display_status, f"{repo.stars} stars") if b]
        safe_repo_url = sanitize_http_url(repo.url, fallback=fallback_gh)
        project_cards_html.append(
            f'<article class="project-card">'
            f'<div>'
            f'<div class="project-meta">{_esc(" · ".join(meta_bits))}</div>'
            f'<h3 class="project-title">{_esc(repo.name)}</h3>'
            f'<p class="project-summary">{_esc(repo.summary)}</p>'
            f'</div>'
            f'<div class="project-footer">'
            f'<span>{_esc(repo.display_stack)}</span>'
            f'<a class="project-link" href="{_esc(safe_repo_url)}" target="_blank" rel="noopener noreferrer">View repository</a>'
            f'</div>'
            f'</article>'
        )

    skill_groups = profile.skill_groups
    focus_html = "".join(
        f'<div class="focus-item">'
        f'<h3 class="focus-name">{_esc(grp.name)}</h3>'
        f'<p class="focus-tags">{_esc(" · ".join(grp.items))}</p>'
        f'</div>'
        for grp in skill_groups
    ) if skill_groups else "".join(
        f'<div class="focus-item">'
        f'<h3 class="focus-name">{_esc(area.name)}</h3>'
        f'<p class="focus-tags">{_esc(" · ".join(area.tags))}</p>'
        f'</div>'
        for area in profile.focus
    )

    health_rows_html = "".join(
        f"<tr>"
        f"<td>{_esc(v.path.name)}</td>"
        f"<td>{v.size_bytes / 1024.0:.1f} KB</td>"
        f"<td>{v.budget_bytes / 1024.0:.0f} KB</td>"
        f'<td class="status-pass">{"PASS" if v.ok else "FAIL"}</td>'
        f"</tr>"
        for v in validations
    )

    return f"""<!DOCTYPE html>
<html lang="en" data-variant="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{_esc(idn.display_name)} — Living Profile Engine</title>
  <meta name="description" content="{_esc(profile.about_short)}">
  <meta property="og:title" content="{_esc(idn.display_name)} (@{_esc(idn.username)}) — Living Profile Engine">
  <meta property="og:description" content="{_esc(profile.about_short)}">
  <meta property="og:image" content="/assets/og.png">
  <link rel="icon" href="/assets/favicon-pixel.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="./style.css">
</head>
<body>
  <header class="topbar">
    <div class="container topbar-inner">
      <a class="brand" href="#overview">{_esc(idn.display_name)}</a>
      <nav class="nav-links" aria-label="Primary">
        <a href="#overview">Overview</a>
        <a href="#cards">Profile Cards</a>
        <a href="#projects">Projects</a>
        <a href="#surfaces">Outputs</a>
      </nav>
      <a class="btn-primary" href="/assets/resume.pdf" download="priyankparan-resume.pdf">Download Résumé</a>
    </div>
  </header>

  <main>
    <section id="overview" class="hero">
      <div class="container">
        <div class="hero-grid">
          <div>
            <p class="hero-kicker">
              <span>@{_esc(idn.username)}</span>
              <span aria-hidden="true">·</span>
              <span>{_esc(idn.role_class)}</span>
            </p>
            <h1 class="hero-title">{_esc(idn.headline)}</h1>
            <p class="hero-lead">{_esc(profile.about_short)} {_esc(profile.about_long)}</p>

            <div class="hero-meta-list">
              <div class="hero-meta-row">
                <span class="hero-meta-key">Building</span>
                <span class="hero-meta-val">{_esc(profile.building.project + " — " + profile.building.summary if profile.building else profile.status.display_text)}</span>
              </div>
              <div class="hero-meta-row">
                <span class="hero-meta-key">System</span>
                <span class="hero-meta-val">{_esc(idn.os_label)} · {_esc(idn.editor)}</span>
              </div>
              <div class="hero-meta-row">
                <span class="hero-meta-key">Stack</span>
                <span class="hero-meta-val">{_esc(idn.stack)}</span>
              </div>
            </div>

            <div class="hero-actions">
              <a class="btn-primary" href="#cards">Explore Live Cards</a>
              <a class="btn-secondary" href="https://github.com/{_esc(idn.username)}" target="_blank" rel="noopener noreferrer">Open GitHub</a>
            </div>
          </div>

          <div class="hero-visual">
            <img
              id="hero-profile-card"
              src="/assets/profile.svg"
              alt="Retro dot-matrix profile card for {_esc(idn.display_name)}"
              width="900"
              height="480"
              referrerpolicy="no-referrer"
            >
          </div>
        </div>

        <div class="kpi-strip" aria-label="GitHub 365-day summary">
          <div class="kpi-cell">
            <div class="kpi-label">Contributions (365d)</div>
            <div class="kpi-value">{st.contributions:,}</div>
            <div class="kpi-sub">{st.commits:,} commits · {st.prs} PRs</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-label">Contribution Streak</div>
            <div class="kpi-value">{st.current_streak}d</div>
            <div class="kpi-sub">Longest run: {st.longest_streak}d</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-label">Public Repositories</div>
            <div class="kpi-value">{st.repos}</div>
            <div class="kpi-sub">{st.stars} stars · {st.followers} followers</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-label">Profile Level</div>
            <div class="kpi-value">LV.{st.level}</div>
            <div class="kpi-sub">{st.exp_in_level}/{st.exp_per_level} EXP to next</div>
          </div>
        </div>
      </div>
    </section>

    <section id="cards" class="section">
      <div class="container">
        <div class="section-header">
          <div>
            <h2 class="section-title">Living Profile Cards</h2>
            <p class="section-desc">
              Every card is deterministically compiled from profile.yml and live GitHub telemetry. Switch theme tokens, light/dark polarity, or portrait rendering mode below.
            </p>
          </div>
        </div>

        <div class="controls-bar" role="region" aria-label="Card rendering controls">
          <div class="control-group">
            <span class="control-label">Theme</span>
            <div class="segmented" role="group" aria-label="Theme selection">
              <button type="button" class="seg-btn" data-control="theme" data-value="retro-crt" aria-pressed="{"true" if default_theme == "retro-crt" else "false"}">Retro CRT</button>
              <button type="button" class="seg-btn" data-control="theme" data-value="ruan-mei" aria-pressed="{"true" if default_theme == "ruan-mei" else "false"}">Ruan Mei</button>
              <button type="button" class="seg-btn" data-control="theme" data-value="mono" aria-pressed="{"true" if default_theme == "mono" else "false"}">Mono</button>
            </div>
          </div>

          <div class="control-group">
            <span class="control-label">Appearance</span>
            <div class="segmented" role="group" aria-label="Appearance polarity">
              <button type="button" class="seg-btn" data-control="variant" data-value="dark" aria-pressed="true">Dark</button>
              <button type="button" class="seg-btn" data-control="variant" data-value="light" aria-pressed="false">Light</button>
            </div>
          </div>

          <div class="control-group">
            <span class="control-label">Portrait</span>
            <div class="segmented" role="group" aria-label="Portrait rendering mode">
              <button type="button" class="seg-btn" data-control="mode" data-value="dot-matrix" aria-pressed="{"true" if default_mode == "dot-matrix" else "false"}">Dot-Matrix</button>
              <button type="button" class="seg-btn" data-control="mode" data-value="ascii" aria-pressed="{"true" if default_mode == "ascii" else "false"}">ASCII</button>
              <button type="button" class="seg-btn" data-control="mode" data-value="pixel" aria-pressed="{"true" if default_mode == "pixel" else "false"}">Pixel</button>
              <button type="button" class="seg-btn" data-control="mode" data-value="duotone" aria-pressed="{"true" if default_mode == "duotone" else "false"}">Duotone</button>
            </div>
          </div>
        </div>

        <div class="cards-grid">
          <figure class="card-frame wide">
            <figcaption class="card-caption">
              <span class="card-caption-title">Identity &amp; Portrait Card</span>
              <span class="card-caption-meta" id="active-config-meta">{_esc(default_theme)} · dark · {_esc(default_mode)}</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="profile" src="/assets/profile.svg" alt="Identity and portrait card" width="900" height="480" referrerpolicy="no-referrer">
            </div>
          </figure>

          <figure class="card-frame wide">
            <figcaption class="card-caption">
              <span class="card-caption-title">PocketNet v1 System Block Diagram</span>
              <span class="card-caption-meta">architecture.svg</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="architecture" src="/assets/architecture.svg" alt="PocketNet v1 system block diagram" width="900" height="268" referrerpolicy="no-referrer">
            </div>
          </figure>

          <figure class="card-frame">
            <figcaption class="card-caption">
              <span class="card-caption-title">Telemetry &amp; Weekly Cadence</span>
              <span class="card-caption-meta">stats.svg</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="stats" src="/assets/stats.svg" alt="Contribution stats and weekday cadence card" width="900" height="224" referrerpolicy="no-referrer">
            </div>
          </figure>

          <figure class="card-frame">
            <figcaption class="card-caption">
              <span class="card-caption-title">Language Footprint</span>
              <span class="card-caption-meta">languages.svg</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="languages" src="/assets/languages.svg" alt="Language distribution card" width="900" height="184" referrerpolicy="no-referrer">
            </div>
          </figure>

          <figure class="card-frame wide">
            <figcaption class="card-caption">
              <span class="card-caption-title">365-Day Contribution Heatmap</span>
              <span class="card-caption-meta">heatmap.svg</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="heatmap" src="/assets/heatmap.svg" alt="Contribution calendar heatmap card" width="900" height="218" referrerpolicy="no-referrer">
            </div>
          </figure>

          <figure class="card-frame">
            <figcaption class="card-caption">
              <span class="card-caption-title">Pinned &amp; Featured Projects</span>
              <span class="card-caption-meta">projects.svg</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="projects" src="/assets/projects.svg" alt="Featured projects card" width="900" height="{projects_h}" referrerpolicy="no-referrer">
            </div>
          </figure>

          <figure class="card-frame">
            <figcaption class="card-caption">
              <span class="card-caption-title">Recent Activity Log</span>
              <span class="card-caption-meta">timeline.svg</span>
            </figcaption>
            <div class="svg-surface">
              <img data-card="timeline" src="/assets/timeline.svg" alt="Recent activity timeline card" width="900" height="{timeline_h}" referrerpolicy="no-referrer">
            </div>
          </figure>
        </div>
      </div>
    </section>

    <section id="projects" class="section">
      <div class="container">
        <div class="section-header">
          <div>
            <h2 class="section-title">Hardware, Silicon &amp; Linux Work</h2>
            <p class="section-desc">
              Public repositories synchronized directly from GitHub with exact repository descriptions and language metadata.
            </p>
          </div>
        </div>

        <div class="projects-grid">
          {''.join(project_cards_html)}
        </div>

        <div class="focus-grid" aria-label="Core focus domains">
          {focus_html}
        </div>
      </div>
    </section>

    <section id="surfaces" class="section">
      <div class="container">
        <div class="section-header">
          <div>
            <h2 class="section-title">Multi-Surface Outputs &amp; Build Health</h2>
            <p class="section-desc">
              One validated profile.yml generates README.md, README.ja.md, machine-readable profile.json, a 1200×630 Open Graph preview, a PDF résumé, and deterministic SVG validation reports.
            </p>
          </div>
        </div>

        <div class="tablist" role="tablist" aria-label="Generated profile surfaces">
          <button type="button" class="tab-btn" role="tab" id="tab-readme-en" aria-controls="panel-readme-en" aria-selected="true">README (English)</button>
          <button type="button" class="tab-btn" role="tab" id="tab-readme-ja" aria-controls="panel-readme-ja" aria-selected="false">README (日本語)</button>
          <button type="button" class="tab-btn" role="tab" id="tab-profile-json" aria-controls="panel-profile-json" aria-selected="false">profile.json</button>
          <button type="button" class="tab-btn" role="tab" id="tab-og" aria-controls="panel-og" aria-selected="false">Social &amp; Résumé</button>
          <button type="button" class="tab-btn" role="tab" id="tab-health" aria-controls="panel-health" aria-selected="false">Engine Health</button>
        </div>

        <div class="surface-panel" role="tabpanel" id="panel-readme-en" aria-labelledby="tab-readme-en">
          <pre class="code-view">{_esc(readme_en)}</pre>
        </div>

        <div class="surface-panel" role="tabpanel" id="panel-readme-ja" aria-labelledby="tab-readme-ja" hidden>
          <pre class="code-view">{_esc(readme_ja)}</pre>
        </div>

        <div class="surface-panel" role="tabpanel" id="panel-profile-json" aria-labelledby="tab-profile-json" hidden>
          <pre class="code-view">{_esc(profile_json)}</pre>
        </div>

        <div class="surface-panel" role="tabpanel" id="panel-og" aria-labelledby="tab-og" hidden>
          <img class="og-preview" src="/assets/og.png" alt="1200x630 Open Graph preview card for {_esc(idn.username)}" width="1200" height="630" referrerpolicy="no-referrer">
          <div class="hero-actions">
            <a class="btn-primary" href="/assets/og.png" download="priyankparan-og.png">Download OG PNG</a>
            <a class="btn-secondary" href="/assets/resume.pdf" download="priyankparan-resume.pdf">Download PDF Résumé</a>
            <a class="btn-secondary" href="/assets/profile.json" download="profile.json">Download profile.json</a>
          </div>
        </div>

        <div class="surface-panel" role="tabpanel" id="panel-health" aria-labelledby="tab-health" hidden>
          <div class="fingerprint-grid">
            <div class="fp-item">
              <div class="fp-label">Fast-Lane Fingerprint (identity · status · portrait)</div>
              <div class="fp-hash">{_esc(fast_fp)}</div>
            </div>
            <div class="fp-item">
              <div class="fp-label">Slow-Lane Fingerprint (stats · heatmap · activity)</div>
              <div class="fp-hash">{_esc(slow_fp)}</div>
            </div>
          </div>
          <table class="health-table">
            <thead>
              <tr>
                <th>Artifact</th>
                <th>Size</th>
                <th>Budget</th>
                <th>Validation</th>
              </tr>
            </thead>
            <tbody>
              {health_rows_html}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <span>Compiled deterministically from profile.yml by profile-os</span>
      <div class="footer-links">
        <a href="https://github.com/{_esc(idn.username)}" target="_blank" rel="noopener noreferrer">GitHub</a>
        <a href="/assets/profile.json">profile.json</a>
        <a href="/assets/STATUS.json">STATUS.json</a>
        <a href="/assets/resume.pdf">resume.pdf</a>
      </div>
    </div>
  </footer>

  <script>
    (function () {{
      const state = {{
        theme: "{_esc(default_theme)}",
        variant: "dark",
        mode: "{_esc(default_mode)}"
      }};

      const heroImg = document.getElementById("hero-profile-card");
      const metaLabel = document.getElementById("active-config-meta");
      const cardImgs = Array.from(document.querySelectorAll("img[data-card]"));

      function cardUrl(name) {{
        const isDefault = state.theme === "{_esc(default_theme)}" && state.mode === "{_esc(default_mode)}";
        if (isDefault && window.location.protocol !== "http:" && window.location.protocol !== "https:") {{
          const suffix = state.variant === "light" ? "-light" : "";
          return "/assets/" + name + suffix + ".svg";
        }}
        if (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" || window.location.hostname.includes("run.app")) {{
          const qs = new URLSearchParams({{
            theme: state.theme,
            variant: state.variant,
            mode: state.mode
          }});
          return "/api/card/" + encodeURIComponent(name) + "?" + qs.toString();
        }}
        const suffix = state.variant === "light" ? "-light" : "";
        return "/assets/" + name + suffix + ".svg";
      }}

      function applyState() {{
        document.documentElement.setAttribute("data-variant", state.variant);
        if (metaLabel) {{
          metaLabel.textContent = state.theme + " · " + state.variant + " · " + state.mode;
        }}
        if (heroImg) {{
          heroImg.src = cardUrl("profile");
        }}
        cardImgs.forEach(function (img) {{
          const name = img.getAttribute("data-card");
          if (name) {{
            img.src = cardUrl(name);
          }}
        }});
      }}

      document.querySelectorAll(".seg-btn").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          const key = btn.getAttribute("data-control");
          const val = btn.getAttribute("data-value");
          if (!key || !val) return;
          state[key] = val;
          document.querySelectorAll('.seg-btn[data-control="' + key + '"]').forEach(function (other) {{
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          }});
          applyState();
        }});
      }});

      const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
      tabs.forEach(function (tab) {{
        tab.addEventListener("click", function () {{
          tabs.forEach(function (other) {{
            const selected = other === tab;
            other.setAttribute("aria-selected", selected ? "true" : "false");
            const panelId = other.getAttribute("aria-controls");
            const panel = panelId ? document.getElementById(panelId) : null;
            if (panel) panel.hidden = !selected;
          }});
        }});
      }});
    }})();
  </script>
</body>
</html>
"""
