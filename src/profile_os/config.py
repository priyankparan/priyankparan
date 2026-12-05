"""Load and validate profile.yml and theme files."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .model import Theme, ThemePalette
from .yaml_loader import load_yaml

try:
    import jsonschema as _jsonschema  # type: ignore[import-not-found]
except ImportError:
    _jsonschema = None


class ConfigError(ValueError):
    """Raised when profile.yml or theme configuration fails validation."""


def find_repo_root(start: Path | None = None) -> Path:
    cur = (start or Path.cwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / "profile.yml").exists() or (candidate / "schema" / "profile.schema.json").exists():
            return candidate
    return cur


def load_schema(root: Path) -> dict[str, Any]:
    schema_path = root / "schema" / "profile.schema.json"
    if not schema_path.exists():
        raise ConfigError(f"Missing schema file: {schema_path}")
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_against_schema(data: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    errors: list[str] = []
    if _jsonschema is not None:
        validator = _jsonschema.Draft202012Validator(schema)
        for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
            loc = "$" + "".join(f".{p}" if isinstance(p, str) else f"[{p}]" for p in err.path)
            errors.append(f"{loc}: {err.message}")
        return errors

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


def validate_semantic_rules(cfg: dict[str, Any], root: Path) -> list[str]:
    errors: list[str] = []
    portrait = cfg.get("portrait", {})
    crop = portrait.get("crop")
    if crop:
        x0, y0, x1, y1 = crop
        if x1 <= x0 or y1 <= y0:
            errors.append(f"$.portrait.crop: invalid crop box {crop} (x1 must be > x0 and y1 > y0)")
    if portrait.get("source") == "file":
        rel = portrait.get("file")
        if not rel:
            errors.append("$.portrait.file: required when portrait.source is 'file'")
        else:
            p = (root / rel).resolve()
            if p.exists() and crop:
                try:
                    from .render.png_codec import read_png_dimensions

                    w, h = read_png_dimensions(p)
                    if crop[2] > w or crop[3] > h:
                        errors.append(f"$.portrait.crop: box {crop} exceeds image bounds ({w}x{h}) for {rel}")
                except Exception:
                    pass
    contrast = portrait.get("contrast", {})
    if contrast and contrast.get("low_pct", 0) >= contrast.get("high_pct", 100):
        errors.append("$.portrait.contrast: low_pct must be smaller than high_pct")
    return errors


def load_config(root: Path, config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (root / "profile.yml")
    if not path.exists():
        raise ConfigError(f"Profile config not found: {path}")
    raw = load_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ConfigError(f"{path} must parse to a YAML mapping")
    schema = load_schema(root)
    errors = validate_against_schema(raw, schema)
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


def list_themes(root: Path) -> list[str]:
    themes_dir = root / "themes"
    if not themes_dir.exists():
        return []
    return sorted(p.stem for p in themes_dir.glob("*.yml"))


def load_theme(root: Path, theme_name: str, cfg_theme: dict[str, Any] | None = None) -> Theme:
    themes_dir = root / "themes"
    theme_file = themes_dir / f"{theme_name}.yml"
    if not theme_file.exists():
        raise ConfigError(f"Theme '{theme_name}' not found in {themes_dir}")
    data = load_yaml(theme_file.read_text(encoding="utf-8"))
    apply_overrides = cfg_theme is not None and cfg_theme.get("name") == theme_name
    accent = cfg_theme.get("accent") if apply_overrides else None
    accent2 = cfg_theme.get("accent2") if apply_overrides else None
    scanlines = cfg_theme.get("scanlines", data.get("scanlines", True)) if apply_overrides else data.get("scanlines", True)
    return Theme(
        name=data["name"],
        label=data.get("label", data["name"]),
        description=data.get("description", ""),
        scanlines=bool(scanlines),
        vignette=bool(data.get("vignette", True)),
        font_mono=data.get("font_mono", "'JetBrains Mono',Consolas,monospace"),
        dark=_build_palette(data["dark"], accent_override=accent, accent2_override=accent2),
        light=_build_palette(data["light"]),
    )
