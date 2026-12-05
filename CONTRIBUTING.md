# Contributing & Local Development

## Quick Start

Edit `profile.yml` — it is the single source of truth for identity, focus areas, skills, projects, portrait settings, and themes.

```bash
# Validate profile.yml, themes, and generated SVGs
PYTHONPATH=src python3 -m profile_os doctor --strict

# Build all surfaces locally using offline deterministic sample data
PYTHONPATH=src python3 -m profile_os build --sample

# Build using live GitHub data (set GH_TOKEN for GraphQL status, pinned repos, and heatmap)
GH_TOKEN=... PYTHONPATH=src python3 -m profile_os build

# Run unit & snapshot tests
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Start local interactive preview server on http://localhost:3000
npm run dev
```

## Adding a Theme

1. Add a YAML palette file under `themes/<name>.yml` with both `dark` and `light` token maps (`bg`, `panel`, `border`, `track`, `accent`, `accent2`, `accent3`, `text`, `muted`, `heat`).
2. Register the theme name in `schema/profile.schema.json`.
3. Run `PYTHONPATH=src python3 -m profile_os build --sample --theme <name>` and `doctor --strict`.
