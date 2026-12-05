# Security Policy

This repository contains the **Living Profile Engine (`profile-os`)** under `src/profile_os/`, declarative profile configuration (`profile.yml`), themes, templates, and GitHub Actions automation.

## Security Guarantees

- **No secrets in git**: No tokens, API keys, or credentials are committed. Optional environment variables are documented as empty placeholders in `.env.example`, and `.gitignore` excludes `.env`, `.env.*`, `*.pem`, `*.key`, and local caches.
- **Least privilege workflows**:
  - `.github/workflows/ci.yml` runs with `contents: read`.
  - `.github/workflows/update.yml` uses SHA-pinned GitHub Actions and runs every 6 hours (`17 */6 * * *`), on pushes to `main`, manual dispatch, or repository dispatch (never on untrusted `pull_request_target`).
  - `.github/workflows/issue-ops.yml` strictly enforces `github.actor == github.repository_owner` and avoids raw shell interpolation of issue titles.
- **Strict input, file & network boundaries**:
  - Local file paths are resolved and confined strictly within the repository root or `/assets` directory.
  - Outbound fetches for optional avatars or feeds require `https://`, block loopback, private, and cloud-metadata IP ranges, and enforce strict response size limits.
  - Git branch and remote names are validated against a strict allowlist before execution.
- **Fail closed**: If data collection or SVG validation fails, no partial or broken artifacts are published, and the last known good profile remains live.
- **Safe SVG & web output**: Every generated SVG is validated for well-formed XML, size budgets, zero `<script>`/`<foreignObject>` tags, zero inline `on*=` handlers, zero `javascript:`/`data:text/html` URIs, zero `<!DOCTYPE`/`<!ENTITY` declarations, and zero external `http(s)://` references. Served SVGs also include a strict `Content-Security-Policy` header (`default-src 'none'; style-src 'unsafe-inline'`).

## Reporting a Vulnerability

If you discover a security issue, please open a private security advisory on GitHub rather than a public issue.
