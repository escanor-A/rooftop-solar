"""Tests for the solar maths. No network needed.

    python -m unittest -v test_solar
"""

import unittest

from solar import sun_kwh_per_m2, system_kwh


class SunTests(unittest.TestCase):
    def test_a_thousand_watts_for_one_hour(self):
        # 1000 W/m2 for one hour is 1 kWh/m2
        self.assertAlmostEqual(sun_kwh_per_m2([1000]), 1.0)

    def test_a_realistic_day(self):
        # six hours around 800 W/m2 plus a couple of weak hours
        self.assertAlmostEqual(sun_kwh_per_m2([0, 0, 800, 800, 800, 800, 800, 800, 0]), 4.8)

    def test_empty_day_is_zero(self):
        self.assertAlmostEqual(sun_kwh_per_m2([]), 0.0)


class SystemTests(unittest.TestCase):
    def test_one_kwp_at_reference_irradiance(self):
        # 1 kWh/m2 of sun on a 1 kWp system at a perfect performance ratio is 1 kWh
        self.assertAlmostEqual(system_kwh(1.0, 1.0, 1.0), 1.0)

    def test_performance_ratio_reduces_it(self):
        self.assertAlmostEqual(system_kwh(5.0, 3.0, 0.8), 12.0)

    def test_size_scales(self):
        self.assertAlmostEqual(system_kwh(5.0, 6.0, 1.0), 30.0)

    def test_zero_size_is_rejected(self):
        with self.assertRaises(ValueError):
            system_kwh(5.0, 0)

    def test_impossible_performance_ratio_is_rejected(self):
        for pr in (0, 1.5):
            with self.assertRaises(ValueError):
                system_kwh(5.0, 3.0, pr)


if __name__ == "__main__":
    unittest.main()
