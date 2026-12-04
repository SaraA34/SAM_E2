"""Ejecuta y comunica las verificaciones del Paso 2 (termostato, sello y puerta)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freezer_twin import (
    DoorOpening,
    ThermalParameters,
    ThermalState,
    generate_random_door_openings,
    simulate_operation,
)


def main() -> None:
    parameters = ThermalParameters()
    initial = ThermalState(-25.0, -25.0, -20.45)
    duration_s = 12 * 3_600.0
    dt_s = 1.0

    closed = simulate_operation(initial, parameters, duration_s, dt_s, ambient_c=25.0)

    manual_openings = (DoorOpening(start_s=2 * 3_600.0, duration_s=60.0),)
    manual = simulate_operation(
        initial,
        parameters,
        duration_s,
        dt_s,
        ambient_c=25.0,
        openings=manual_openings,
    )

    random_openings = generate_random_door_openings(duration_s, seed=101)
    randomized = simulate_operation(
        initial,
        parameters,
        duration_s,
        dt_s,
        ambient_c=25.0,
        openings=random_openings,
    )

    leaky_params = ThermalParameters(gs_w_per_k=2.0 * parameters.gs_w_per_k)
    leaky = simulate_operation(initial, leaky_params, duration_s, dt_s, ambient_c=25.0)

    print("Verificación del Paso 2 - operación térmica (12 h, dt = 1 s)")
    print(
        f"Puerta cerrada: Ta=[{closed.min_air_c:.3f}, {closed.max_air_c:.3f}] °C, "
        f"Tp_max={closed.max_product_c:.3f} °C, ciclo={closed.duty_cycle * 100:.1f} %"
    )
    print(
        f"Apertura manual (60 s @ 2 h): Ta=[{manual.min_air_c:.3f}, {manual.max_air_c:.3f}] °C, "
        f"Tp_max={manual.max_product_c:.3f} °C, ciclo={manual.duty_cycle * 100:.1f} %"
    )
    print(
        f"Aperturas aleatorias (semilla 101, n={len(random_openings)}): "
        f"Ta=[{randomized.min_air_c:.3f}, {randomized.max_air_c:.3f}] °C, "
        f"Tp_max={randomized.max_product_c:.3f} °C, ciclo={randomized.duty_cycle * 100:.1f} %"
    )
    print(
        f"Fuga duplicada (Gs=0.30 W/K, cerrada): "
        f"Ta=[{leaky.min_air_c:.3f}, {leaky.max_air_c:.3f}] °C, "
        f"ciclo={leaky.duty_cycle * 100:.1f} %"
    )


if __name__ == "__main__":
    main()
