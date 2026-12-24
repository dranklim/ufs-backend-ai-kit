#!/usr/bin/env python3
"""Zero-dependency linter for the LLM Wiki firmware knowledge base.

Checks:
1. INDEX.md exists and stays concise (<= 40 lines).
2. All relative Markdown links in INDEX.md and wiki/ resolve to real files.
3. Every .md file under wiki/ is referenced in INDEX.md (or noted as template).
4. Warns if files in wiki/10-architecture/ or wiki/20-nand-cards/ lack source citations
   or Last-Verified metadata.
5. Warns if any file under wiki/ grows unusually large (> 250 lines).

Usage:
    python3 scripts/kb_lint.py docs/agent-kb
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")
CITATION_RE = re.compile(r"\[[^\]]+(?:§|p\.|v\d+|Spec|TRM|Errata|文档)[^\]]*\]|【待人工核对 Spec】")


def check_kb(kb_root: Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    index_path = kb_root / "INDEX.md"
    wiki_dir = kb_root / "wiki"

    if not index_path.is_file():
        errors.append(f"Missing {index_path}")
        return report(errors, warnings)

    if not wiki_dir.is_dir():
        errors.append(f"Missing {wiki_dir}")
        return report(errors, warnings)

    index_text = index_path.read_text(encoding="utf-8")
    index_lines = index_text.splitlines()
    if len(index_lines) > 40:
        warnings.append(f"INDEX.md has {len(index_lines)} lines (recommended <= 40)")

    # Collect all markdown files in wiki/
    wiki_files = sorted(p for p in wiki_dir.rglob("*.md") if p.is_file())
    indexed_targets: set[Path] = set()

    for md_path in [index_path, *wiki_files]:
        text = md_path.read_text(encoding="utf-8")
        lines = text.splitlines()

        # Check links
        for target in LINK_RE.findall(text):
            target = target.strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_path.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"Broken link in {md_path.relative_to(kb_root)} -> {target}")
            elif md_path == index_path:
                indexed_targets.add(resolved)

        # Wiki-specific checks
        if md_path != index_path:
            rel = md_path.relative_to(kb_root)
            if len(lines) > 250:
                warnings.append(f"{rel} has {len(lines)} lines (consider splitting)")
            if "Last-Verified" not in text:
                warnings.append(f"{rel} is missing 'Last-Verified' metadata")
            if rel.parts[:2] in {("wiki", "10-architecture"), ("wiki", "20-nand-cards")}:
                if md_path.name != "glossary-mapping.md" and not CITATION_RE.search(text):
                    warnings.append(f"{rel} has no source citation markers (e.g. [Spec §X.X p.XX])")

    # Check if every wiki file is indexed
    for wf in wiki_files:
        if wf.resolve() not in indexed_targets:
            warnings.append(f"Unindexed wiki file (not linked in INDEX.md): {wf.relative_to(kb_root)}")

    return report(errors, warnings)


def report(errors: list[str], warnings: list[str]) -> int:
    for err in errors:
        print(f"[ERROR] {err}")
    for warn in warnings:
        print(f"[WARN]  {warn}")
    if not errors and not warnings:
        print("[OK] Knowledge base passed all checks.")
    else:
        print(f"\nSummary: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/kb_lint.py <path-to-agent-kb>", file=sys.stderr)
        return 2
    kb_root = Path(sys.argv[1]).resolve()
    if not kb_root.is_dir():
        print(f"[ERROR] Not a directory: {kb_root}", file=sys.stderr)
        return 2
    return check_kb(kb_root)


if __name__ == "__main__":
    raise SystemExit(main())
