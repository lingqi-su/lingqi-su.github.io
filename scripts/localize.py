#!/usr/bin/env python3
"""Generate/verify thin trilingual page wrappers for the Jekyll site.

Chinese (zh) is the default language and lives at the unprefixed root;
English and German live under /en/ and /de/.  Legacy /zh/ aliases are
kept as thin forwarding wrappers so old links keep working.
"""
from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

import yaml

PAGES = {
    "about":       {"key": "home",         "inc": "home.html",  "redir": ["/about/", "/about.html"]},
    "research":    {"key": "research",     "inc": "research.html"},
    "publications":{"key": "publications", "inc": "publications.html"},
    "teaching":    {"key": "teaching",     "inc": "teaching.html"},
    "cv":          {"key": "cv",           "inc": "cv.html",    "redir": ["/resume"]},
}
LANGS = ("zh", "en", "de")          # zh = default (root), en/de prefixed
SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def fm(d: dict) -> str:
    return "---\n" + yaml.safe_dump(d, sort_keys=False, allow_unicode=True) + "---\n"


def original_url(name: str) -> str:
    """Unprefixed canonical URL of a main page."""
    return "/" if name == "about" else f"/{name}/"


def wrapper(lang: str, name: str) -> str:
    p = PAGES[name]
    d = {"layout": "academic", "lang": lang, "key": p["key"]}
    if name == "research":
        d.update(layout=None, sitemap=False)
    if lang == "zh":
        d["permalink"] = original_url(name)
        if name in ("about", "cv"):
            d["redirect_from"] = p["redir"]
    else:
        d["permalink"] = f"/{lang}/" if name == "about" else f"/{lang}/{name}/"
    return fm(d) + "\n{% include " + p["inc"] + " %}\n"


def legacy_page(original: str) -> str:
    """Thin legacy /zh/ alias wrapper pointing at the unprefixed page."""
    return fm({"layout": "legacy-zh", "lang": "zh", "original": original,
               "permalink": "/zh" + original, "sitemap": False})


def research_legacy_page() -> str:
    """Old /zh/research/ contents: forwards via the shared template."""
    return fm({"layout": None, "lang": "zh", "key": "research",
               "sitemap": False, "permalink": "/zh/research/"}) \
        + "\n{% include research.html %}\n"


def paper_page(lang: str, original: str, slug: str) -> str:
    if lang == "zh":
        return legacy_page(original)
    return fm({"layout": "paper", "lang": lang, "key": "paper",
               "original": original,
               "permalink": f"/{lang}/publication/{slug}"})


def pages():
    """(Path relative to repo root, expected content) for all main wrappers."""
    out = []
    for name in PAGES:
        # default-language page at the unprefixed root
        out.append((Path("_pages") / f"{name}.html", wrapper("zh", name)))
        # prefixed en/de wrappers
        for lang in ("en", "de"):
            out.append((Path("_pages") / lang / f"{name}.html", wrapper(lang, name)))
        # legacy /zh/ alias
        if name == "research":
            content = research_legacy_page()
        else:
            content = legacy_page(original_url(name))
        out.append((Path("_pages") / "zh" / f"{name}.html", content))
    return out


def write_if_missing(path: Path, content: str, fix: bool) -> str:
    if path.exists():
        return "skip" if path.read_text(encoding="utf8") == content else "missing"
    if fix:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf8", newline="\n")
        return "created"
    return "missing"


def init(repo: Path, fix: bool) -> bool:
    ok = True
    for rel, content in pages():
        path = repo / rel
        st = write_if_missing(path, content, fix)
        if st == "missing":
            print(f"MISSING {path}")
            ok = False
        elif st == "created":
            print(f"created {path}")
    return ok


def collect(repo: Path):
    out = {}
    pub = repo / "_publications"
    for f in sorted(pub.glob("*.md")):
        try:
            meta = yaml.safe_load(f.read_text(encoding="utf8").split("---", 2)[1]) or {}
        except Exception:
            print(f"skip bad frontmatter {f}")
            continue
        slug = str(meta.get("slug", f.stem))
        if not SLUG_RE.match(slug):
            print(f"skip bad slug {slug!r}")
            continue
        out[slug] = str(meta.get("permalink", f"/publication/{slug}"))
    return out


def write_paper_pages(original: str, root: Path) -> list[Path]:
    """Create missing en/de and legacy-zh paper wrappers for a paper at `original`."""
    slug = original.rstrip("/").split("/")[-1]
    if not SLUG_RE.match(slug):
        raise ValueError(f"bad slug: {slug!r}")
    made = []
    for lang in LANGS:
        path = root / "_pages" / lang / "publication" / f"{slug}.html"
        st = write_if_missing(path, paper_page(lang, original, slug), True)
        if st == "created":
            print(f"created {path}")
            made.append(path)
    return made


def paper_scan(repo: Path, fix: bool, single: str | None) -> bool:
    if single:
        slug = single.rstrip("/").split("/")[-1]
        if not SLUG_RE.match(slug):
            print(f"bad slug {slug!r}")
            return False
        papers = {slug: single}
    else:
        papers = collect(repo)
    ok = True
    for slug, original in papers.items():
        for lang in LANGS:
            path = repo / "_pages" / lang / "publication" / f"{slug}.html"
            want = paper_page(lang, original, slug)
            if not path.exists():
                if fix:
                    write_if_missing(path, want, True)
                    print(f"created {path}")
                else:
                    print(f"MISSING {path}")
                    ok = False
            elif path.read_text(encoding="utf8") != want:
                if fix:
                    print(f"custom/differs, kept: {path}")
                else:
                    print(f"DIFFERS (kept): {path}")
                    ok = False
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--init", action="store_true", help="create missing page wrappers")
    ap.add_argument("--check", action="store_true", help="verify only, no writes")
    ap.add_argument("--paper", help="process single paper URL, e.g. /publication/2026a")
    ap.add_argument("--root", default=".", help="repo root")
    a = ap.parse_args()
    repo = Path(a.root).resolve()
    if not repo.is_dir():
        print("bad root")
        return 2
    fix = not a.check
    ok1 = init(repo, fix) if a.init else init(repo, False)
    ok2 = paper_scan(repo, fix, a.paper)
    if a.check:
        print("OK" if ok1 and ok2 else "FAIL")
    return 0 if (ok1 and ok2) else 1


if __name__ == "__main__":
    sys.exit(main())
