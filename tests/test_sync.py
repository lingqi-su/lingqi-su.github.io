import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sync


class TestSync(unittest.TestCase):
    def test_normalize_doi(self):
        self.assertEqual(sync.normalize_doi("https://doi.org/10.1000/x.Y"), "10.1000/x.y")
        self.assertEqual(sync.normalize_doi("doi:10.1/A "), "10.1/a")
        self.assertIsNone(sync.normalize_doi(""))

    def test_valid_doi(self):
        self.assertTrue(sync.valid_doi("10.1000/x.y"))
        self.assertFalse(sync.valid_doi("ht tp"))
        self.assertFalse(sync.valid_doi(None))

    def test_false_positives_skipped(self):
        self.assertEqual(sync.classify("10.1111/jfpe.70438", True, True, True, True), "skip")

    def test_high_confidence(self):
        self.assertEqual(sync.classify("10.1/x", True, True, True, True), "high")

    def test_review_when_not_orcid(self):
        self.assertEqual(sync.classify("10.1/x", False, True, True, True), "review")

    def test_review_when_no_crossref_su(self):
        self.assertEqual(sync.classify("10.1/x", True, True, False, True), "review")

    def test_review_when_not_energy(self):
        self.assertEqual(sync.classify("10.1/x", True, True, True, False), "review")

    def test_energy(self):
        self.assertTrue(sync.is_energy("Thermal energy storage in buildings"))
        self.assertFalse(sync.is_energy("Shakespeare sonnets"))

    def test_topics(self):
        self.assertIn("storage", sync.infer_topics("Latent heat storage review"))
        self.assertIn("ai", sync.infer_topics("Deep learning for load forecasting"))
        self.assertEqual(sync.infer_topics("Misc"), [])

    def test_slug(self):
        self.assertEqual(sync.slugify("Latent Heat: Storage?"), "latent-heat-storage")
        self.assertTrue(sync.slugify("!!!"))

    def test_strip_punct(self):
        self.assertEqual(sync.strip_punct("A, B: C!"), sync.strip_punct("a b c"))

    def test_kind(self):
        self.assertEqual(sync.guess_kind({"type": "proceedings-article"}), "conference")
        self.assertEqual(sync.guess_kind({"type": "journal-article"}), "journal")

    def test_parse_date_prefers_online(self):
        cr = {"published-online": {"date-parts": [[2024, 3, 5]]},
              "issued": {"date-parts": [[2023, 1, 1]]}}
        self.assertEqual(sync.parse_date(cr), "2024-03-05")

    def test_parse_year_prefers_print(self):
        cr = {"published-print": {"date-parts": [[2022]]},
              "published-online": {"date-parts": [[2023]]}}
        self.assertEqual(sync.parse_year(cr), "2022-01-01")

    def test_build_doc(self):
        msg = {"title": ["A study"], "DOI": "10.1000/x.y", "type": "journal-article",
               "container-title": ["J Energy"], "volume": "5", "issue": "2", "page": "1-9",
               "author": [{"given": "Lingqi", "family": "Su"}],
               "issued": {"date-parts": [[2023, 7]]}}
        d, err = sync.build_doc(msg)
        self.assertEqual(err, "")
        self.assertEqual((d["year"], d["kind"], d["status"]), (2023, "journal", "published"))
        self.assertEqual(d["authors"], ["Lingqi Su"])
        self.assertEqual((d["volume"], d["issue"], d["pages"]), ("5", "2", "1-9"))
        self.assertEqual(d["permalink"], "/publication/a-study")

    def test_build_doc_rejects_missing(self):
        d, err = sync.build_doc({"DOI": "10.1000/x.y"})
        self.assertIsNone(d)
        self.assertIn("title", err)

    def test_build_doc_rejects_html(self):
        d, err = sync.build_doc({"title": ["<b>x</b>"], "DOI": "10.1000/x.y",
                                 "author": [{"given": "A", "family": "B"}],
                                 "issued": {"date-parts": [[2020]]},
                                 "container-title": ["V"]})
        self.assertIsNone(d)

    def test_lingqi_su_match(self):
        msg = {"author": [{"given": "Lingqi", "family": "Su",
                           "ORCID": "https://orcid.org/" + sync.ORCID}]}
        self.assertTrue(sync.crossref_is_lingqi_su(msg, True))
        msg2 = {"author": [{"given": "Lingqi", "family": "Su"}]}
        self.assertFalse(sync.crossref_is_lingqi_su(msg2, True))
        self.assertTrue(sync.crossref_is_lingqi_su(msg2, False))
        msg3 = {"author": [{"given": "X", "family": "Su"}]}
        self.assertFalse(sync.crossref_is_lingqi_su(msg3, False))

    def test_fm_dump(self):
        out = sync.fm_dump({"title": "T", "doi": "10.1000/x.y", "year": 2020})
        self.assertTrue(out.startswith("---"))
        self.assertIn("title: T", out)

    def test_load_existing(self):
        dois, docs = sync.load_existing()
        self.assertIsInstance(dois, set)
        self.assertIsInstance(docs, list)


if __name__ == "__main__":
    unittest.main()
