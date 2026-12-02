"""Pruebas físicas del Paso 1 para el gemelo térmico determinista."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freezer_twin import ThermalInput, ThermalParameters, ThermalState, simulate


PARAMETERS = ThermalParameters()


def constant_input(extraction_w: float, ambient_c: float):
    return lambda _time_s: ThermalInput(extraction_w, ambient_c)


class ThermalModelPhysicsTests(unittest.TestCase):
    def test_equilibrium_has_zero_change(self) -> None:
        ambient_c = -10.0
        initial = ThermalState(ambient_c, ambient_c, ambient_c)

        result = simulate(initial, PARAMETERS, 3_600.0, 1.0, constant_input(0.0, ambient_c))

        self.assertEqual(result.final_state, initial)

    def test_without_extraction_the_cold_system_warms(self) -> None:
        initial = ThermalState(-25.0, -25.0, -20.45)

        result = simulate(initial, PARAMETERS, 6 * 3_600.0, 1.0, constant_input(0.0, 25.0))

        self.assertGreater(result.final_state.air_c, initial.air_c)
        self.assertGreater(result.final_state.product_c, initial.product_c)
        self.assertGreater(result.final_state.wall_c, initial.wall_c)

    def test_more_extraction_cools_air_more(self) -> None:
        initial = ThermalState(-25.0, -25.0, -20.45)

        off = simulate(initial, PARAMETERS, 1_800.0, 1.0, constant_input(0.0, 25.0))
        on = simulate(initial, PARAMETERS, 1_800.0, 1.0, constant_input(250.0, 25.0))

        self.assertLess(on.final_state.air_c, off.final_state.air_c)

    def test_product_response_lags_air_after_cooling_starts(self) -> None:
        initial = ThermalState(25.0, 25.0, 25.0)

        result = simulate(initial, PARAMETERS, 60.0, 1.0, constant_input(250.0, 25.0))
        air_change = abs(result.final_state.air_c - initial.air_c)
        product_change = abs(result.final_state.product_c - initial.product_c)

        self.assertGreater(air_change, product_change)

    def test_one_second_and_half_second_steps_agree(self) -> None:
        initial = ThermalState(-25.0, -25.0, -20.45)
        inputs = constant_input(0.0, 25.0)

        one_second = simulate(initial, PARAMETERS, 6 * 3_600.0, 1.0, inputs)
        half_second = simulate(initial, PARAMETERS, 6 * 3_600.0, 0.5, inputs)
        comparison = half_second.states[::2]

        max_difference_c = max(
            abs(coarse - fine)
            for coarse_state, fine_state in zip(one_second.states, comparison, strict=True)
            for coarse, fine in zip(coarse_state.__dict__.values(), fine_state.__dict__.values(), strict=True)
        )
        self.assertLessEqual(max_difference_c, 0.05)


if __name__ == "__main__":
    unittest.main()
