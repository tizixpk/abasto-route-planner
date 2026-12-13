"""Browser regression tests for the standalone classroom demo."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from abasto_routes import PlanError, compare, load_scenario

ROOT = Path(__file__).resolve().parents[1]


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 390, "height": 844})
        self.addCleanup(self.page.close)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.goto((ROOT / "docs/index.html").as_uri())

    def check_case(self, capacity=1200, variable=10, fixed=100, extra=0, ab=True, cd=True):
        p = self.page
        for field, value in (
            ("capacity", capacity),
            ("variable", variable),
            ("fixed", fixed),
            ("extra", extra),
        ):
            p.locator("#" + field).fill(str(value))
        p.locator("#allowAB").set_checked(ab)
        p.locator("#allowCD").set_checked(cd)
        p.get_by_role("button", name="Compare scenarios").click()
        data = json.loads((ROOT / "examples/abasto.json").read_text())
        data.update(capacity_kg=capacity, cost_per_km=variable, cost_per_trip=fixed)
        for r in data["routes"]:
            if r["id"] in ("AB", "CD"):
                r["eligible"] = ab if r["id"] == "AB" else cd
                r["extra_cost"] = extra
        try:
            result = compare(data)
        except PlanError:
            self.assertTrue(p.locator("#results").is_hidden())
            self.assertIn("No feasible comparison", p.locator("#error").inner_text())
            return
        self.assertTrue(p.locator("#results").is_visible())
        a, b = result["individual"], result["optimized"]
        self.assertEqual(p.locator("#trips").inner_text(), f"{a['trips']} → {b['trips']}")
        self.assertEqual(
            p.locator("#costSaving").inner_text(),
            "N/A" if not a["cost"] else f"{100 * (a['cost'] - b['cost']) / a['cost']:.2f}%",
        )
        self.assertEqual(
            p.locator("#kmSaving").inner_text(), f"{100 * (a['km'] - b['km']) / a['km']:.2f}%"
        )
        rows = p.locator("#routes tr").all()
        self.assertEqual(len(rows), b["trips"])
        self.assertEqual(
            [row.locator("td").first.inner_text() for row in rows], [r["id"] for r in b["routes"]]
        )
        self.assertEqual(self.errors, [])

    def test_default(self):
        self.assertEqual(self.page.locator("#costSaving").inner_text(), "41.07%")
        self.check_case()

    def test_alternative_assumptions(self):
        for args in [
            (900, 10, 100, 0, True, True),
            (499, 10, 100, 0, True, True),
            (1200, 15, 100, 0, True, True),
            (1200, 10, 100, 175, True, True),
            (1200, 10, 100, 1000, True, True),
            (1200, 10, 100, 0, False, True),
            (1200, 10, 100, 0, False, False),
            (1200, 0, 0, 0, True, True),
            (1000, 1.25, 8.75, 2.5, True, True),
        ]:
            with self.subTest(args=args):
                self.check_case(*args)

    def test_export_reproduces_changed_loads_and_costs(self):
        p = self.page
        p.locator("#loadA").fill("750")
        p.locator("#variable").fill("1.25")
        p.locator("#fixed").fill("8.75")
        p.locator("#extra").fill("2.50")
        self.assertIn("exceeds capacity by 50 kg", p.locator("#whyAB").inner_text())
        self.assertEqual(p.locator("#trips").inner_text(), "4 → 3")
        with TemporaryDirectory() as folder, p.expect_download() as download:
            p.get_by_role("button", name="Download JSON").click()
            file = download.value
            self.assertEqual(file.suggested_filename, "abasto.json")
            path = Path(folder) / file.suggested_filename
            file.save_as(path)
            data = load_scenario(path)
            self.assertEqual(data["producers"]["A"], 750)
            self.assertEqual(data["routes"][4]["extra_cost"], 2.5)
            result = compare(data)
        optimized = result["optimized"]
        self.assertEqual(optimized["kg"], 2250)
        self.assertEqual(p.locator("#optimizedCost").inner_text(), f"{optimized['cost']:,.2f} UC")
        self.assertEqual(
            p.locator("#routes td:first-child").all_text_contents(),
            [r["id"] for r in optimized["routes"]],
        )
        self.assertEqual(self.errors, [])

    def test_explanation_for_tie_and_one_cent_change(self):
        self.check_case(extra=330)
        self.assertIn("Same cost", self.page.locator("#whyAB").inner_text())
        self.check_case(extra=330.01)
        self.assertIn("Separate trips save 0.01 UC", self.page.locator("#whyAB").inner_text())
        self.assertEqual(self.page.locator("#trips").inner_text(), "4 → 3")

    def test_invalid_input_hides_stale_results_and_download(self):
        p = self.page
        for value in ("", "-1", "0.001", "100001"):
            with self.subTest(value=value):
                p.locator("#fixed").fill(value)
                self.assertTrue(p.locator("#results").is_hidden())
                self.assertTrue(p.locator("#export").is_hidden())
                self.assertTrue(p.get_by_role("alert").inner_text())
        p.locator("#fixed").fill("0")
        self.assertTrue(p.locator("#results").is_visible())
        p.locator("#loadC").fill("1201")
        self.assertIn("1201 kg", p.locator("#error").inner_text())
        self.assertTrue(p.locator("#results").is_hidden())
        self.assertEqual(self.errors, [])

    def test_spanish_keeps_inputs_and_reset_keeps_language(self):
        p = self.page
        p.locator("#allowCD").uncheck()
        p.get_by_role("button", name="ES · Español").click()
        self.assertEqual(p.locator("html").get_attribute("lang"), "es")
        self.assertIn("deshabilitado", p.locator("#whyCD").inner_text())
        self.assertEqual(p.locator("#trips").inner_text(), "4 → 3")
        p.get_by_role("button", name="Restablecer").click()
        p.wait_for_function("document.getElementById('trips').textContent === '4 → 2'")
        self.assertEqual(p.locator("#costSaving").inner_text(), "41,07%")
        for width in (320, 390, 1024):
            p.set_viewport_size({"width": width, "height": 800})
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        p.get_by_role("button", name="EN · English").click()
        self.assertEqual(p.locator("#costSaving").inner_text(), "41.07%")
        self.assertEqual(self.errors, [])

    def test_reset_and_mobile_layout(self):
        self.check_case(900)
        self.page.get_by_role("button", name="Reset example").click()
        self.page.wait_for_function("document.getElementById('trips').textContent === '4 → 2'")
        self.assertEqual(self.page.locator("#costSaving").inner_text(), "41.07%")
        self.assertTrue(
            self.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        )
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
