#!/usr/bin/env python3
"""Build a tiny static site from the repo's Markdown for GitHub Pages (C13).

Sources, all already written by the library stream:
  README.md          -> index.html
  docs/index.md      -> docs/index.html
  docs/quickstart.md -> docs/quickstart.html

Run: python pages/build.py   (needs the `markdown` package)
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"

PAGES = [
    (ROOT / "README.md", "index.html", "README"),
    (ROOT / "docs/index.md", "docs/index.html", "文档首页"),
    (ROOT / "docs/quickstart.md", "docs/quickstart.html", "快速开始"),
]

TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} - cicd-shared</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ max-width: 52rem; margin: 0 auto; padding: 2rem 1rem;
         font: 16px/1.65 system-ui, sans-serif; }}
  pre {{ overflow-x: auto; padding: .8rem; background: #8881; border-radius: .4rem; }}
  code {{ font-family: ui-monospace, monospace; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #8884; padding: .35rem .6rem; }}
  nav a {{ margin-right: 1rem; }}
</style>
</head>
<body>
<nav><a href="/">README</a><a href="/docs/">文档首页</a><a href="/docs/quickstart.html">快速开始</a></nav>
<main>{body}</main>
</body>
</html>
"""


def render(source: Path, title: str) -> str:
    text = source.read_text(encoding="utf-8")
    text = re.sub(r"\]\(([^)]+?)\.md(#[^)]*)?\)", r"](\1.html\2)", text)
    body = markdown.markdown(text, extensions=["fenced_code", "tables", "toc"])
    return TEMPLATE.format(title=title, body=body)


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    for source, target, title in PAGES:
        dest = OUT / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render(source, title), encoding="utf-8")
        print(f"{source.relative_to(ROOT)} -> {dest.relative_to(ROOT)}")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    main()
