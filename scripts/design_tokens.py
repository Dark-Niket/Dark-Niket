"""Shared PhaseLock design-token loader.

`design/tokens.json` is the single source of truth for every generated SVG and
for `design/tokens.css`. Values are resolved to literals before emission so
GitHub's sandboxed <img> SVG renderer needs no CSS-variable support.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKENS_FILE = ROOT / "design" / "tokens.json"
CSS_FILE = ROOT / "design" / "tokens.css"


def load_tokens() -> dict:
    with TOKENS_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def _lookup(tokens: dict, ref: str) -> str:
    """One-hop lookup of a dotted token path (nested or flat dotted key)."""
    parts = ref.split(".")
    node = tokens
    for i, part in enumerate(parts):
        if not isinstance(node, dict):
            raise KeyError(f"Unknown design token: {ref}")
        remaining = ".".join(parts[i:])
        if remaining in node:
            node = node[remaining]
            break
        if part in node:
            node = node[part]
        else:
            raise KeyError(f"Unknown design token: {ref}")
    if isinstance(node, dict):
        raise ValueError(f"Token {ref} is a group, not a value")
    return str(node)


def resolve(tokens: dict, ref: str) -> str:
    """Resolve a dotted token path transitively to a literal value."""
    seen = set()
    value = ref
    paths = _flatten_paths(tokens)
    while value in paths:
        if value in seen:
            raise ValueError(f"Cyclic design token reference at {value}")
        seen.add(value)
        value = _lookup(tokens, value)
    return value


def get(tokens: dict, group: str, key: str) -> str:
    """Return a resolved component/semantic/primitive value."""
    raw = tokens[group][key]
    return resolve(tokens, raw) if isinstance(raw, str) and "." in raw and raw in _flatten_paths(tokens) else str(raw)


_FLAATTEN_CACHE: dict[int, set[str]] = {}


def _flatten_paths(tokens: dict) -> set[str]:
    key = id(tokens)
    if key not in _FLAATTEN_CACHE:
        paths: set[str] = set()

        def walk(node, prefix=""):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, f"{prefix}.{k}" if prefix else k)
            else:
                paths.add(prefix)

        walk(tokens)
        _FLAATTEN_CACHE[key] = paths
    return _FLAATTEN_CACHE[key]


def css_variables(tokens: dict) -> str:
    """Flatten three token layers into CSS custom properties."""
    lines = ["/* Generated from design/tokens.json by scripts/build_design.py — do not hand-edit. */", ":root {"]
    for layer in ("primitive", "semantic", "component"):
        lines.append(f"  /* {layer} */")
        for path, value in _walk_leaves(tokens[layer]):
            css_name = "--" + "-".join(path.lower().replace(".", "-").replace("_", "-").split())
            resolved = resolve(tokens, value) if value in _flatten_paths(tokens) else str(value)
            lines.append(f"  {css_name}: {resolved};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _walk_leaves(node, prefix=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk_leaves(v, f"{prefix}-{k}" if prefix else k)
    else:
        yield prefix, node


def write_css(tokens: dict) -> None:
    CSS_FILE.write_text(css_variables(tokens), encoding="utf-8")


def svg_style(tokens: dict, rules: str) -> str:
    """Build an SVG <style> block with resolved component tokens in scope."""
    comp = tokens["component"]
    decls = []
    for group, values in comp.items():
        for key, value in values.items():
            path = f"{group}.{key}"
            resolved = resolve(tokens, value) if value in _flatten_paths(tokens) else str(value)
            decls.append(f"--{group.replace('_', '-')}-{key.replace('.', '-')}:{resolved}")
    return f"<style>:root{{{';'.join(decls)}}}text{{font-family:{tokens['primitive']['font']['mono']}}}{rules}</style>"
