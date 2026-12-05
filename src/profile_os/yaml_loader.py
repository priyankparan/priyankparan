"""YAML loader using PyYAML when available with a strict stdlib subset parser fallback."""

from __future__ import annotations

import json
from typing import Any

try:
    import yaml as _pyyaml  # type: ignore[import-not-found]
except ImportError:
    _pyyaml = None


def load_yaml(text: str) -> Any:
    if _pyyaml is not None:
        return _pyyaml.safe_load(text)
    return _parse_yaml_subset(text)


def _strip_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or line[i - 1].isspace():
                return line[:i].rstrip()
    return line.rstrip()


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth_sq = 0
    depth_cu = 0
    in_single = False
    in_double = False
    escaped = False
    for ch in text:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\" and in_double:
            buf.append(ch)
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            if ch == "[":
                depth_sq += 1
            elif ch == "]":
                depth_sq -= 1
            elif ch == "{":
                depth_cu += 1
            elif ch == "}":
                depth_cu -= 1
            elif ch == sep and depth_sq == 0 and depth_cu == 0:
                parts.append("".join(buf).strip())
                buf = []
                continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _find_colon(text: str) -> int:
    in_single = False
    in_double = False
    escaped = False
    depth_sq = 0
    depth_cu = 0
    for i, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            if ch == "[":
                depth_sq += 1
            elif ch == "]":
                depth_sq -= 1
            elif ch == "{":
                depth_cu += 1
            elif ch == "}":
                depth_cu -= 1
            elif ch == ":" and depth_sq == 0 and depth_cu == 0:
                if i + 1 == len(text) or text[i + 1].isspace():
                    return i
    return -1


def _parse_scalar(val: str) -> Any:
    s = val.strip()
    if not s or s in ("null", "Null", "NULL", "~"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return json.loads(s)
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(item) for item in _split_top_level(inner)]
    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        if not inner:
            return {}
        out: dict[str, Any] = {}
        for item in _split_top_level(inner):
            idx = _find_colon(item)
            if idx == -1:
                raise ValueError(f"Invalid inline mapping item: {item!r}")
            k = str(_parse_scalar(item[:idx]))
            v = _parse_scalar(item[idx + 1 :])
            out[k] = v
        return out
    try:
        if s.isdigit() or (s.startswith("-") and s[1:].isdigit()):
            return int(s)
        if any(c in s for c in (".", "e", "E")):
            return float(s)
    except ValueError:
        pass
    return s


def _parse_yaml_subset(text: str) -> Any:
    raw_lines = text.splitlines()
    lines: list[tuple[int, str, str]] = []
    for raw in raw_lines:
        cleaned = _strip_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        lines.append((indent, cleaned.lstrip(" "), raw))

    if not lines:
        return {}

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(lines):
            return {}, idx
        cur_indent, content, _ = lines[idx]
        if content.startswith("- ") or content == "-":
            return parse_seq(idx, cur_indent)
        return parse_map(idx, cur_indent)

    def parse_seq(idx: int, seq_indent: int) -> tuple[list[Any], int]:
        result: list[Any] = []
        while idx < len(lines):
            indent, content, _ = lines[idx]
            if indent < seq_indent or indent > seq_indent or not (content.startswith("- ") or content == "-"):
                break
            rest = content[2:].strip() if content.startswith("- ") else ""
            idx += 1
            if not rest:
                if idx < len(lines) and lines[idx][0] > seq_indent:
                    val, idx = parse_block(idx, lines[idx][0])
                    result.append(val)
                else:
                    result.append(None)
                continue
            colon_pos = _find_colon(rest)
            if colon_pos != -1 and not rest.startswith("{") and not rest.startswith("["):
                item_map: dict[str, Any] = {}
                k = str(_parse_scalar(rest[:colon_pos]))
                v_str = rest[colon_pos + 1 :].strip()
                if v_str:
                    item_map[k] = _parse_scalar(v_str)
                elif idx < len(lines) and lines[idx][0] > seq_indent + 2:
                    item_map[k], idx = parse_block(idx, lines[idx][0])
                else:
                    item_map[k] = None
                if idx < len(lines) and lines[idx][0] >= seq_indent + 2:
                    extra, idx = parse_map(idx, lines[idx][0])
                    if isinstance(extra, dict):
                        item_map.update(extra)
                result.append(item_map)
            else:
                result.append(_parse_scalar(rest))
        return result, idx

    def parse_map(idx: int, map_indent: int) -> tuple[dict[str, Any], int]:
        result: dict[str, Any] = {}
        while idx < len(lines):
            indent, content, _ = lines[idx]
            if indent != map_indent or content.startswith("- "):
                break
            colon_pos = _find_colon(content)
            if colon_pos == -1:
                raise ValueError(f"Expected key: value at {content!r}")
            key = str(_parse_scalar(content[:colon_pos]))
            val_str = content[colon_pos + 1 :].strip()
            idx += 1
            if val_str in ("|", ">", "|-", ">-"):
                block_lines: list[str] = []
                block_indent: int | None = None
                while idx < len(lines) and lines[idx][0] > map_indent:
                    if block_indent is None:
                        block_indent = lines[idx][0]
                    block_lines.append(lines[idx][2][block_indent:].rstrip())
                    idx += 1
                sep = " " if val_str.startswith(">") else "\n"
                result[key] = sep.join(block_lines).strip()
            elif val_str:
                result[key] = _parse_scalar(val_str)
            else:
                if idx < len(lines) and lines[idx][0] > map_indent:
                    val, idx = parse_block(idx, lines[idx][0])
                    result[key] = val
                else:
                    result[key] = None
        return result, idx

    parsed, _ = parse_block(0, lines[0][0])
    return parsed
