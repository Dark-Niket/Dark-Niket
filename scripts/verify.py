"""Verify README integrity, zero-text policy, SVG validity, tokens and Python syntax."""
from __future__ import annotations

import json
import py_compile
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_design  # noqa: E402
from design_tokens import ROOT  # noqa: E402

README = ROOT / "README.md"
STATE = ROOT / "bench" / "state.json"
MARKERS = ("BENCH", "CAPTURE", "REPOS", "LANGS")
errors: list[str] = []


def check_markers(doc: str) -> None:
    for tag in MARKERS:
        start, end = f"<!-- {tag}:START -->", f"<!-- {tag}:END -->"
        if doc.count(start) != 1 or doc.count(end) != 1 or doc.index(start) > doc.index(end):
            errors.append(f"README markers for {tag} missing, duplicated or out of order")


def check_zero_text(doc: str) -> None:
    stripped = re.sub(r"<!--.*?-->", "", doc, flags=re.S)
    stripped = re.sub(r"<[^>]+>", "", stripped, flags=re.S)
    if stripped.strip():
        sample = stripped.strip()[:120].replace("\n", " ")
        errors.append(f"README must contain no plain text, found: {sample!r}")


def check_links(doc: str) -> None:
    for src in re.findall(r'(?:src="|href=")(assets/[^"?#]+)', doc):
        if not (ROOT / src).exists():
            errors.append(f"Missing asset referenced in README: {src}")
    for link in re.findall(r'href="(?!https?://|#|mailto:|assets/)([^"]+)"', doc):
        if not (ROOT / link).exists():
            errors.append(f"Missing local link target: {link}")


def check_svgs() -> None:
    for path in sorted((ROOT / "assets").glob("*.svg")):
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            errors.append(f"Malformed SVG {path.relative_to(ROOT)}: {exc}")
            continue
        if not path.name.startswith("bench-trace"):
            if root.get("role") != "img":
                errors.append(f"Missing role=img in {path.name}")
            if root.find("{http://www.w3.org/2000/svg}title") is None:
                errors.append(f"Missing <title> in {path.name}")
            if root.find("{http://www.w3.org/2000/svg}desc") is None:
                errors.append(f"Missing <desc> in {path.name}")
        text = path.read_text(encoding="utf-8")
        if any(tok in text for tok in ("primitive.", "semantic.", "component.")):
            errors.append(f"Unresolved token path in {path.name}")


def check_state() -> None:
    if not STATE.exists():
        errors.append("Missing bench/state.json")
        return
    try:
        json.loads(STATE.read_text(encoding="utf-8"))
    except ValueError as exc:
        errors.append(f"Invalid JSON in bench/state.json: {exc}")


def check_python() -> None:
    for path in sorted((ROOT / "scripts").glob("*.py")):
        py_compile.compile(str(path), doraise=True)


def main() -> None:
    doc = README.read_text(encoding="utf-8")
    check_markers(doc)
    check_zero_text(doc)
    check_links(doc)
    check_svgs()
    check_state()
    check_python()

    build_design.CHECK_ONLY = True
    stale = build_design.main()
    for rel in stale:
        errors.append(f"Design system out of date: {rel}")

    if errors:
        print("Verification failed:")
        for err in errors:
            print("  - " + err)
        raise SystemExit(1)
    print("Verification passed: markers, zero-text policy, links, SVGs, state, Python syntax and design tokens.")


if __name__ == "__main__":
    main()
