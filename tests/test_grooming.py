import math
import tempfile
import unittest
from pathlib import Path

from hair_tool import about
from hair_tool.grooming import strip_rules
from hair_tool.grooming.presets import CATEGORY_PRESETS
from hair_tool.grooming.generator import (
    generate_bunch,
    generate_groom,
    generate_strand,
)
from hair_tool.grooming.models import (
    HAIR_COLOR_PRESETS,
    MAX_FLYAWAYS,
    GroomDocument,
    GroomSettings,
    HairMaterial,
    Point3,
)
from hair_tool.grooming.persistence import load_groom, save_groom


class GroomingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.origin = Point3(0.0, 0.0, 0.0)

    def test_straight_strand_has_expected_length_and_taper(self) -> None:
        settings = GroomSettings(length=10.0, thickness=2.0, taper=0.5)
        strand = generate_strand(self.origin, settings)

        self.assertEqual(len(strand.points), 12)
        self.assertEqual(strand.points[-1].y, 10.0)
        self.assertEqual(strand.radii[0], 2.0)
        self.assertLess(strand.radii[-1], strand.radii[0])

    def test_wavy_strand_has_sideways_points(self) -> None:
        settings = GroomSettings(length=20.0, curl="wavy")
        strand = generate_strand(self.origin, settings)

        side_positions = {round(point.x, 4) for point in strand.points}
        self.assertGreater(len(side_positions), 1)

    def test_curled_strand_differs_from_wavy_strand(self) -> None:
        wavy = generate_strand(
            self.origin,
            GroomSettings(length=20.0, curl="wavy"),
        )
        curled = generate_strand(
            self.origin,
            GroomSettings(length=20.0, curl="curled"),
        )

        wavy_offset = wavy.points[6].x
        curled_offset = curled.points[6].x
        self.assertNotEqual(round(wavy_offset, 4), round(curled_offset, 4))

    def test_bunch_contains_requested_density(self) -> None:
        settings = GroomSettings(density=13)
        bunch = generate_bunch(self.origin, settings)

        self.assertEqual(len(bunch), 13)

    def test_straight_bunch_roots_are_spread_and_centred(self) -> None:
        settings = GroomSettings(density=5, curl="straight")
        bunch = generate_bunch(self.origin, settings)

        root_x = [strand.points[0].x for strand in bunch]
        self.assertEqual(len(set(round(x, 4) for x in root_x)), 5)
        self.assertAlmostEqual(sum(root_x), 0.0, places=6)

    def test_groom_round_trips_through_json(self) -> None:
        document = GroomDocument(
            curves=generate_bunch(self.origin, GroomSettings(density=3))
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "groom.json"
            save_groom(document, path)
            restored = load_groom(path)

        self.assertEqual(restored.name, document.name)
        self.assertEqual(len(restored.curves), 3)
        self.assertEqual(len(restored.curves[0].points), 12)

    def test_groom_settings_round_trip_through_json(self) -> None:
        settings = GroomSettings(
            length=33.0, thickness=2.5, taper=0.2, density=3, curl="curled",
            flyaways=4, flyaway_follow=False, flyaway_length=12.0,
            flyaway_thickness=0.4, flyaway_spread=60.0, flyaway_taper=0.9,
            flyaway_start=0.29, flyaway_broken=0.57, flyaway_split=0.58,
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "groom.json"
            save_groom(GroomDocument(settings=settings), path)
            restored = load_groom(path)

        self.assertEqual(restored.settings, settings)

    def test_groom_without_settings_still_loads(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "groom.json"
            path.write_text('{"name": "Old", "curves": []}', encoding="utf-8")
            restored = load_groom(path)

        self.assertIsNone(restored.settings)

    def test_invalid_settings_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            GroomSettings(length=0.0)
        with self.assertRaises(ValueError):
            GroomSettings(density=0)
        with self.assertRaises(ValueError):
            GroomSettings(curl="unknown")

    def test_groom_adds_requested_number_of_flyaways(self) -> None:
        settings = GroomSettings(density=4, flyaways=7)
        curves = generate_groom(self.origin, settings)

        self.assertEqual(len(curves), 11)
        flyaways = [c for c in curves if c.name.startswith("flyaway-")]
        self.assertEqual(len(flyaways), 7)

    def test_zero_flyaways_matches_plain_bunch(self) -> None:
        settings = GroomSettings(density=5, flyaways=0)

        self.assertEqual(
            len(generate_groom(self.origin, settings)),
            len(generate_bunch(self.origin, settings)),
        )

    def test_flyaways_are_stable_when_the_count_grows(self) -> None:
        few = generate_groom(self.origin, GroomSettings(flyaways=3))
        many = generate_groom(self.origin, GroomSettings(flyaways=10))

        few_flyaway = [c for c in few if c.name.startswith("flyaway-")][0]
        many_flyaway = [c for c in many if c.name.startswith("flyaway-")][0]
        self.assertEqual(few_flyaway.points, many_flyaway.points)

    def test_following_flyaways_match_strand_thickness_and_taper(self) -> None:
        settings = GroomSettings(flyaways=5, thickness=2.0, taper=0.5)
        curves = generate_groom(self.origin, settings)
        strand = curves[0]

        for flyaway in curves[settings.density:]:
            self.assertAlmostEqual(flyaway.radii[0], strand.radii[0])
            self.assertAlmostEqual(
                flyaway.radii[-1] / flyaway.radii[0], 1.0 - settings.taper
            )

    def test_following_flyaways_start_at_root_and_match_length(
        self,
    ) -> None:
        settings = GroomSettings(flyaways=30, length=20.0)
        flyaways = generate_groom(self.origin, settings)[settings.density:]

        for flyaway in flyaways:
            self.assertAlmostEqual(flyaway.points[0].y, 0.0)
        lengths = [
            max(p.y for p in f.points) - f.points[0].y for f in flyaways
        ]
        self.assertGreater(sum(lengths) / len(lengths), 15.0)

    def test_custom_flyaway_start_and_taper(self) -> None:
        settings = GroomSettings(
            flyaways=30, flyaway_follow=False, flyaway_start=0.5,
            flyaway_taper=0.0, flyaway_thickness=0.4,
        )
        flyaways = generate_groom(self.origin, settings)[settings.density:]

        self.assertTrue(any(f.points[0].y > 1.0 for f in flyaways))
        self.assertTrue(all(f.points[0].y <= 0.5 * settings.length + 1e-6
                            for f in flyaways))
        for flyaway in flyaways:
            self.assertEqual(set(flyaway.radii), {0.4})

    def test_following_flyaways_are_never_broken(self) -> None:
        settings = GroomSettings(flyaways=20, flyaway_broken=1.0, taper=0.5)
        flyaways = generate_groom(self.origin, settings)[settings.density:]

        for flyaway in flyaways:
            self.assertAlmostEqual(flyaway.radii[-1] / flyaway.radii[0], 0.5)

    def test_broken_flyaways_are_shorter_with_a_blunt_end(self) -> None:
        base = {
            "flyaways": 20, "flyaway_follow": False, "flyaway_taper": 0.75,
        }
        whole = generate_groom(
            self.origin, GroomSettings(flyaway_broken=0.0, **base)
        )[8:]
        snapped = generate_groom(
            self.origin, GroomSettings(flyaway_broken=1.0, **base)
        )[8:]

        def reach(curve) -> float:
            return max(p.y for p in curve.points) - curve.points[0].y

        self.assertLess(
            sum(map(reach, snapped)), 0.8 * sum(map(reach, whole))
        )
        for whole_hair, broken_hair in zip(whole, snapped):
            self.assertLess(broken_hair.radii[-1] / broken_hair.radii[0], 1.0)
            # Cut off mid-taper, so the end is thicker than an intact tip.
            self.assertGreater(
                broken_hair.radii[-1], whole_hair.radii[-1] + 0.1
            )

    def test_broken_share_only_adds_more_broken_hairs(self) -> None:
        def broken_names(share: float) -> set[str]:
            settings = GroomSettings(
                flyaways=30, flyaway_follow=False, flyaway_broken=share
            )
            curves = generate_groom(self.origin, settings)[settings.density:]
            return {
                c.name for c in curves if c.radii[-1] > c.radii[0] * 0.3
            }

        none, some, most, every = (
            broken_names(0.0), broken_names(0.3),
            broken_names(0.6), broken_names(1.0),
        )
        self.assertEqual(len(none), 0)
        self.assertTrue(some < most < every)
        self.assertEqual(len(every), 30)

    def test_unbroken_flyaways_do_not_change_when_share_changes(self) -> None:
        def hairs(share: float) -> dict:
            settings = GroomSettings(
                flyaways=30, flyaway_follow=False, flyaway_broken=share
            )
            curves = generate_groom(self.origin, settings)[settings.density:]
            return {c.name: c for c in curves}

        before, after = hairs(0.0), hairs(0.3)
        unchanged = [n for n in before if before[n].points == after[n].points]
        self.assertGreater(len(unchanged), 10)
        self.assertLess(len(unchanged), 30)

    def test_split_ends_fork_from_the_hair_with_finer_tips(self) -> None:
        settings = GroomSettings(
            flyaways=20, flyaway_follow=False, flyaway_split=1.0,
            flyaway_taper=0.5,
        )
        curves = generate_groom(self.origin, settings)[settings.density:]
        mains = {c.name: c for c in curves if "-split-" not in c.name}
        forks = [c for c in curves if "-split-" in c.name]

        self.assertEqual(len(mains), 20)
        self.assertGreaterEqual(len(forks), 20)
        for fork in forks:
            main = mains[fork.name.split("-split-")[0]]
            self.assertIn(fork.points[0], main.points)
            self.assertLess(fork.radii[0], max(main.radii))
            tip, main_tip = fork.points[-1], main.points[-1]
            self.assertGreater(
                math.dist((tip.x, tip.y), (main_tip.x, main_tip.y)), 0.2
            )

    def test_following_and_broken_flyaways_never_split(self) -> None:
        following = generate_groom(
            self.origin, GroomSettings(flyaways=20, flyaway_split=1.0)
        )
        broken = generate_groom(
            self.origin,
            GroomSettings(
                flyaways=20, flyaway_follow=False,
                flyaway_split=1.0, flyaway_broken=1.0,
            ),
        )

        for curves in (following, broken):
            self.assertFalse(any("-split-" in c.name for c in curves))

    def test_split_share_only_splits_more_hairs(self) -> None:
        def split_hairs(share: float) -> set[str]:
            settings = GroomSettings(
                flyaways=30, flyaway_follow=False, flyaway_split=share
            )
            curves = generate_groom(self.origin, settings)
            return {
                c.name.split("-split-")[0] for c in curves
                if "-split-" in c.name
            }

        none, some, most, every = (
            split_hairs(0.0), split_hairs(0.3),
            split_hairs(0.6), split_hairs(1.0),
        )
        self.assertEqual(len(none), 0)
        self.assertTrue(some < most < every)
        self.assertEqual(len(every), 30)

    def test_flyaway_limit_is_enforced(self) -> None:
        GroomSettings(flyaways=MAX_FLYAWAYS)
        with self.assertRaises(ValueError):
            GroomSettings(flyaways=MAX_FLYAWAYS + 1)
        with self.assertRaises(ValueError):
            GroomSettings(flyaways=-1)

    def test_following_flyaways_scale_with_the_strands(self) -> None:
        small = generate_groom(
            self.origin, GroomSettings(flyaways=1, length=10, thickness=1.0)
        )[-1]
        big = generate_groom(
            self.origin, GroomSettings(flyaways=1, length=20, thickness=2.0)
        )[-1]

        self.assertAlmostEqual(big.radii[0], small.radii[0] * 2.0)
        self.assertAlmostEqual(
            max(p.y for p in big.points) - min(p.y for p in big.points),
            (max(p.y for p in small.points) - min(p.y for p in small.points))
            * 2.0,
            delta=0.5,
        )

    def test_custom_flyaways_ignore_the_strand_settings(self) -> None:
        custom = {
            "flyaways": 1, "flyaway_follow": False,
            "flyaway_length": 8.0, "flyaway_thickness": 0.2,
        }
        first = generate_groom(
            self.origin, GroomSettings(length=10, thickness=1.0, **custom)
        )[-1]
        second = generate_groom(
            self.origin, GroomSettings(length=40, thickness=3.0, **custom)
        )[-1]

        self.assertEqual(first.radii, second.radii)
        self.assertAlmostEqual(first.radii[0], 0.2)

    def test_flyaway_spread_limits_how_far_they_stray(self) -> None:
        def worst_lean(spread: float) -> float:
            settings = GroomSettings(
                flyaways=40, flyaway_follow=False, flyaway_spread=spread
            )
            curves = generate_groom(self.origin, settings)[settings.density:]
            return max(
                abs(c.points[1].x - c.points[0].x)
                / (c.points[1].y - c.points[0].y)
                for c in curves
            )

        self.assertLess(worst_lean(0.0), 0.1)
        self.assertGreater(worst_lean(90.0), 0.5)

    def test_invalid_flyaway_settings_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_length=0.0)
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_thickness=-1.0)
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_spread=91.0)
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_taper=1.5)
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_start=0.9)
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_broken=1.5)
        with self.assertRaises(ValueError):
            GroomSettings(flyaway_split=-0.1)

    def test_material_shine_lowers_and_dryness_raises_roughness(self) -> None:
        glossy = HairMaterial(shine=100, dryness=0).roughness()
        matte = HairMaterial(shine=0, dryness=0).roughness()
        dry = HairMaterial(shine=100, dryness=100).roughness()

        self.assertLess(glossy, matte)
        self.assertGreater(dry, glossy)
        for value in (glossy, matte, dry):
            self.assertTrue(0.0 <= value <= 1.0)

    def test_material_parses_color_and_rejects_bad_input(self) -> None:
        red, green, blue = HairMaterial(color="#ff8000").rgb()

        self.assertEqual((red, blue), (1.0, 0.0))
        self.assertAlmostEqual(green, 128 / 255)
        with self.assertRaises(ValueError):
            HairMaterial(color="#12345")
        with self.assertRaises(ValueError):
            HairMaterial(shine=101)

    def test_about_identity_is_complete(self) -> None:
        parts = about.VERSION.split(".")

        self.assertEqual(len(parts), 3)
        self.assertTrue(all(part.isdigit() for part in parts))
        for text in (about.NAME, about.AUTHOR, about.LICENSE):
            self.assertTrue(text.strip())

    def test_strip_spacing_rule_respects_painters_minimum(self) -> None:
        expected = {8: 5, 10: 6, 12: 7, 14: 8, 20: 12}
        for length, spacing in expected.items():
            self.assertEqual(strip_rules.max_spacing_percent(length), spacing)
            _message, achievable = strip_rules.spacing_advice(length)
            self.assertTrue(achievable)

        self.assertEqual(strip_rules.min_length(), 8)
        for length in (3, 6, 7):
            message, achievable = strip_rules.spacing_advice(length)
            self.assertFalse(achievable)
            self.assertIn("Raise Length to 8", message)

    def test_category_presets_are_valid_and_scalp_is_the_default(self) -> None:
        names = [preset.name for preset in CATEGORY_PRESETS]

        self.assertEqual(
            names,
            ["Scalp", "Flyaway", "Facial Hair", "Eyebrow", "Eyelash"],
        )
        for preset in CATEGORY_PRESETS:
            settings = preset.to_settings()
            self.assertEqual(len(generate_groom(self.origin, settings)),
                             settings.density)
        scalp = CATEGORY_PRESETS[0].to_settings()
        defaults = GroomSettings()
        self.assertEqual(
            (scalp.length, scalp.thickness, scalp.taper, scalp.density,
             scalp.curl),
            (defaults.length, defaults.thickness, defaults.taper,
             defaults.density, defaults.curl),
        )

    def test_flyaway_preset_is_a_single_fine_strand(self) -> None:
        flyaway = CATEGORY_PRESETS[1].to_settings()
        scalp = CATEGORY_PRESETS[0].to_settings()

        self.assertEqual(flyaway.density, 1)
        self.assertLess(flyaway.thickness, scalp.thickness)
        self.assertGreater(flyaway.length, scalp.length)

    def test_color_presets_are_valid_and_unique(self) -> None:
        names = [name for name, _color in HAIR_COLOR_PRESETS]

        self.assertEqual(len(names), len(set(names)))
        for _name, color in HAIR_COLOR_PRESETS:
            HairMaterial(color=color)


if __name__ == "__main__":
    unittest.main()
