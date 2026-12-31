#!/usr/bin/env python3
"""Static sanity checks for the built Jekyll site (_site).

Standard-library only. Checks include:
  * broken internal (site-relative) links, including extensionless URLs
    such as /research/ or /publication/2024a which map to .html files
  * missing named anchors (fragments) in link targets
  * presence of the required top-level pages
  * no CV / curriculum-vitae PDF anywhere in the build or in links
  * optional --external probing of absolute http(s) URLs (report only)

Exit status is 1 when blocking issues are found; external problems are
reported as warnings and never change the exit status.
"""

from __future__ import annotations

import argparse
import posixpath
import re
import socket
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

USER_AGENT = "Mozilla/5.0 (compatible; site-maintenance-check/1.0)"

SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")

# Site-relative paths (with trailing slash) that must exist after a build.
REQUIRED_PAGES = ("", "research/", "publications/", "teaching/", "cv/")


class PageParser(HTMLParser):
    """Collect link targets (href/src) and fragment identifiers."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []  # list of (url, line number)
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        for name, value in attrs:
            if value is None:
                continue
            value = value.strip()
            if not value:
                continue
            if name in ("href", "src"):
                self.links.append((value, line))
            elif name in ("id", "name"):
                self.ids.add(value)


class SiteChecker:
    def __init__(self, site_dir, timeout=10.0):
        self.root = Path(site_dir).resolve()
        self.timeout = timeout
        self._cache = {}
        self.issues = []
        self.warnings = []
        self.external_urls = set()

    # -- helpers ----------------------------------------------------------

    def rel(self, path):
        return Path(path).resolve().relative_to(self.root).as_posix()

    def parse(self, path):
        key = self.rel(path)
        if key not in self._cache:
            parser = PageParser()
            try:
                parser.feed(
                    Path(path).read_text(encoding="utf-8", errors="replace")
                )
                parser.close()
            except OSError:
                parser.links = []
                parser.ids = set()
            self._cache[key] = parser
        return self._cache[key]

    @staticmethod
    def split_target(url):
        """Strip fragment and query; return (clean_url, fragment)."""
        fragment = ""
        if "#" in url:
            url, fragment = url.split("#", 1)
        if "?" in url:
            url = url.split("?", 1)[0]
        return url, fragment

    @staticmethod
    def is_external(url):
        return url.startswith("//") or bool(SCHEME_RE.match(url))

    @staticmethod
    def resolve_target(page_rel, clean):
        """Resolve a clean URL against a page.

        Returns (candidate_file_paths, display_path). Candidate paths are
        site-relative (no leading slash). Extensionless targets try both
        ``<path>.html`` and ``<path>/index.html``.
        """
        if clean.startswith("/"):
            target = clean[1:]
        else:
            base = posixpath.dirname(page_rel) or "."
            target = posixpath.join(base, clean)
        trailing = target.endswith("/") or target == ""
        norm = posixpath.normpath(target)
        if norm in (".", "/", "..", ""):
            norm = ""
        if trailing:
            candidates = [norm + "/index.html"]
        else:
            stem, ext = posixpath.splitext(norm)
            if ext:
                candidates = [norm]
            else:
                candidates = [norm + ".html", norm + "/index.html"]
        candidates = [c.lstrip("/") for c in candidates]
        return candidates, norm

    # -- checks -----------------------------------------------------------

    def check(self, do_external=False):
        html_files = sorted(
            p for p in self.root.rglob("*") if p.is_file() and p.suffix == ".html"
        )
        if not html_files:
            self.issues.append("no HTML output found in %s" % self.root)
            return
        for path in html_files:
            self.check_page(path)
        self.check_required_pages()
        self.check_no_cv_pdf()
        if do_external:
            self.check_external_links()

    def check_page(self, path):
        page_rel = self.rel(path)
        page = self.parse(path)
        for url, line in page.links:
            where = "%s:%d" % (page_rel, line)
            if url.startswith("#"):
                fragment = url[1:]
                if not fragment:
                    self.warnings.append("%s: placeholder link href=\"#\"" % where)
                elif fragment not in page.ids:
                    self.issues.append(
                        "%s: missing anchor '#%s' in %s" % (where, fragment, page_rel)
                    )
                continue
            clean, fragment = self.split_target(url)
            for origin in ("https://lingqi-su.github.io", "http://127.0.0.1:4178", "http://localhost:4000"):
                if clean == origin or clean.startswith(origin + "/"):
                    clean = clean[len(origin):] or "/"
                    break
            if self.is_external(clean):
                if clean.startswith(("http://", "https://")):
                    self.external_urls.add(clean)
                continue
            if clean == "":
                self.warnings.append("%s: empty link target" % where)
                continue
            lower = clean.lower()
            if lower.endswith(".pdf") and ("cv" in lower or "curriculum" in lower):
                self.issues.append("%s: link to CV PDF '%s'" % (where, url))
            candidates, display = self.resolve_target(page_rel, clean)
            target_file = None
            for cand in candidates:
                cand_path = self.root / cand
                if cand_path.is_file():
                    target_file = cand_path
                    break
            if target_file is None:
                self.issues.append(
                    "%s: broken link '%s' (resolved '/%s')"
                    % (where, url, display)
                )
                continue
            if fragment and target_file.suffix == ".html":
                ids = self.parse(target_file).ids
                if fragment not in ids:
                    self.issues.append(
                        "%s: missing anchor '#%s' in '/%s'"
                        % (where, fragment, self.rel(target_file))
                    )

    def check_required_pages(self):
        for required in REQUIRED_PAGES:
            if required:
                expected = required.rstrip("/") + "/index.html"
            else:
                expected = "index.html"
            if not (self.root / expected).is_file():
                self.issues.append(
                    "required page '/%s' missing (expected %s)" % (required, expected)
                )

    def check_no_cv_pdf(self):
        for path in sorted(self.root.rglob("*")):
            if not path.is_file():
                continue
            stem = path.stem.lower()
            if path.suffix.lower() == ".pdf" and (
                "cv" in stem or "curriculum" in stem
            ):
                self.issues.append("CV PDF present in build: %s" % self.rel(path))

    def check_external_links(self):
        for url in sorted(self.external_urls):
            result = self._probe(url)
            if result is not None:
                self.warnings.append("external problem: %s (%s)" % (url, result))

    def _probe(self, url):
        for method in ("HEAD", "GET"):
            try:
                request = urllib.request.Request(
                    url, method=method, headers={"User-Agent": USER_AGENT}
                )
                with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                    status = getattr(resp, "status", None)
                    if status is not None and status >= 400:
                        return "HTTP %d" % status
                    return None
            except urllib.error.HTTPError as exc:
                if method == "HEAD" and exc.code in (403, 405, 501):
                    continue
                return "HTTP %d" % exc.code
            except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
                reason = getattr(exc, "reason", None) or exc
                if method == "HEAD":
                    continue
                return str(reason)
        return "unreachable"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check a built Jekyll site for broken internal links."
    )
    parser.add_argument(
        "--site-dir", default="_site", help="path to the built site (default _site)"
    )
    parser.add_argument(
        "--external",
        action="store_true",
        help="also probe external http(s) links (report only)",
    )
    parser.add_argument(
        "--timeout", type=float, default=10.0, help="timeout for external probes"
    )
    args = parser.parse_args(argv)

    if not Path(args.site_dir).is_dir():
        print("ERROR: site directory not found: %s" % args.site_dir)
        return 1

    checker = SiteChecker(args.site_dir, timeout=args.timeout)
    checker.check(do_external=args.external)

    for warning in checker.warnings:
        print("WARNING: %s" % warning)
    if checker.issues:
        for issue in checker.issues:
            print("ERROR: %s" % issue)
        print(
            "%d issue(s) found in %s" % (len(checker.issues), args.site_dir),
            file=sys.stderr,
        )
        return 1
    print("OK: %s passed all checks" % args.site_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
