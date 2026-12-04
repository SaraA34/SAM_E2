"""Pruebas del Paso 2: termostato ideal, fuga por sello y aperturas de puerta."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freezer_twin import (
    DoorOpening,
    ThermalInput,
    ThermalParameters,
    ThermalState,
    ThermostatConfig,
    generate_random_door_openings,
    simulate,
    simulate_operation,
    update_thermostat,
)


PARAMETERS = ThermalParameters()
NOMINAL_INITIAL = ThermalState(-25.0, -25.0, -20.45)


class OperationTests(unittest.TestCase):
    def test_thermostat_hysteresis_thresholds(self) -> None:
        cfg = ThermostatConfig(low_c=-26.0, high_c=-24.0, extraction_w=250.0)

        self.assertFalse(update_thermostat(False, -25.0, cfg))
        self.assertTrue(update_thermostat(True, -25.0, cfg))
        self.assertTrue(update_thermostat(False, -24.0, cfg))
        self.assertFalse(update_thermostat(True, -26.0, cfg))

    def test_open_door_with_warm_ambient_heats_air_faster(self) -> None:
        closed = simulate(
            NOMINAL_INITIAL,
            PARAMETERS,
            60.0,
            1.0,
            lambda _t: ThermalInput(0.0, 25.0, door_open=False),
        )
        opened = simulate(
            NOMINAL_INITIAL,
            PARAMETERS,
            60.0,
            1.0,
            lambda _t: ThermalInput(0.0, 25.0, door_open=True),
        )

        self.assertGreater(opened.final_state.air_c, closed.final_state.air_c)

    def test_closed_door_operation_stays_near_thermostat_band(self) -> None:
        result = simulate_operation(
            NOMINAL_INITIAL,
            PARAMETERS,
            duration_s=12 * 3_600.0,
            dt_s=1.0,
            ambient_c=25.0,
        )

        self.assertGreaterEqual(result.min_air_c, -26.2)
        self.assertLessEqual(result.max_air_c, -23.8)
        self.assertGreater(result.duty_cycle, 0.0)
        self.assertLess(result.duty_cycle, 1.0)

    def test_manual_opening_at_hour_2_raises_peak_air_vs_closed_door(self) -> None:
        manual_opening = (DoorOpening(start_s=2 * 3_600.0, duration_s=60.0),)

        closed = simulate_operation(
            NOMINAL_INITIAL,
            PARAMETERS,
            duration_s=4 * 3_600.0,
            dt_s=1.0,
            ambient_c=25.0,
        )
        with_opening = simulate_operation(
            NOMINAL_INITIAL,
            PARAMETERS,
            duration_s=4 * 3_600.0,
            dt_s=1.0,
            ambient_c=25.0,
            openings=manual_opening,
        )

        # Antes de la hora 2 deben ser idénticas.
        idx_before = 2 * 3_600
        self.assertEqual(closed.states[idx_before], with_opening.states[idx_before])
        # Al abrir 60 s en la hora 2, el aire sube claramente por encima de puerta cerrada.
        self.assertGreater(with_opening.max_air_c, closed.max_air_c + 1.0)

    def test_doubled_seal_leak_increases_compressor_duty_cycle(self) -> None:
        nominal = simulate_operation(
            NOMINAL_INITIAL,
            PARAMETERS,
            duration_s=12 * 3_600.0,
            dt_s=1.0,
            ambient_c=25.0,
        )
        leaky_params = ThermalParameters(gs_w_per_k=2.0 * PARAMETERS.gs_w_per_k)
        leaky = simulate_operation(
            NOMINAL_INITIAL,
            leaky_params,
            duration_s=12 * 3_600.0,
            dt_s=1.0,
            ambient_c=25.0,
        )

        self.assertGreater(leaky.duty_cycle, nominal.duty_cycle)

    def test_random_door_openings_are_reproducible_non_overlapping_and_in_range(self) -> None:
        duration_s = 12 * 3_600.0
        first = generate_random_door_openings(duration_s, seed=101)
        second = generate_random_door_openings(duration_s, seed=101)
        different = generate_random_door_openings(duration_s, seed=102)

        self.assertEqual(first, second)
        self.assertNotEqual(first, different)
        for idx, opening in enumerate(first):
            self.assertGreaterEqual(opening.duration_s, 20.0)
            self.assertLessEqual(opening.duration_s, 90.0)
            self.assertLess(opening.start_s, duration_s)
            if idx > 0:
                self.assertGreater(opening.start_s, first[idx - 1].end_s)


if __name__ == "__main__":
    unittest.main()
