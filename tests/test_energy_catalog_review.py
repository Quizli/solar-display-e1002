"""Regression cases for the complete PR #28 catalogue and its real SVG output.

The standard-library tests validate the production formatter, line-breaker and
SVG generator. Native glyph measurement is deliberately separate: run
``python3 scripts/check_energy_catalog_svg.py --output-dir /tmp/energy-svg``
with Inkscape installed, or pass ``--engine chromium`` with Playwright/Chromium.
"""

from dataclasses import replace
import math
import re
from string import Formatter
import unittest
import xml.etree.ElementTree as ET

from dashboard.facts.editorial import ENERGY, FACTORS, energy_candidate, render
from dashboard.facts.width import both_lines_fit
from renderer.src.render import render_dashboard


def catalog_cases():
    """Exercise every template directly, so another variant cannot hide a failure.

    Ordinary variants cover the eligibility floor, small and large daily totals,
    runtime unit changes, and the ceiling where present. Singular variants cover
    the rounding interval which is displayed as one unit. The eligibility anchor
    and the changing actual value are intentionally independent, like production.
    """
    for row in ENERGY.values():
        maximum = row["max_kwh"] or math.inf
        values = {row["min_kwh"], 0.1, 0.5, 1, 5, 25, 80, 150, 250, 300}
        if math.isfinite(maximum):
            values.add(maximum)
        if row["type"] == "runtime":
            # Exactly one minute, hour, day and year plus neighboring roundings.
            for seconds in (60, 3600, 86400, 365 * 86400):
                unit_kwh = seconds * row["power_w"] / 3600000
                values.update(unit_kwh * factor for factor in (0.99, 1.0, 1.01))
        for actual in sorted(values):
            if not row["min_kwh"] <= actual <= min(maximum, 300):
                continue
            for when in ("heute", "gestern"):
                candidate = energy_candidate(row, actual, actual, when)
                if candidate is None or candidate.values.get("count") == "1":
                    continue
                for index, template in enumerate(row["variants"]):
                    isolated = dict(row, variants=[template], singular_variants=[template])
                    yield {
                        "id": row["id"], "branch": "variants", "variant": index,
                        "actual_kwh": actual, "when": when, "template": template,
                        "candidate": replace(candidate, row=isolated),
                    }
        if row["type"] == "uses":
            for multiplier in (0.51, 0.99, 1.0, 1.49):
                actual = row["kwh_per_unit"] * multiplier
                anchor = min(maximum, max(row["min_kwh"], row["kwh_per_unit"]))
                for when in ("heute", "gestern"):
                    candidate = energy_candidate(row, anchor, actual, when)
                    assert candidate.values["count"] == "1", row["id"]
                    for index, template in enumerate(row["singular_variants"]):
                        isolated = dict(row, variants=[template], singular_variants=[template])
                        yield {
                            "id": row["id"], "branch": "singular_variants", "variant": index,
                            "actual_kwh": actual, "when": when, "template": template,
                            "candidate": replace(candidate, row=isolated),
                        }


def story_svg(case):
    """Use the production layout and the full production dashboard SVG template."""
    result = render(case["candidate"], "catalogue-review", 0)
    if result is None:
        return None, None
    _, lines = result
    svg = render_dashboard({
        "story_fact_id": case["id"],
        "story_family": case["candidate"].family,
        "story_line_1": lines[0],
        "story_line_2": lines[1],
    })
    return lines, svg


class EnergyCatalogueReviewTests(unittest.TestCase):
    def test_every_template_has_explicit_day_context_and_supported_fields(self):
        counts = {"variants": 0, "singular_variants": 0}
        for row in ENERGY.values():
            allowed = {"energy", "when", {
                "runtime": "duration", "uses": "count",
                "distance": "km", "quantity": "quantity",
            }[row["type"]]}
            for branch in counts:
                for index, template in enumerate(row.get(branch, [])):
                    counts[branch] += 1
                    with self.subTest(ident=row["id"], branch=branch, variant=index):
                        fields = {field for _, field, _, _ in Formatter().parse(template)
                                  if field is not None}
                        self.assertIn("when", fields)
                        self.assertLessEqual(fields, allowed)
                        self.assertNotIn("ß", template)
                        self.assertNotIn("\n", template)
        self.assertEqual(counts, {"variants": 152, "singular_variants": 38})

    def test_all_templates_render_individually_in_both_day_contexts(self):
        covered = set()
        ns = {"s": "http://www.w3.org/2000/svg"}
        for case in catalog_cases():
            key = (case["id"], case["branch"], case["variant"], case["when"])
            covered.add(key)
            with self.subTest(key=key, kwh=case["actual_kwh"]):
                lines, svg = story_svg(case)
                self.assertIsNotNone(lines, "Template overflows; no fallback allowed")
                self.assertTrue(both_lines_fit(lines, 510))
                expected = case["template"].format_map(case["candidate"].values)
                self.assertEqual(" ".join(part for part in lines if part), expected)
                self.assertIn(case["when"], expected)
                self.assertNotIn("{", expected)
                root = ET.fromstring(svg)
                texts = [node for node in root.findall(".//s:text", ns)
                         if node.get("x") == "255" and node.get("y") in ("354", "374")]
                self.assertEqual([node.text or "" for node in texts], list(lines))
                self.assertEqual([node.get("font-size") for node in texts], ["15", "15"])
                self.assertEqual(root.get("viewBox"), "0 0 800 480")
        self.assertEqual(len(covered), 190 * 2)

    def test_rounded_one_uses_singular_and_two_uses_plural(self):
        for row in ENERGY.values():
            if row["type"] != "uses":
                continue
            anchor = max(row["min_kwh"], row[FACTORS[row["type"]]])
            for multiplier, count in ((0.51, "1"), (0.99, "1"), (1, "1"),
                                      (1.49, "1"), (1.51, "2"), (2, "2")):
                for when in ("heute", "gestern"):
                    candidate = energy_candidate(row, anchor, row["kwh_per_unit"] * multiplier, when)
                    self.assertEqual(candidate.values["count"], count)
                    branch = "singular_variants" if count == "1" else "variants"
                    for preferred in (0, 1):
                        with self.subTest(ident=row["id"], value=multiplier, when=when,
                                          variant=preferred):
                            index, lines = render(candidate, "singular-boundary", preferred)
                            self.assertEqual(index, preferred)
                            expected = row[branch][preferred].format_map(candidate.values)
                            self.assertEqual(" ".join(part for part in lines if part), expected)

    def test_single_runtime_unit_does_not_require_a_plural_verb(self):
        # Previously the projector and cycling-generator copy produced
        # "1 Stunde ... wären". A fixed subject or invariant sentence works
        # with both 1 Stunde and multiple hours, without renderer grammar hacks.
        for ident, seconds in (("projector", 3600), ("cycling_generator", 3600),
                               ("wind_turbine", 60)):
            row = ENERGY[ident]
            actual = row["power_w"] * seconds / 3600000
            for when in ("heute", "gestern"):
                candidate = energy_candidate(row, max(row["min_kwh"], actual), actual, when)
                self.assertIn(candidate.values["duration"], ("1 Stunde", "1 Minute"))
                for preferred in (0, 1):
                    with self.subTest(ident=ident, when=when, variant=preferred):
                        result = render(candidate, "one-runtime-unit", preferred)
                        self.assertIsNotNone(result)
                        index, lines = result
                        self.assertEqual(index, preferred)
                        text = " ".join(part for part in lines if part)
                        self.assertIn(candidate.values["duration"], text)
                        self.assertNotRegex(text, r"1 (?:Stunde|Minute)\b[^.!?]{0,80}\bwären\b")

    def test_no_number_is_separated_from_its_duration_or_unit(self):
        # This regression was visible in an actual rasterized SVG: line 1 ended
        # in "89", line 2 began "Millisekunden". Test both that example and every
        # generated catalogue case instead of checking a preferred split index.
        row = ENERGY["goesgen"]
        candidate = energy_candidate(row, 25, 25, "gestern")
        index, lines = render(candidate, "keep-duration-together", 1)
        self.assertEqual(index, 1)
        self.assertTrue(any("89 Millisekunden" in line for line in lines), lines)
        units = {
            "Millisekunde", "Millisekunden", "Sekunde", "Sekunden",
            "Minute", "Minuten", "Stunde", "Stunden", "Tag", "Tage",
            "Jahr", "Jahre", "kWh", "MWh", "Wh", "kW", "W", "km", "kg",
            "m", "m³", "Liter", "°C", "%", "Uhr", "km/h",
        }
        for case in catalog_cases():
            with self.subTest(ident=case["id"], variant=case["variant"],
                              when=case["when"], kwh=case["actual_kwh"]):
                result = render(case["candidate"], "keep-units-together", 0)
                self.assertIsNotNone(result)
                _, (first, second) = result
                if second and re.search(r"\d$", first):
                    self.assertNotIn(second.split()[0].strip(".,;:!?"), units, (first, second))


if __name__ == "__main__":
    unittest.main()
