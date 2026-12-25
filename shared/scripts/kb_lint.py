#!/usr/bin/env python3
"""Zero-dependency linter for the LLM Wiki firmware knowledge base (Python 3.6+ compatible).

Checks:
1. INDEX.md exists and stays concise (<= 40 lines).
2. Relative Markdown links (outside code fences/inline code) resolve within kb_root.
3. Every .md file under wiki/ is referenced in INDEX.md.
4. Architecture & NAND constraint cards contain real source citations (ignoring '>' instruction
   blockquotes and unfilled template placeholders) and valid Last-Verified YYYY-MM-DD dates.
5. Warns on unfilled template placeholders (unless --allow-placeholders is passed) and oversized cards.

Usage:
    python3 shared/scripts/kb_lint.py <path-to-agent-kb> [--allow-placeholders]
"""

import argparse
import re
import sys
from pathlib import Path
from typing import List, Set

FENCED_CODE_RE = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
LINK_RE = re.compile(r"\[[^\]]+\]\(\s*(?:<([^>]+)>|([^\s)\"]+))(?:\s+[\"'][^\"']*[\"'])?\s*\)")

DATE_LINE_RE = re.compile(r"Last-Verified`?\s*:\s*`?(\d{4}-\d{2}-\d{2}|YYYY-MM-DD)`?")
PLACEHOLDER_RE = re.compile(
    r"YYYY-MM-DD|<[^>\n]*[\u4e00-\u9fff][^>\n]*>|<(?:N|填写|待填)[^>\n]*>|\[文档简称|\[Spec vX\.X"
)
# Matches real hardware/protocol citations like [Spec v1.2 §4.5 p.112], [TRM §3.2], [ONFI 5.1], [JEDEC UFS 4.0], [Errata v1.0 #E2]
CITATION_RE = re.compile(
    r"\[\s*(?:ONFI|Toggle|JEDEC|UFS|TRM|Errata|Spec|Datasheet|[A-Za-z0-9_-]+\s+v\d+(?:\.\d+)*)"
    r"[^\]]*(?:§|p\.\s*\d+|Note\s*\d+|v\d+|\d+\.\d+|#[A-Za-z0-9_-]+)[^\]]*\]"
    r"|【待人工核对 Spec】",
    re.IGNORECASE,
)


def read_text_safe(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def strip_code(text: str) -> str:
    no_fences = FENCED_CODE_RE.sub("", text)
    return INLINE_CODE_RE.sub("", no_fences)


def strip_instructions_and_placeholders(text: str) -> str:
    out_lines = []  # type: List[str]
    for ln in FENCED_CODE_RE.sub("", text).splitlines():
        s = ln.strip()
        if s.startswith(">") or s.startswith("<!--"):
            continue
        if PLACEHOLDER_RE.search(s):
            continue
        out_lines.append(ln)
    return "\n".join(out_lines)


def is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def check_kb(kb_root: Path, allow_placeholders: bool) -> int:
    errors = []  # type: List[str]
    warnings = []  # type: List[str]

    index_path = kb_root / "INDEX.md"
    wiki_dir = kb_root / "wiki"

    if not index_path.is_file():
        errors.append("Missing %s" % index_path)
        return report(errors, warnings)

    if not wiki_dir.is_dir():
        errors.append("Missing %s" % wiki_dir)
        return report(errors, warnings)

    index_text = read_text_safe(index_path)
    index_lines = index_text.splitlines()
    if len(index_lines) > 40:
        warnings.append("INDEX.md has %d lines (recommended <= 40)" % len(index_lines))

    wiki_files = sorted(p for p in wiki_dir.rglob("*.md") if p.is_file())
    indexed_targets = set()  # type: Set[Path]

    for md_path in [index_path] + wiki_files:
        raw_text = read_text_safe(md_path)
        clean_for_links = strip_code(raw_text)
        lines = raw_text.splitlines()
        rel = md_path.relative_to(kb_root)

        # 1. Link resolution check (ignoring code blocks/inline code)
        for m in LINK_RE.finditer(clean_for_links):
            target = (m.group(1) or m.group(2) or "").strip()
            target = target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_path.parent / target).resolve()
            if not is_within(resolved, kb_root):
                errors.append("Link escapes kb_root in %s -> %s" % (rel, target))
            elif not resolved.exists():
                errors.append("Broken link in %s -> %s" % (rel, target))
            elif md_path == index_path:
                indexed_targets.add(resolved)

        if md_path == index_path:
            continue

        # 2. Size check
        if len(lines) > 250:
            warnings.append("%s has %d lines (consider splitting <= 250)" % (rel, len(lines)))

        # 3. Last-Verified date check
        dm = DATE_LINE_RE.search(raw_text)
        if not dm:
            warnings.append("%s is missing 'Last-Verified: YYYY-MM-DD' metadata" % rel)
        elif dm.group(1) == "YYYY-MM-DD" and not allow_placeholders:
            warnings.append("%s still has placeholder 'Last-Verified: YYYY-MM-DD'" % rel)

        # 4. Unfilled placeholder warning in production mode
        is_template_file = "template" in md_path.name.lower()
        if not allow_placeholders and not is_template_file and PLACEHOLDER_RE.search(clean_for_links):
            warnings.append("%s still contains unfilled '<...>' template placeholders" % rel)

        # 5. Citation check on non-blockquote, non-placeholder body content
        if len(rel.parts) >= 2 and rel.parts[0] == "wiki" and rel.parts[1] != "30-verification":
            if md_path.name not in ("glossary-mapping.md", "00-platform-invariants.md") and not is_template_file:
                substantive = strip_instructions_and_placeholders(raw_text)
                has_rules = any(ln.strip().startswith(("-", "*")) for ln in substantive.splitlines())
                if has_rules and not CITATION_RE.search(substantive):
                    warnings.append(
                        "%s has substantive rules without source citations (e.g. [Spec v1.2 §4.5 p.112])"
                        % rel
                    )

    for wf in wiki_files:
        if wf.resolve() not in indexed_targets:
            warnings.append("Unindexed wiki file (not linked in INDEX.md): %s" % wf.relative_to(kb_root))

    return report(errors, warnings)


def report(errors: List[str], warnings: List[str]) -> int:
    for err in errors:
        print("[ERROR] %s" % err)
    for warn in warnings:
        print("[WARN]  %s" % warn)
    if not errors and not warnings:
        print("[OK] Knowledge base passed all checks.")
    else:
        print("\nSummary: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint an LLM Wiki firmware knowledge base.")
    parser.add_argument("kb_root", help="Path to agent-kb directory containing INDEX.md and wiki/")
    parser.add_argument(
        "--allow-placeholders",
        action="store_true",
        help="Suppress warnings for unfilled YYYY-MM-DD / <...> placeholders (for blank kb-template)",
    )
    args = parser.parse_args()

    kb_root = Path(args.kb_root).resolve()
    if not kb_root.is_dir():
        print("[ERROR] Not a directory: %s" % kb_root, file=sys.stderr)
        return 2
    return check_kb(kb_root, args.allow_placeholders)


if __name__ == "__main__":
    raise SystemExit(main())
