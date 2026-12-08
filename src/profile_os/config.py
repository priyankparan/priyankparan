"""Load and validate profile.yml with built-in monochrome theme and schema rules (zero external deps)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .model import Theme, ThemePalette
from .yaml_loader import load_yaml


class ConfigError(ValueError):
    """Raised when profile.yml or theme configuration fails validation."""


PROFILE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["version", "identity", "about", "now", "focus", "projects", "theme", "stats"],
    "properties": {
        "version": {"type": "integer", "const": 1},
        "identity": {
            "type": "object",
            "additionalProperties": False,
            "required": ["username", "display_name", "tagline", "class"],
            "properties": {
                "username": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 39,
                    "pattern": r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$",
                },
                "display_name": {"type": "string", "minLength": 1, "maxLength": 80},
                "headline": {"type": "string", "maxLength": 120},
                "tagline": {"type": "string", "maxLength": 120},
                "class": {"type": "string", "maxLength": 80},
                "stack": {"type": "string", "maxLength": 120},
                "location": {"type": "string", "maxLength": 80},
            },
        },
        "about": {
            "type": "object",
            "additionalProperties": False,
            "required": ["short"],
            "properties": {
                "short": {"type": "string", "minLength": 1, "maxLength": 300},
                "long_md": {"type": "string", "maxLength": 2000},
            },
        },
        "now": {
            "type": "object",
            "additionalProperties": False,
            "required": ["source", "fallback"],
            "properties": {
                "source": {"type": "string", "enum": ["github_status", "manual"]},
                "fallback": {"type": "string", "maxLength": 120},
            },
        },
        "focus": {
            "type": "array",
            "maxItems": 8,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "tags"],
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": 40},
                    "tags": {
                        "type": "array",
                        "items": {"type": "string", "minLength": 1, "maxLength": 32},
                        "maxItems": 6,
                    },
                },
            },
        },
        "projects": {
            "type": "object",
            "additionalProperties": False,
            "required": ["source", "max"],
            "properties": {
                "source": {"type": "string", "enum": ["pinned", "list", "topics", "none"]},
                "max": {"type": "integer", "minimum": 0, "maximum": 12},
                "pin_overrides": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "blurb": {"type": "string", "maxLength": 160},
                            "badge": {"type": "string", "maxLength": 20},
                            "domain": {"type": "string", "maxLength": 40},
                            "stack": {"type": "string", "maxLength": 80},
                            "status": {"type": "string", "maxLength": 24},
                        },
                    },
                },
                "hide": {"type": "array", "items": {"type": "string"}},
            },
        },
        "building": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "project": {"type": "string", "maxLength": 60},
                "repo": {"type": "string", "maxLength": 200},
                "summary": {"type": "string", "maxLength": 200},
                "status": {"type": "string", "maxLength": 200},
                "next_step": {"type": "string", "maxLength": 200},
                "ethics_note": {"type": "string", "maxLength": 240},
            },
        },
        "skill_groups": {
            "type": "array",
            "maxItems": 6,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "items"],
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": 40},
                    "items": {
                        "type": "array",
                        "items": {"type": "string", "minLength": 1, "maxLength": 60},
                        "maxItems": 10,
                    },
                },
            },
        },
        "notes": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "title": {"type": "string", "maxLength": 60},
                "url": {"type": "string", "maxLength": 200},
                "description": {"type": "string", "maxLength": 280},
            },
        },
        "links": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "email": {"type": "string"},
                "website": {"type": "string"},
                "linkedin": {"type": "string"},
            },
        },
        "theme": {
            "type": "object",
            "additionalProperties": False,
            "required": ["name"],
            "properties": {
                "name": {"type": "string", "enum": ["mono", "ruan_mei"]},
                "accent": {"type": "string", "pattern": r"^#[0-9a-fA-F]{6}$"},
                "accent2": {"type": "string", "pattern": r"^#[0-9a-fA-F]{6}$"},
                "scanlines": {"type": "boolean"},
                "motion": {"type": "string", "enum": ["auto", "reduced", "full"]},
                "variants": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["dark", "light"]},
                    "minItems": 1,
                    "uniqueItems": True,
                },
            },
        },
        "stats": {
            "type": "object",
            "additionalProperties": False,
            "required": ["window_days"],
            "properties": {
                "window_days": {"type": "integer", "minimum": 7, "maximum": 365},
                "level": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {"exp_per_level": {"type": "integer", "minimum": 5, "maximum": 500}},
                },
            },
        },
    },
}

BUILTIN_THEMES: dict[str, dict[str, Any]] = {
    "ruan_mei": {
        "name": "ruan_mei",
        "label": "Ruan Mei — Celadon Jade & Plum Monograph",
        "description": "Honkai: Star Rail Ruan Mei inspired celadon jade, antique gold filigree, and plum blossom scholar palette.",
        "scanlines": False,
        "vignette": False,
        "font_mono": "'JetBrains Mono','Fira Code','SF Mono',Consolas,'DejaVu Sans Mono',monospace",
        "font_sans": "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif",
        "dark": {
            "bg": "#081114",
            "panel": "#0e1b20",
            "border": "#213c44",
            "track": "#13262d",
            "accent": "#57c7b5",
            "accent2": "#d8b67b",
            "accent3": "#df8ea5",
            "text": "#eef5f3",
            "muted": "#88a6a4",
            "heat": ["#112228", "#1f494d", "#327c7b", "#57c7b5", "#e7c98f"],
        },
        "light": {
            "bg": "#f8f6f0",
            "panel": "#ffffff",
            "border": "#d7dfd9",
            "track": "#ebf0ed",
            "accent": "#17736a",
            "accent2": "#966d2e",
            "accent3": "#b5496c",
            "text": "#132426",
            "muted": "#536b69",
            "heat": ["#ebf0ed", "#b3dad2", "#6ab3a6", "#1d857b", "#966d2e"],
        },
    },
    "mono": {
        "name": "mono",
        "label": "Monochrome Field Notebook",
        "description": "Strictly black and white scholarly field-notebook contrast for GitHub dark and light modes.",
        "scanlines": False,
        "vignette": False,
        "font_mono": "'JetBrains Mono','Fira Code','SF Mono',Consolas,'DejaVu Sans Mono',monospace",
        "font_sans": "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif",
        "dark": {
            "bg": "#000000",
            "panel": "#0a0a0a",
            "border": "#2e2e2e",
            "track": "#1a1a1a",
            "accent": "#ffffff",
            "accent2": "#b0b0b0",
            "accent3": "#d4d4d4",
            "text": "#ffffff",
            "muted": "#8a8a8a",
            "heat": ["#1a1a1a", "#444444", "#777777", "#b0b0b0", "#ffffff"],
        },
        "light": {
            "bg": "#ffffff",
            "panel": "#fafafa",
            "border": "#d4d4d4",
            "track": "#f2f2f2",
            "accent": "#000000",
            "accent2": "#4a4a4a",
            "accent3": "#262626",
            "text": "#000000",
            "muted": "#595959",
            "heat": ["#f2f2f2", "#c4c4c4", "#8a8a8a", "#4a4a4a", "#000000"],
        },
    },
}


def find_repo_root(start: Path | None = None) -> Path:
    cur = (start or Path.cwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / "profile.yml").exists():
            return candidate
    return cur


def load_schema(root: Path | None = None) -> dict[str, Any]:
    del root
    return PROFILE_SCHEMA


def validate_against_schema(data: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    errors: list[str] = []
    expected_type = schema.get("type")
    if expected_type == "object":
        if not isinstance(data, dict):
            return [f"{path}: expected object, got {type(data).__name__}"]
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{path}: missing required key '{req}'")
        props = schema.get("properties", {})
        addl = schema.get("additionalProperties", True)
        for key, val in data.items():
            if key in props:
                errors.extend(validate_against_schema(val, props[key], f"{path}.{key}"))
            elif addl is False:
                errors.append(f"{path}: unknown key '{key}'")
            elif isinstance(addl, dict):
                errors.extend(validate_against_schema(val, addl, f"{path}.{key}"))
    elif expected_type == "array":
        if not isinstance(data, list):
            return [f"{path}: expected array, got {type(data).__name__}"]
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append(f"{path}: expected at least {schema['minItems']} items")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errors.append(f"{path}: expected at most {schema['maxItems']} items")
        if schema.get("uniqueItems") and len(set(json.dumps(x, sort_keys=True) for x in data)) != len(data):
            errors.append(f"{path}: items must be unique")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(data):
                errors.extend(validate_against_schema(item, item_schema, f"{path}[{idx}]"))
    elif expected_type == "string":
        if not isinstance(data, str):
            return [f"{path}: expected string, got {type(data).__name__}"]
        if "minLength" in schema and len(data) < schema["minLength"]:
            errors.append(f"{path}: string shorter than {schema['minLength']}")
        if "maxLength" in schema and len(data) > schema["maxLength"]:
            errors.append(f"{path}: string longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errors.append(f"{path}: value {data!r} does not match pattern {schema['pattern']!r}")
    elif expected_type == "integer":
        if isinstance(data, bool) or not isinstance(data, int):
            return [f"{path}: expected integer, got {type(data).__name__}"]
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: value {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: value {data} > maximum {schema['maximum']}")
    elif expected_type == "number":
        if isinstance(data, bool) or not isinstance(data, (int, float)):
            return [f"{path}: expected number, got {type(data).__name__}"]
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: value {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: value {data} > maximum {schema['maximum']}")
    elif expected_type == "boolean":
        if not isinstance(data, bool):
            return [f"{path}: expected boolean, got {type(data).__name__}"]

    if "const" in schema and data != schema["const"]:
        errors.append(f"{path}: expected constant {schema['const']!r}, got {data!r}")
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: value {data!r} must be one of {schema['enum']}")
    return errors


def validate_semantic_rules(cfg: dict[str, Any], root: Path | None = None) -> list[str]:
    del root
    errors: list[str] = []
    theme_name = (cfg.get("theme") or {}).get("name")
    if theme_name and theme_name not in BUILTIN_THEMES:
        errors.append(f"$.theme.name: theme '{theme_name}' is not supported")
    return errors


def load_config(root: Path, config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (root / "profile.yml")
    if not path.exists():
        raise ConfigError(f"Profile config not found: {path}")
    raw = load_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ConfigError(f"{path} must parse to a YAML mapping")
    errors = validate_against_schema(raw, PROFILE_SCHEMA)
    if not errors:
        errors.extend(validate_semantic_rules(raw, root))
    if errors:
        formatted = "\n  - ".join(errors)
        raise ConfigError(f"Invalid profile configuration ({path}):\n  - {formatted}")
    return raw


def _build_palette(raw: dict[str, Any], accent_override: str | None = None, accent2_override: str | None = None) -> ThemePalette:
    heat = tuple(raw["heat"])
    if len(heat) != 5:
        raise ConfigError("Theme heat palette must have exactly 5 colors")
    return ThemePalette(
        bg=raw["bg"],
        panel=raw["panel"],
        border=raw["border"],
        track=raw["track"],
        accent=accent_override or raw["accent"],
        accent2=accent2_override or raw["accent2"],
        accent3=raw.get("accent3", accent_override or raw["accent"]),
        text=raw["text"],
        muted=raw["muted"],
        heat=heat,  # type: ignore[arg-type]
    )


def list_themes(root: Path | None = None) -> list[str]:
    del root
    return sorted(BUILTIN_THEMES.keys())


def load_theme(root: Path | None, theme_name: str, cfg_theme: dict[str, Any] | None = None) -> Theme:
    del root
    data = BUILTIN_THEMES.get(theme_name)
    if data is None:
        raise ConfigError(f"Theme '{theme_name}' is not available")
    apply_overrides = cfg_theme is not None and cfg_theme.get("name") == theme_name
    accent = cfg_theme.get("accent") if apply_overrides else None
    accent2 = cfg_theme.get("accent2") if apply_overrides else None
    scanlines = cfg_theme.get("scanlines", data.get("scanlines", False)) if apply_overrides else data.get("scanlines", False)
    return Theme(
        name=data["name"],
        label=data.get("label", data["name"]),
        description=data.get("description", ""),
        scanlines=bool(scanlines),
        vignette=bool(data.get("vignette", False)),
        font_mono=data.get("font_mono", "'JetBrains Mono',Consolas,monospace"),
        font_sans=data.get("font_sans", "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"),
        dark=_build_palette(data["dark"], accent_override=accent, accent2_override=accent2),
        light=_build_palette(data["light"]),
    )
