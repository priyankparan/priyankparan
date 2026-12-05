# Security Policy

This repository contains the **Living Profile Engine (`profile-os`)** under `src/profile_os/`, declarative profile configuration (`profile.yml`), themes, templates, and GitHub Actions automation.

## Security Guarantees

- **No secrets in git**: No tokens, API keys, or credentials are committed. `.gitignore` excludes `.env`, `.env.*`, `*.pem`, `*.key`, and local caches.
- **Least privilege workflows**:
  - `.github/workflows/ci.yml` runs with `contents: read`.
  - `.github/workflows/update.yml` uses SHA-pinned GitHub Actions and runs only on schedule, pushes to `main`, manual dispatch, or repository dispatch (never on untrusted `pull_request_target`).
  - `.github/workflows/issue-ops.yml` strictly enforces `github.actor == github.repository_owner`.
- **Fail closed**: If data collection or SVG validation fails, no partial or broken artifacts are published, and the last known good profile remains live.
- **Safe SVG output**: Every generated SVG is validated for well-formed XML, size budgets, zero `<script>` tags, and zero external `http(s)://` references.

## Reporting a Vulnerability

If you discover a security issue, please open a private security advisory on GitHub rather than a public issue.
