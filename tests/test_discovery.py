"""Acceptance checks for the full discovery-to-Markdown path, without network writes."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sync


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "_publications"
        self.folder.mkdir()
        self.doi = "10.1234/tes.7"
        self.record = {
            "title": ["Thermal storage in district energy systems"],
            "type": "journal-article",
            "author": [{"family": "Su", "given": "Lingqi", "ORCID": sync.ORCID}],
            "container-title": ["Sample journal"],
            "DOI": self.doi,
            "published-online": {"date-parts": [[2024, 11, 8]]},
            "published-print": {"date-parts": [[2025, 1]]},
        }
        for mock in (patch.object(sync, "PUBDIR", self.folder),
                     patch.object(sync, "http_get", side_effect=self.fixture)):
            mock.start()
            self.addCleanup(mock.stop)

    def fixture(self, url, params=None):
        if "pub.orcid.org" in url:
            ext = [{"external-id-type": "issn", "external-id-value": "0000-0000"},
                   {"external-id-type": "doi", "external-id-value": self.doi.upper()}]
            return {"group": [{"work-summary": [{"external-ids": {"external-id": ext}}]}]}
        if "openalex.org" in url:
            return {"results": [{"doi": "https://doi.org/" + self.doi},
                                {"doi": "10.1111/jfpe.70438"}]}
        self.assertEqual(url, "https://api.crossref.org/works/" + self.doi)
        return {"message": self.record}

    def test_repeat_apply_is_idempotent(self):
        self.assertEqual(sync.main([]), 0)
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertEqual(sync.main(["--apply"]), 0)
        path, = self.folder.glob("*.md")
        original = path.read_text(encoding="utf-8")
        paper = yaml.safe_load(original.split("---")[1])
        self.assertEqual(paper["year"], 2025)
        self.assertEqual(str(paper["date"]), "2024-11-08")
        self.assertEqual(paper["doi"], self.doi)
        for lang in ("en", "de", "zh"):
            entry = self.folder.parent / "_pages" / lang / "publication" / (path.stem + ".html")
            meta = yaml.safe_load(entry.read_text(encoding="utf-8").split("---")[1])
            self.assertEqual(meta["original"], paper["permalink"])
            self.assertEqual(meta["permalink"], "/" + lang + paper["permalink"])
            self.assertEqual(meta["layout"], "legacy-zh" if lang == "zh" else "paper")
        self.assertEqual(sync.main(["--apply"]), 0)
        self.assertEqual(path.read_text(encoding="utf-8"), original)
        self.assertEqual(len(list(self.folder.iterdir())), 1)

    def test_wrong_author_id(self):
        self.record["author"][0]["ORCID"] += "1"
        self.assertEqual(sync.discover()[0][0]["state"], "review")

    def test_accepted_title_match(self):
        (self.folder / "accepted.md").write_text(
            "---\ntitle: Thermal storage in district-energy systems\nstatus: accepted\n---\n",
            encoding="utf-8")
        self.assertEqual(sync.discover()[0][0]["state"], "review")

    def test_rejected_markup(self):
        self.record["title"] = ["Thermal storage {{ site.title }}"]
        self.assertEqual(sync.discover()[0][0]["state"], "review")

    def test_doi_mismatch(self):
        self.record["DOI"] = "10.1234/tes.8"
        self.assertEqual(sync.discover()[0][0]["state"], "review")

    def test_source_error_does_not_write(self):
        with patch.object(sync, "openalex_dois", side_effect=TimeoutError("test timeout")):
            self.assertEqual(sync.main(["--apply"]), 1)
        self.assertEqual(list(self.folder.iterdir()), [])
