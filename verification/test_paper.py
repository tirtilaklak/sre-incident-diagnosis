"""Offline checks for the identity and completeness of both manuscripts."""
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from paper import EDITIONS, build, pages

ROOT = Path(__file__).resolve().parents[1]


class EditionChecks(unittest.TestCase):
    def test_each_edition_has_all_inputs_and_a_specific_citation(self):
        for edition, item in EDITIONS.items():
            with self.subTest(edition=edition):
                directory = ROOT / item.directory
                main = (directory / "paper.tex").read_text()
                expected = {s + ".tex" for s in re.findall(r"\\input\{([^}]+)\}", main)}
                self.assertEqual({p.name for p in directory.glob("*.tex")}, expected | {"paper.tex"})
                bib = (directory / "citation.bib").read_text()
                doi = "10.5281/zenodo." + item.record
                self.assertIn(f"version = {{{edition}}}", bib)
                self.assertIn(f"doi = {{{doi}}}", bib)
                self.assertIn(f"url = {{https://doi.org/{doi}}}", bib)

    def test_preferred_citation_points_to_the_revised_paper(self):
        current = EDITIONS["1.1"]
        software, citation = (ROOT / "CITATION.cff").read_text().split("preferred-citation:")
        self.assertIn('version: "0.3.1"', software)
        self.assertIn('version: "1.1"', citation)
        self.assertIn(f'doi: "10.5281/zenodo.{current.record}"', citation)
        self.assertIn(f'url: "https://doi.org/10.5281/zenodo.{current.record}"', citation)
        title = (ROOT / current.directory / "paper.tex").read_text()
        self.assertIn(f"https://doi.org/10.5281/zenodo.{current.record}", title)
        self.assertNotIn("for review", title)

    def test_wrong_reference_fails_before_typesetting(self):
        with self.assertRaisesRegex(ValueError, "Unexpected reference paper for v1.1"):
            build(ROOT, set(), ROOT / "README.md", edition="1.1")

    def test_truncated_revision_fails_before_rendering(self):
        with patch("paper.subprocess.check_output", return_value=b"Pages: 10\n") as process:
            with self.assertRaisesRegex(ValueError, "Expected 12 pages"):
                list(pages(Path("paper.pdf"), EDITIONS["1.1"].page_count))
            process.assert_called_once()
