import tempfile
import unittest
import zipfile
from pathlib import Path

from diagnostic.checks import run
from diagnostic.config import load_config
from diagnostic.deliver import Engagement, cover_email, deliver, load_engagement
from diagnostic.load import load

HERE = Path(__file__).resolve().parent.parent


class DeliverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sample = HERE / "samples" / "kobo_household_survey.xlsx"
        if not sample.exists():
            import subprocess, sys
            subprocess.run([sys.executable, str(HERE / "samples" / "make_samples.py")], check=True, cwd=HERE)
        cls.result = run(load(sample), load_config(HERE / "configs" / "example-kobo-household.yaml"))

    def test_example_engagement_loads(self):
        e = load_engagement(HERE / "engagements" / "example.yaml")
        self.assertEqual(e.fee, 400)

    def test_unknown_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp, "e.yaml")
            p.write_text("client: X\nprice: 10\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_engagement(p)

    def test_delivery_files(self):
        e = Engagement(client="Test Org", contact_name="Sam Lee", contact_email="sam@example.org", fee=350,
                       invoice_date="2026-12-01")
        with tempfile.TemporaryDirectory() as tmp:
            paths = deliver(self.result, e, tmp, pdf=False)
            for key in ("html", "markdown", "excel", "plan", "email", "invoice", "zip"):
                self.assertTrue(paths[key].exists(), key)
            names = zipfile.ZipFile(paths["zip"]).namelist()
            self.assertIn("issues-log.xlsx", names)
            self.assertNotIn("invoice.html", names)
            self.assertIn("USD 350", paths["invoice"].read_text(encoding="utf-8"))
            self.assertIn("31 December 2026", paths["plan"].read_text(encoding="utf-8"))

    def test_arabic_email(self):
        text = cover_email(self.result, Engagement(client="X", language="ar"))
        self.assertIn("درجة جودة البيانات", text)


if __name__ == "__main__":
    unittest.main()
