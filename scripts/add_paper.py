#!/usr/bin/env python3
"""Manual verified addition: python scripts/add_paper.py DOI [--apply]."""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description="Manually add a verified publication by DOI")
    ap.add_argument("doi")
    ap.add_argument("--apply", action="store_true", help="write the document")
    args = ap.parse_args(argv)
    doi = sync.normalize_doi(args.doi)
    if not sync.valid_doi(doi):
        print("invalid DOI", file=sys.stderr)
        return 2
    if doi in sync.FALSE_POSITIVES:
        print("known false positive; refusing", file=sys.stderr)
        return 2
    existing, docs = sync.load_existing()
    if doi in existing:
        print("already present; no overwrite", file=sys.stderr)
        return 0
    titles = {sync.strip_punct(fm.get("title")) for _, fm in docs}
    try:
        msg = sync.crossref(doi).get("message", {})
    except Exception as e:
        print("Crossref lookup failed: %s" % e, file=sys.stderr)
        return 1
    if sync.normalize_doi(msg.get("DOI")) != doi:
        print("Crossref DOI identity mismatch", file=sys.stderr)
        return 1
    if not sync.crossref_is_lingqi_su(msg, need_orcid=False):
        print("no exact author Lingqi Su on record; refusing", file=sys.stderr)
        return 1
    doc, err = sync.build_doc(msg)
    if not doc:
        print("rejected: %s" % err, file=sys.stderr)
        return 1
    if sync.strip_punct(doc["title"]) in titles:
        print("title already exists; update the original entry in place", file=sys.stderr)
        return 0
    out = sync.fm_dump(doc)
    print(out)
    if args.apply:
        p = sync.PUBDIR / (sync.slugify(doc["title"]) + ".md")
        if p.exists():
            print("refusing to overwrite %s" % p, file=sys.stderr)
            return 2
        sync.PUBDIR.mkdir(parents=True, exist_ok=True)
        p.write_text(out, encoding="utf-8")
        sync.write_paper_pages(doc["permalink"], sync.PUBDIR.parent)
        print("wrote %s" % p)
    else:
        print("dry-run: pass --apply to write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
