#!/usr/bin/env python3
"""SARNIÇ S1 (SRN-S1) parameter loader and schema validator.

Loads ``spec/params.yaml`` as the single source of truth for all CAD journals,
envelope generators, and analysis scripts.

Usage:
    from tools.params import get, require, get_entry

    t = require("sheet.thickness_primary")
    w = get("envelope.outer_width")  # returns None while TBD

CLI:
    python tools/params.py --check
    python tools/params.py --get board.width_x
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PARAMS_PATH = REPO_ROOT / "spec" / "params.yaml"

REQUIRED_META_KEYS = (
    "project",
    "code",
    "revision",
    "units",
    "last_updated",
    "schema_version",
)
LEAF_REQUIRED_KEYS = {"value", "unit", "source"}
LEAF_ALLOWED_KEYS = {"value", "unit", "source", "notes", "uncertainty"}

_CACHE: dict[Path, dict[str, Any]] = {}


def load(path: Path | str | None = None, *, reload: bool = False) -> dict[str, Any]:
    """Load and return the parsed YAML dictionary from ``spec/params.yaml``."""
    resolved = Path(path).resolve() if path is not None else DEFAULT_PARAMS_PATH
    if reload or resolved not in _CACHE:
        with resolved.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            raise ValueError(f"{resolved}: root YAML document must be a mapping")
        _CACHE[resolved] = data
    return _CACHE[resolved]


def _is_leaf_entry(node: Any) -> bool:
    """Return True if *node* looks like a parameter leaf mapping."""
    return isinstance(node, dict) and bool(LEAF_REQUIRED_KEYS & set(node.keys()))


def get_entry(dot_path: str, path: Path | str | None = None) -> dict[str, Any]:
    """Return the full ``{value, unit, source}`` mapping at *dot_path*."""
    data = load(path)
    parts = dot_path.split(".")
    cur: Any = data
    for part in parts:
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(f"Parameter path not found: '{dot_path}' (missing '{part}')")
        cur = cur[part]
    if not isinstance(cur, dict) or not LEAF_REQUIRED_KEYS.issubset(cur.keys()):
        raise KeyError(
            f"Path '{dot_path}' does not resolve to a parameter leaf (value/unit/source)"
        )
    return cur


def get(dot_path: str, path: Path | str | None = None) -> Any:
    """Return the ``value`` of the parameter at *dot_path* (may be ``None``)."""
    return get_entry(dot_path, path=path)["value"]


def require(dot_path: str, path: Path | str | None = None) -> Any:
    """Return the non-null ``value`` at *dot_path*, raising ValueError if null."""
    entry = get_entry(dot_path, path=path)
    val = entry["value"]
    if val is None:
        raise ValueError(
            f"Parameter '{dot_path}' is null (TBD; source={entry.get('source')!r}). "
            "Resolve the tracking issue before consuming this value."
        )
    return val


def _walk_validate(
    node: Any,
    prefix: str,
    errors: list[str],
    stats: dict[str, Any],
) -> None:
    if not isinstance(node, dict):
        errors.append(f"{prefix}: expected mapping, got {type(node).__name__}")
        return

    if _is_leaf_entry(node):
        missing = LEAF_REQUIRED_KEYS - set(node.keys())
        if missing:
            errors.append(f"{prefix}: missing required keys {sorted(missing)}")
            return
        extra = set(node.keys()) - LEAF_ALLOWED_KEYS
        if extra:
            errors.append(f"{prefix}: unexpected keys {sorted(extra)}")

        val = node["value"]
        unit = node["unit"]
        source = node["source"]

        if not isinstance(unit, str) or not unit.strip():
            errors.append(f"{prefix}: 'unit' must be a non-empty string")
        if not isinstance(source, str) or not source.strip():
            errors.append(f"{prefix}: 'source' must be a non-empty string")

        stats["total"] += 1
        if val is None:
            stats["null_count"] += 1
            stats["null_paths"].append(prefix)
        else:
            stats["populated"] += 1
            if isinstance(source, str) and source.strip().upper().startswith("TBD"):
                errors.append(
                    f"{prefix}: non-null value ({val!r}) cannot have TBD source ({source!r})"
                )
        return

    if not node:
        errors.append(f"{prefix}: empty section mapping")
        return

    for key, child in node.items():
        child_prefix = f"{prefix}.{key}" if prefix else str(key)
        _walk_validate(child, child_prefix, errors, stats)


def _check_null_todo_comments(path: Path, errors: list[str]) -> None:
    """Verify every ``value: null`` line in the YAML file carries a ``TODO(#n)`` comment."""
    pattern = re.compile(r"^\s*value:\s*null\b(.*)$")
    todo_re = re.compile(r"#.*TODO\(#\d+\)")
    with path.open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            m = pattern.match(line)
            if m and not todo_re.search(m.group(1)):
                errors.append(
                    f"{path.name}:{lineno}: 'value: null' must include a '# TODO(#<issue>)' comment"
                )


def validate(path: Path | str | None = None) -> tuple[list[str], dict[str, Any]]:
    """Validate ``spec/params.yaml`` and return ``(errors, stats)``."""
    resolved = Path(path).resolve() if path is not None else DEFAULT_PARAMS_PATH
    errors: list[str] = []
    stats: dict[str, Any] = {
        "path": str(resolved),
        "sections": [],
        "total": 0,
        "populated": 0,
        "null_count": 0,
        "null_paths": [],
    }

    data = load(resolved, reload=True)

    meta = data.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta: missing top-level 'meta' mapping")
    else:
        for k in REQUIRED_META_KEYS:
            if k not in meta or meta[k] is None or str(meta[k]).strip() == "":
                errors.append(f"meta.{k}: required metadata key missing or empty")

    for section, content in data.items():
        if section == "meta":
            continue
        stats["sections"].append(section)
        _walk_validate(content, section, errors, stats)

    _check_null_todo_comments(resolved, errors)
    return errors, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SARNIÇ S1 (SRN-S1) parameter loader & validator"
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_PARAMS_PATH,
        help="Path to params.yaml (default: spec/params.yaml)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate schema, sources, units, and TODO(#n) tags",
    )
    parser.add_argument(
        "--get",
        metavar="DOT_PATH",
        help="Print the value for a dot-separated parameter path",
    )
    args = parser.parse_args(argv)

    if args.get:
        entry = get_entry(args.get, path=args.file)
        print(f"{args.get} = {entry['value']} {entry['unit']}  (source: {entry['source']})")
        return 0

    if args.check or not args.get:
        errors, stats = validate(path=args.file)
        print(f"File:       {stats['path']}")
        print(f"Sections:   {', '.join(stats['sections'])}")
        print(
            f"Parameters: {stats['total']} total "
            f"({stats['populated']} populated, {stats['null_count']} TBD/null)"
        )
        if errors:
            print(f"\nFAILED with {len(errors)} error(s):", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        print("OK: all parameter entries valid.")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
