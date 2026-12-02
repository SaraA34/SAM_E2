"""Ejecuta y comunica las verificaciones físicas del Paso 1."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freezer_twin import ThermalInput, ThermalParameters, ThermalState, simulate


def constant_input(extraction_w: float, ambient_c: float):
    return lambda _time_s: ThermalInput(extraction_w, ambient_c)


def main() -> None:
    parameters = ThermalParameters()
    initial = ThermalState(-25.0, -25.0, -20.45)
    duration_s = 6 * 3_600.0

    warm = simulate(initial, parameters, duration_s, 1.0, constant_input(0.0, 25.0))
    cooled = simulate(initial, parameters, 1_800.0, 1.0, constant_input(250.0, 25.0))
    uncooled = simulate(initial, parameters, 1_800.0, 1.0, constant_input(0.0, 25.0))
    fine = simulate(initial, parameters, duration_s, 0.5, constant_input(0.0, 25.0))

    max_difference_c = max(
        abs(coarse - fine_value)
        for coarse_state, fine_state in zip(warm.states, fine.states[::2], strict=True)
        for coarse, fine_value in zip(
            coarse_state.__dict__.values(), fine_state.__dict__.values(), strict=True
        )
    )

    print("Verificación del Paso 1 - gemelo térmico puro")
    print(f"Sin extracción, estado final a 6 h: {warm.final_state}")
    print(f"Aire a 30 min sin/con extracción: {uncooled.final_state.air_c:.3f} / "
          f"{cooled.final_state.air_c:.3f} °C")
    print(f"Máxima diferencia dt=1 s frente a dt=0.5 s: {max_difference_c:.6f} °C")
    print("Criterio de convergencia documentado: diferencia máxima <= 0.05 °C")


if __name__ == "__main__":
    main()
