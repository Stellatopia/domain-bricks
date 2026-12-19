"""Check file destinations of Markdown links in root and docs. Ignore fragments and URLs."""
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

FENCE = re.compile(r"^\s{0,3}((?:`{3,}|~{3,})).*$")
INLINE = re.compile(r"(?<!\\)\]\(\s*(<[^>]+>|[^\s)]+)")
REFERENCE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]+>|[^\s]+)")
CODE = re.compile(r"(`+).*?\1")


def destinations(page):
    fence = ""
    for number, raw in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
        marker = FENCE.match(raw)
        if marker:
            mark = marker[1]
            if not fence:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence):
                fence = ""
            continue
        if fence:
            continue
        line = CODE.sub("", raw)
        candidates = [match[1] for match in INLINE.finditer(line)]
        reference = REFERENCE.match(line)
        if reference:
            candidates.append(reference[1])
        for candidate in candidates:
            target = candidate.removeprefix("<").removesuffix(">")
            if target.startswith(("#", "/", "://")):
                continue
            parts = urlsplit(target)
            if not parts.scheme and not parts.netloc and parts.path:
                yield number, target, unquote(parts.path)


def main(root):
    pages = sorted(root.glob("*.md")) + sorted((root / "docs").rglob("*.md"))
    broken = 0
    for page in pages:
        for number, target, path in destinations(page):
            if not (page.parent / path).exists():
                print(f"{page.relative_to(root)}:{number}: missing {target}", file=sys.stderr)
                broken += 1
    print(f"Checked {len(pages)} Markdown files, broken links: {broken}")
    return int(broken != 0)


if __name__ == "__main__":
    sys.exit(main(Path.cwd()))
