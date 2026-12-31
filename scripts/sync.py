#!/usr/bin/env python3
"""Weekly discovery of new publications for Lingqi Su (ORCID 0000-0002-4879-5258)."""
import argparse, datetime, re, sys
from pathlib import Path
import yaml, requests
from localize import write_paper_pages

ORCID = "0000-0002-4879-5258"
OPENALEX = "A5078685671"
FALSE_POSITIVES = {"10.1111/jfpe.70438", "10.13386/j.issn1002-0306.2025020203",
                   "10.1002/adsu.201870001"}
PUBDIR = Path(__file__).resolve().parent.parent / "_publications"
TIMEOUT = 20
DOI_RX = re.compile(r"^10\.\d{4,9}/[-a-z0-9._;()/+:]+$", re.I)
HTML_RX = re.compile(r"<[^>]+>")
LIQUID_RX = re.compile(r"\{\{|\{%")
HDRS = {"User-Agent": "lingqi-su-site-sync/1.0 (https://lingqi-su.github.io/)",
        "Accept": "application/json"}
ENERGY = re.compile(r"\b(energ|thermal|heat|cooling|battery|photovolta|solar|fuel|power|"
                    r"building|HVAC|exerg|renewab)", re.I)
TOPIC_RULES = [
    ("storage", re.compile(r"\b(storage|batter|thermal energy|latent heat|phase change)", re.I)),
    ("ai", re.compile(r"\b(machine learning|deep learning|neural|artificial intelligence|"
                      r"\bAI\b|data-driven|reinforcement)", re.I)),
    ("district", re.compile(r"\b(district heating|district cooling|district|network)", re.I)),
    ("windows", re.compile(r"\b(window|glazing|facade|fenestration)", re.I)),
]


def clean(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()


def normalize_doi(doi):
    d = (doi or "").strip().lower()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)\s*", "", d)
    return d or None


def valid_doi(doi):
    return bool(doi and DOI_RX.match(doi))


def http_get(url, params=None):
    r = requests.get(url, params=params, headers=HDRS, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def load_existing():
    dois, docs = set(), []
    if not PUBDIR.is_dir():
        return dois, docs
    for p in sorted(PUBDIR.glob("*.md")):
        try:
            text = p.read_text(encoding="utf-8")
        except OSError:
            continue
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
        if not m:
            continue
        try:
            fm = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError:
            continue
        if isinstance(fm, dict):
            docs.append((p, fm))
            d = normalize_doi(fm.get("doi") or "")
            if d:
                dois.add(d)
    return dois, docs


def strip_punct(t):
    return "".join(c for c in (t or "").casefold() if c.isalnum())


def infer_topics(title, abstract=""):
    text = title + " " + (abstract or "")
    return [t for t, rx in TOPIC_RULES if rx.search(text)]


def is_energy(text):
    return bool(ENERGY.search(text or ""))


def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")
    return s[:60].rstrip("-") or "untitled"


def guess_kind(cr):
    t = (cr.get("type") or "").lower()
    return "conference" if "proceeding" in t or "conference" in t else "journal"


def dp(cr, key):
    for parts in (cr.get(key) or {}).get("date-parts", []) or []:
        if parts and isinstance(parts[0], int):
            y, m, d = parts[0], (parts[1:2] or [1])[0], (parts[2:3] or [1])[0]
            try:
                return datetime.date(y, m, d).isoformat()
            except ValueError:
                return None
    return None


def parse_date(cr):
    return dp(cr, "published-online") or dp(cr, "published-print") or dp(cr, "issued")


def parse_year(cr):
    return dp(cr, "published-print") or dp(cr, "published-online") or dp(cr, "issued")


def crossref(doi):
    return http_get("https://api.crossref.org/works/" + doi)


def crossref_is_lingqi_su(msg, need_orcid):
    for a in msg.get("author", []) or []:
        if (a.get("given") or "").strip() == "Lingqi" and (a.get("family") or "").strip() == "Su":
            if not need_orcid:
                return True
            o = str(a.get("ORCID") or "")
            if o in {ORCID, "http://orcid.org/" + ORCID, "https://orcid.org/" + ORCID}:
                return True
    return False


def orcid_dois():
    out = set()
    data = http_get("https://pub.orcid.org/v3.0/%s/works" % ORCID)
    for g in data.get("group") or []:
        for s in g.get("work-summary") or []:
            for e in (s.get("external-ids", {}) or {}).get("external-id") or []:
                if (e.get("external-id-type") or "") == "doi" and e.get("external-id-value"):
                    d = normalize_doi(e["external-id-value"])
                    if d:
                        out.add(d)
    return out


def openalex_dois():
    out, cursor = set(), "*"
    while cursor:
        data = http_get("https://api.openalex.org/works",
                        {"filter": "author.id:%s" % OPENALEX, "per-page": 200, "cursor": cursor})
        results = data.get("results", []) or []
        for w in results:
            d = normalize_doi(w.get("doi") or "")
            if d:
                out.add(d)
        if len(results) < 200:
            break
        cursor = (data.get("meta") or {}).get("next_cursor")
    return out


def build_doc(msg):
    title = clean((msg.get("title") or [""])[0])
    date = parse_date(msg)
    year = (parse_year(msg) or date or "")[:4]
    year = int(year) if year.isdigit() else None
    venue = clean((msg.get("container-title") or [""])[0]) or clean(msg.get("publisher"))
    authors = [clean("%s %s" % (a.get("given") or "", a.get("family") or ""))
               for a in msg.get("author", []) or []]
    doi = normalize_doi(msg.get("DOI"))
    errs = []
    if not title:
        errs.append("missing title")
    if not authors or not all(authors):
        errs.append("missing authors")
    if not date or not year:
        errs.append("missing date")
    if not venue:
        errs.append("missing venue")
    if not valid_doi(doi):
        errs.append("invalid/missing DOI")
    for v in [title, venue] + authors:
        if HTML_RX.search(v) or LIQUID_RX.search(v):
            errs.append("HTML/Liquid in data")
            break
    if errs:
        return None, "; ".join(errs)
    s = slugify(title)
    doc = {"title": title, "authors": authors, "date": date, "year": year, "venue": venue,
           "kind": guess_kind(msg), "topics": infer_topics(title, msg.get("abstract") or ""),
           "doi": doi, "status": "published", "permalink": "/publication/" + s}
    for k, v in (("volume", msg.get("volume")), ("issue", msg.get("issue")),
                 ("pages", msg.get("page") or msg.get("article-number"))):
        if v and not (HTML_RX.search(str(v)) or LIQUID_RX.search(str(v))):
            doc[k] = clean(v)
    return doc, ""


def fm_dump(doc):
    return "---\n" + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True) + "---\n"


def classify(doi, in_orcid, cr_ok, cr_su, energy):
    if doi in FALSE_POSITIVES:
        return "skip"
    return "high" if in_orcid and cr_ok and cr_su and energy else "review"


def discover():
    findings, errors = [], []
    try:
        odois = orcid_dois()
    except Exception as e:
        odois = set()
        errors.append("ORCID failed: %s" % e)
    try:
        adois = openalex_dois()
    except Exception as e:
        adois = set()
        errors.append("OpenAlex failed: %s" % e)
    existing, docs = load_existing()
    titles = {strip_punct(fm.get("title")) for _, fm in docs}
    counts = {"orcid": len(odois), "openalex": len(adois), "crossref": 0}
    for doi in sorted(set(odois) | set(adois)):
        if doi in existing or doi in FALSE_POSITIVES or not valid_doi(doi):
            continue
        cr_ok = cr_su = energy = False
        msg, note, doc = {}, "", None
        try:
            msg = crossref(doi).get("message", {})
            cr_ok = normalize_doi(msg.get("DOI")) == doi
            if cr_ok:
                counts["crossref"] += 1
                cr_su = crossref_is_lingqi_su(msg, need_orcid=True)
                energy = is_energy(" ".join(msg.get("title", [])) + " " +
                                   " ".join(msg.get("subject", [])))
            else:
                note = "Crossref DOI identity mismatch"
        except Exception as e:
            note = "Crossref failed: %s" % e
            errors.append(note + " [%s]" % doi)
        state = classify(doi, doi in odois, cr_ok, cr_su, energy)
        if cr_ok:
            doc, err = build_doc(msg)
            if err:
                state, note, doc = "review", err or note, None
            elif strip_punct(doc["title"]) in titles:
                state = "review"
                note = "possible title match to existing accepted paper"
            elif msg.get("type") not in ("journal-article", "proceedings-article") or not doc["topics"]:
                state, note = "review", "check publication type or topic"
            elif doc["date"] > datetime.date.today().isoformat():
                state, note = "review", "check future publication date"
            elif (PUBDIR / (slugify(doc["title"]) + ".md")).exists():
                state, note = "review", "filename already in use"
            elif state == "high":
                titles.add(strip_punct(doc["title"]))
        if state == "review" and not note:
            note = "not strict-confidence; verify manually"
        findings.append({"doi": doi, "state": state, "doc": doc, "note": note})
    return findings, errors, counts


def main(argv=None):
    ap = argparse.ArgumentParser(description="Weekly publication discovery")
    ap.add_argument("--apply", action="store_true", help="write high-confidence docs")
    args = ap.parse_args(argv)
    findings, errors, counts = discover()
    for f in findings:
        title = (f["doc"] or {}).get("title", "")
        print("[%6s] %s %s %s" % (f["state"], f["doi"], title, f["note"]))
    print("sources: orcid=%d openalex=%d crossref=%d" %
          (counts["orcid"], counts["openalex"], counts["crossref"]))
    if errors:
        print("\n".join(errors), file=sys.stderr)
    if args.apply and not errors:
        for f in findings:
            if f["state"] == "high" and f["doc"]:
                PUBDIR.mkdir(parents=True, exist_ok=True)
                p = PUBDIR / (slugify(f["doc"]["title"]) + ".md")
                if p.exists():
                    continue
                p.write_text(fm_dump(f["doc"]), encoding="utf-8")
                write_paper_pages(f["doc"]["permalink"], PUBDIR.parent)
                print("wrote %s" % p)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
