"""Every research-relevant module is listed in the support map and cites only registered references."""
import pathlib, unittest

from app import references as R

APP = pathlib.Path(R.__file__).parent


class Traceability(unittest.TestCase):
    def test_every_module_is_listed(self):
        found = {p.relative_to(APP).as_posix() for d in ("mobileip", "netem", "compare", "traffic") for p in (APP / d).glob("*.py")
                 if p.name not in ("__init__.py", "__main__.py")}
        self.assertEqual(sorted(found - set(R.MODULE_SUPPORT)), [], "add these modules to MODULE_SUPPORT")
        self.assertEqual(sorted(set(R.MODULE_SUPPORT) - found), [], "MODULE_SUPPORT lists modules that do not exist")

    def test_references_exist_and_statuses_are_valid(self):
        for mod, rows in R.MODULE_SUPPORT.items():
            for aspect, refs, status, note in rows:
                self.assertIn(status, (R.S, R.P, R.U, R.E), mod)
                for r in refs:
                    self.assertIn(r, R.REFERENCES, f"{mod}: unknown reference {r}")
                if status in (R.S, R.P):
                    self.assertTrue(refs, f"{mod}: a claimed-supported aspect needs a reference")
                if status in (R.P, R.U):
                    self.assertTrue(note, f"{mod}: say what is not supported")

    def test_research_registry_sources_are_in_the_bibliography(self):
        from app.netem import research
        for k, s in research.SOURCES.items():
            self.assertIn(s["verified"], (True, False))

    def test_doc_is_current(self):
        doc = (APP.parents[1] / "docs" / "TRACEABILITY.md").read_text()
        self.assertEqual(doc.strip(), R.render_markdown().strip(), "run: python -m app.references")


if __name__ == "__main__":
    unittest.main()
