import unittest
from dashboard.facts.editorial import ALIASES, ENERGY, energy_candidate, render
from dashboard.facts.width import both_lines_fit


class EditorialTests(unittest.TestCase):
    def test_entire_energy_catalogue(self):
        self.assertEqual((len(ENERGY), len(ALIASES)), (76, 27))
        for row in ENERGY.values():
            for energy in (0.1, 0.5, 1, 5, 25, 80, 150, 250, 300):
                candidate = energy_candidate(row, energy, energy)
                if candidate:
                    for variant in (0, 1):
                        actual, lines = render(candidate, "slot", variant)
                        self.assertEqual(actual, variant, (row["id"], energy))
                        self.assertTrue(both_lines_fit(lines, 510), row["id"])
                        self.assertNotIn("{", "".join(lines))

    def test_each_one_use_variant_and_its_grammar(self):
        expected = {
            "washing_machine": ("etwa einen Waschgang", "etwa einmal Wäsche"),
            "dishwasher": ("etwa einen Spülgang", "Eine Ladung Geschirr"),
            "dryer": ("etwa eine Tumblerladung", "etwa einmal Wäsche"),
            "fridge": ("etwa einen Tag aus", "etwa einen Tag lang"),
            "espresso": ("etwa einen Espresso", "etwa ein Espresso"),
            "kettle": ("etwa ein Liter", "etwa einen Liter"),
            "toast": ("etwa eine Scheibe Toast", "etwa eine knusprige Toastscheibe"),
            "raclette": ("etwa eine Racletteportion", "etwa eine Portion Raclette"),
            "soup": ("etwa eine Suppenportion", "Eine Portion Suppe"),
            "oven_pizza": ("etwa einmal Pizza", "Ein Ofengang für Pizza"),
            "ice_cubes": ("etwa ein kleiner Eiswürfel", "etwa einen kleinen Eiswürfel"),
            "phone_charge": ("etwa eine Smartphone-Ladung", "etwa einmal aufladen"),
            "tablet_charge": ("etwa einmal", "etwa eine Tablet-Ladung"),
            "ereader_charge": ("etwa eine Ladung eines E-Readers", "etwa einmal"),
            "powerbank_charge": (
                "etwa eine Powerbank-Ladung",
                "eine Powerbank etwa einmal",
            ),
            "lift_trip": ("etwa eine kurze Liftfahrt", "etwa eine kurze Fahrt"),
            "lift_tonne": ("eine Tonne etwa einmal", "Eine Tonne etwa einmal"),
            "sprint_car": ("etwa einmal von 0", "etwa eine Beschleunigung"),
            "lift_person_alps": ("etwa einmal 2’800 m", "80 kg etwa einmal"),
        }
        self.assertEqual(
            set(expected), {r["id"] for r in ENERGY.values() if r["type"] == "uses"}
        )
        for ident, fragments in expected.items():
            row = ENERGY[ident]
            # The hourly eligibility anchor and the live display value can differ.
            candidate = energy_candidate(
                row, max(row["min_kwh"], row["kwh_per_unit"]), row["kwh_per_unit"]
            )
            self.assertEqual(candidate.values["count"], "1")
            for preferred, fragment in enumerate(fragments):
                index, lines = render(candidate, "test", preferred)
                self.assertEqual(index, preferred)
                self.assertIn(fragment, " ".join(lines))
                self.assertTrue(both_lines_fit(lines, 510))

    def test_physical_assumptions(self):
        self.assertEqual(
            energy_candidate(ENERGY["goesgen"], 104.1, 104.1).values["duration"],
            "0,37 Sekunden",
        )
        self.assertAlmostEqual(ENERGY["lhc"]["power_w"] * 8760 / 1e9, 600)
        self.assertEqual(
            energy_candidate(ENERGY["battery_equivalent"], 15.795, 15.795).values[
                "quantity"
            ],
            "1,0",
        )

    def test_ideal_energy_factors_keep_their_physical_meaning(self):
        expected = {
            "water_warm": 4.186 * 20 / 3600,
            "ice_melt": 334 / 3600,
            "lift_tonne": 1000 * 9.81 * 100 / 3_600_000,
            "pump_water": 1000 * 9.81 * 100 / (0.8 * 3_600_000),
            "sprint_car": 0.5 * 1000 * (50 / 3.6) ** 2 / 3_600_000,
            "lift_person_alps": 80 * 9.81 * 2800 / 3_600_000,
        }
        for ident, factor in expected.items():
            with self.subTest(ident=ident):
                self.assertAlmostEqual(ENERGY[ident]["kwh_per_unit"], factor)
        self.assertEqual(ENERGY["goesgen"]["power_w"], 1_010_000_000)
        self.assertEqual(ENERGY["cycling_generator"]["power_w"], 125)
        self.assertEqual(ENERGY["battery_equivalent"]["kwh_per_unit"], 15.795)

    def test_essential_physical_qualifications_survive_editorial_changes(self):
        # These words distinguish ideal energy comparisons from actual measured
        # operation. Test every variant, including the one-use forms.
        requirements = {
            "cycling_generator": ("125 W",),
            "water_warm": ("20",),
            "ice_melt": ("0 °C",),
            "lift_tonne": ("Tonne", "100 m"),
            "pump_water": ("80 %", "100 m"),
            "goesgen": ("Gösgen", "Nennleistung"),
            "lhc": ("LHC", "Experiment", "Dienste", "Jahresmittel"),
            "wind_turbine": ("3-MW",),
            "sprint_car": ("1-t-Auto", "0 auf 50 km/h"),
            "lift_person_alps": ("80", "2’800 m", "heben"),
            "battery_equivalent": ("15,8", "{quantity}-Fache"),
        }
        ideal = {"water_warm", "ice_melt", "lift_tonne", "sprint_car", "lift_person_alps"}
        for ident, required in requirements.items():
            row = ENERGY[ident]
            for template in row["variants"] + row.get("singular_variants", []):
                with self.subTest(ident=ident, template=template):
                    for fragment in required:
                        self.assertIn(fragment, template)
                    if ident in ideal:
                        self.assertIn("verlust", template.lower())
                    if ident == "battery_equivalent":
                        self.assertNotIn("Füllungen", template)
                        self.assertNotIn("Nennkapazität", template)
                    if ident == "lift_person_alps":
                        self.assertNotIn("Aufstieg", template)


class MigrationAndStateTests(unittest.TestCase):
    def test_populated_copy_concurrent_initialization_and_lifetime_crossing(self):
        import sqlite3
        import tempfile
        from concurrent.futures import ThreadPoolExecutor
        from datetime import datetime, timedelta
        from dataclasses import replace
        from pathlib import Path
        from threading import Barrier

        from dashboard.facts.milestones import active_events
        from dashboard.facts.models import FactContext
        from dashboard.preview import synthetic
        from solar_data.storage import SolarDatabase
        from solar_data.timezones import ZURICH

        now = datetime(2026, 6, 1, 10, tzinfo=ZURICH)
        sample, _ = synthetic(now.date(), now, "sunny-summer")
        ctx = FactContext(now, None, None, 2, None, 1, None)
        config = {"SOLAR_COMMISSIONING_TOTAL_KWH": "0"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "copy.db"
            with (
                SolarDatabase(str(Path(folder) / "original.db")) as db,
                sqlite3.connect(path) as target,
            ):
                db.store_fact_selection("legacy", now, "N01", "legacy", 2)
                db.store_snapshot(sample)
                db.connection.backup(target)
                target.executescript(
                    "DROP TABLE insight_state; DROP TABLE milestone_events;"
                )
            with SolarDatabase(str(path)) as db:
                active_events(
                    db,
                    ctx,
                    {},
                    True,
                    replace(sample, energy_total_kwh=999.9),
                    config=config,
                )
            barrier = Barrier(2)

            def publish(_):
                with SolarDatabase(str(path)) as db:
                    barrier.wait(timeout=5)
                    later = now + timedelta(seconds=30)
                    events, _ = active_events(
                        db,
                        replace(ctx, now_local=later),
                        {},
                        True,
                        replace(
                            sample, timestamp=later.isoformat(), energy_total_kwh=1000
                        ),
                        config=config,
                    )
                    return [c.reference for c in events]

            with ThreadPoolExecutor(2) as pool:
                for result in pool.map(publish, range(2)):
                    self.assertEqual(result, ["LIFETIME_ENERGY:1000"])
            with SolarDatabase(str(path), read_only=True) as db:
                self.assertEqual(db.get_fact_selection("legacy").fact_id, "N01")
                self.assertEqual(
                    db.latest_snapshot().energy_today_kwh, sample.energy_today_kwh
                )
                self.assertEqual(
                    db.connection.execute(
                        "SELECT count(*) FROM milestone_events"
                    ).fetchone()[0],
                    1,
                )
