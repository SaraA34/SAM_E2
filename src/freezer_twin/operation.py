"""Operación térmica del Paso 2: termostato ideal, fuga por sello y puerta."""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose, isfinite
import random
from typing import Callable, Sequence

from .model import (
    ThermalInput,
    ThermalParameters,
    ThermalState,
    euler_step,
)

DoorFunction = Callable[[float], bool]
AmbientFunction = Callable[[float], float]


@dataclass(frozen=True)
class ThermostatConfig:
    """Termostato ideal con histéresis sobre la temperatura del aire."""

    low_c: float = -26.0
    high_c: float = -24.0
    extraction_w: float = 250.0
    initial_on: bool = False

    def __post_init__(self) -> None:
        if not (isfinite(self.low_c) and isfinite(self.high_c) and isfinite(self.extraction_w)):
            raise ValueError("Los parámetros del termostato deben ser finitos.")
        if self.low_c >= self.high_c:
            raise ValueError("El umbral inferior del termostato debe ser menor que el superior.")
        if self.extraction_w < 0.0:
            raise ValueError("La extracción térmica qc debe ser mayor o igual que cero.")


@dataclass(frozen=True)
class DoorOpening:
    """Evento de apertura de puerta definido por inicio y duración en segundos."""

    start_s: float
    duration_s: float

    def __post_init__(self) -> None:
        if not (isfinite(self.start_s) and isfinite(self.duration_s)):
            raise ValueError("El inicio y la duración de apertura deben ser finitos.")
        if self.start_s < 0.0 or self.duration_s <= 0.0:
            raise ValueError("El inicio debe ser >= 0 y la duración > 0.")

    @property
    def end_s(self) -> float:
        return self.start_s + self.duration_s

    def contains(self, time_s: float) -> bool:
        return self.start_s <= time_s < self.end_s


@dataclass(frozen=True)
class OperationResult:
    """Serie temporal completa de una simulación con termostato y puerta."""

    times_s: tuple[float, ...]
    states: tuple[ThermalState, ...]
    extraction_w: tuple[float, ...]
    door_open: tuple[bool, ...]
    openings: tuple[DoorOpening, ...] = ()

    @property
    def final_state(self) -> ThermalState:
        return self.states[-1]

    @property
    def max_air_c(self) -> float:
        return max(state.air_c for state in self.states)

    @property
    def min_air_c(self) -> float:
        return min(state.air_c for state in self.states)

    @property
    def max_product_c(self) -> float:
        return max(state.product_c for state in self.states)

    @property
    def min_product_c(self) -> float:
        return min(state.product_c for state in self.states)

    @property
    def duty_cycle(self) -> float:
        if len(self.extraction_w) <= 1:
            return 0.0
        active_steps = sum(1 for qc in self.extraction_w[:-1] if qc > 0.0)
        return active_steps / (len(self.extraction_w) - 1)


def update_thermostat(is_on: bool, air_c: float, config: ThermostatConfig) -> bool:
    """Actualiza el estado del termostato ideal según la banda con histéresis."""

    if air_c >= config.high_c:
        return True
    if air_c <= config.low_c:
        return False
    return is_on


def door_open_from_schedule(openings: Sequence[DoorOpening]) -> DoorFunction:
    """Construye d(t) a partir de una secuencia de aperturas."""

    ordered = tuple(sorted(openings, key=lambda item: item.start_s))
    return lambda time_s: any(opening.contains(time_s) for opening in ordered)


def generate_random_door_openings(
    duration_s: float,
    seed: int,
    rate_per_hour: float = 0.5,
    min_duration_s: float = 20.0,
    max_duration_s: float = 90.0,
) -> tuple[DoorOpening, ...]:
    """Genera aperturas aleatorias sin solapamiento según la separata.

    Los tiempos de espera siguen una distribución exponencial con tasa
    `rate_per_hour` (0.5 aperturas/h por defecto) y cada espera comienza
    cuando se cierra la puerta. La duración es uniforme en [20, 90] s.
    """

    if not isfinite(duration_s) or duration_s <= 0.0:
        raise ValueError("La duración debe ser positiva y finita.")
    if not isfinite(rate_per_hour) or rate_per_hour <= 0.0:
        raise ValueError("La tasa de aperturas debe ser positiva y finita.")
    if min_duration_s <= 0.0 or min_duration_s > max_duration_s:
        raise ValueError("El rango de duración de apertura es inválido.")

    rng = random.Random(seed)
    rate_per_s = rate_per_hour / 3_600.0
    openings: list[DoorOpening] = []
    current_s = 0.0

    while True:
        wait_s = rng.expovariate(rate_per_s)
        start_s = current_s + wait_s
        if start_s >= duration_s:
            break
        open_duration_s = rng.uniform(min_duration_s, max_duration_s)
        opening = DoorOpening(start_s=start_s, duration_s=open_duration_s)
        openings.append(opening)
        current_s = opening.end_s

    return tuple(openings)


def simulate_operation(
    initial_state: ThermalState,
    parameters: ThermalParameters,
    duration_s: float,
    dt_s: float,
    thermostat: ThermostatConfig = ThermostatConfig(),
    ambient_c: float | AmbientFunction = 25.0,
    openings: Sequence[DoorOpening] = (),
) -> OperationResult:
    """Simula el congelador en lazo cerrado con termostato ideal y puerta."""

    if not isfinite(duration_s) or duration_s <= 0.0:
        raise ValueError("La duración debe ser positiva y finita.")
    if not isfinite(dt_s) or dt_s <= 0.0:
        raise ValueError("El paso de integración debe ser positivo y finito.")

    number_of_steps = round(duration_s / dt_s)
    if not isclose(number_of_steps * dt_s, duration_s, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("La duración debe ser un múltiplo entero de dt_s.")

    ambient_at: AmbientFunction = (
        ambient_c if callable(ambient_c) else (lambda _time_s, value=float(ambient_c): value)
    )
    ordered_openings = tuple(sorted(openings, key=lambda item: item.start_s))
    door_at = door_open_from_schedule(ordered_openings)

    state = initial_state
    is_on = update_thermostat(thermostat.initial_on, state.air_c, thermostat)

    times = [0.0]
    states = [state]
    extractions: list[float] = []
    doors: list[bool] = []

    for step in range(number_of_steps):
        time_s = step * dt_s
        is_on = update_thermostat(is_on, state.air_c, thermostat)
        qc = thermostat.extraction_w if is_on else 0.0
        door_is_open = door_at(time_s)
        te = ambient_at(time_s)

        extractions.append(qc)
        doors.append(door_is_open)

        state = euler_step(
            state,
            ThermalInput(extraction_w=qc, ambient_c=te, door_open=door_is_open),
            parameters,
            dt_s,
        )
        times.append((step + 1) * dt_s)
        states.append(state)

    final_is_on = update_thermostat(is_on, state.air_c, thermostat)
    extractions.append(thermostat.extraction_w if final_is_on else 0.0)
    doors.append(door_at(duration_s))

    return OperationResult(
        times_s=tuple(times),
        states=tuple(states),
        extraction_w=tuple(extractions),
        door_open=tuple(doors),
        openings=ordered_openings,
    )
