#!/usr/bin/env python3
"""Generate diagram HTML sources, export standalone SVGs, and run the checks.

Usage (from the repository root):
    python3 docs/design/diagrams/src/build.py [--skill DIR] [--preview DIR] [slug ...]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import specs  # noqa: E402
from ddkit import page  # noqa: E402

OUT = HERE.parent
DOCS = OUT.parent
MARKDOWN = [DOCS / "Template2_Design.md", *sorted((DOCS / "sections").glob("*.md"))]


def inline_svg(slug: str) -> str:
    """SVG source that survives inside Markdown: no XML prolog, no blank or indented lines."""
    svg = (OUT / f"{slug}.svg").read_text(encoding="utf-8")
    svg = re.sub(r"^<\?xml[^>]*>\s*", "", svg)
    lines = [line.strip() for line in svg.splitlines() if line.strip()]
    vb = re.search(r'viewBox="[\d.-]+ [\d.-]+ ([\d.]+)', lines[0])
    width = vb[1] if vb else "960"
    lines[0] = lines[0].replace("<svg ", f'<svg width="{width}" style="max-width:100%;height:auto" ', 1)
    return "\n".join(lines)


def embed_markdown(slugs: list[str]) -> None:
    """Replace image links or earlier inline copies of each diagram with its current SVG source."""
    for md in MARKDOWN:
        text = md.read_text(encoding="utf-8")
        before = text
        for slug in slugs:
            svg = inline_svg(slug)
            image = re.compile(r"^!\[([^\]]*)\]\((?:\.\./)?diagrams/" + re.escape(slug) + r"\.svg\)[^\S\n]*$", re.M)
            text = image.sub(lambda m: f"{svg}\n\n*{m[1]}*", text)
            block = re.compile(r'^<svg [^\n]*data-diagram="' + re.escape(slug) + r'"[^\n]*\n.*?^</svg>[^\S\n]*$', re.M | re.S)
            text = block.sub(lambda m: svg, text)
        if text != before:
            md.write_text(text, encoding="utf-8")
            print(f"   embedded SVG source into {md.relative_to(DOCS)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--skill", default=str(Path.home() / ".claude/skills/diagram-design"))
    ap.add_argument("--preview", help="write PNG previews into this scratch folder")
    args = ap.parse_args()
    skill = Path(args.skill)
    failed = False
    built: list[str] = []
    for make in specs.ALL:
        d = make()
        if args.slugs and d.slug not in args.slugs:
            continue
        built.append(d.slug)
        src = HERE / f"{d.slug}.html"
        src.write_text(page(d), encoding="utf-8")
        problems = d.check()
        print(f"== {d.slug}: {len(problems)} kit warnings")
        for p in problems:
            print("   -", p)
        failed |= bool(problems)
        (OUT / f"{d.slug}.json").write_text(json.dumps({"title": d.title, "relations": d.relations()}, ensure_ascii=False, indent=1), encoding="utf-8")
        svg = OUT / f"{d.slug}.svg"
        for cmd in (["export_svg.py", "--system-fonts", str(src), str(svg)],
                    ["self_check.py", "--offline", str(src)],
                    ["verify_geometry.py", str(src)]):
            r = subprocess.run([sys.executable, str(skill / "scripts" / cmd[0]), *cmd[1:]], capture_output=True, text=True)
            out = (r.stdout + r.stderr).strip()
            if r.returncode:
                failed = True
                print(f"   {cmd[0]} FAILED:\n" + "\n".join("     " + l for l in out.splitlines()[-15:]))
        if args.preview:
            Path(args.preview).mkdir(parents=True, exist_ok=True)
            subprocess.run([sys.executable, str(skill / "scripts/export_png.py"), str(src), str(Path(args.preview) / f"{d.slug}.png"), "1"], capture_output=True)
    embed_markdown(built)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
