"""Modelo térmico concentrado, sin instrumentación ni operación automática.

Implementa los balances de la separata con la puerta permanentemente cerrada.
Por tanto, la infiltración es solamente Gs y no aparecen Gd ni d(t).
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose, isfinite
from typing import Callable


@dataclass(frozen=True)
class ThermalParameters:
    """Parámetros térmicos nominales con unidades del SI."""

    ca_j_per_k: float = 6_000.0
    cp_j_per_k: float = 60_000.0
    cw_j_per_k: float = 30_000.0
    gaw_w_per_k: float = 8.0
    gap_w_per_k: float = 3.0
    gwe_w_per_k: float = 0.8
    gs_w_per_k: float = 0.15
    gd_w_per_k: float = 12.0

    def __post_init__(self) -> None:
        if any(value <= 0.0 for value in self.__dict__.values()):
            raise ValueError("Capacidades y conductancias deben ser positivas.")


@dataclass(frozen=True)
class ThermalState:
    """Temperaturas concentradas del aire, producto y pared, en grados Celsius."""

    air_c: float
    product_c: float
    wall_c: float

    def __post_init__(self) -> None:
        if not all(isfinite(value) for value in self.__dict__.values()):
            raise ValueError("Las temperaturas deben ser números finitos.")


@dataclass(frozen=True)
class ThermalInput:
    """Entradas exógenas: extracción térmica (W), ambiente (°C) y puerta."""

    extraction_w: float
    ambient_c: float
    door_open: bool = False

    def __post_init__(self) -> None:
        if self.extraction_w < 0.0:
            raise ValueError("La extracción térmica qc debe ser mayor o igual que cero.")
        if not isfinite(self.extraction_w) or not isfinite(self.ambient_c):
            raise ValueError("Las entradas deben ser números finitos.")


@dataclass(frozen=True)
class SimulationResult:
    """Serie temporal completa producida por una simulación determinista."""

    times_s: tuple[float, ...]
    states: tuple[ThermalState, ...]

    @property
    def final_state(self) -> ThermalState:
        return self.states[-1]


InputFunction = Callable[[float], ThermalInput]


def thermal_derivatives(
    state: ThermalState,
    inputs: ThermalInput,
    parameters: ThermalParameters,
) -> ThermalState:
    """Calcula [dTa/dt, dTp/dt, dTw/dt] en °C/s.

    Los términos siguen directamente los balances de energía de la separata:
    Ca*dTa/dt = Gaw*(Tw-Ta) + Gap*(Tp-Ta) + [Gs + Gd*d(t)]*(Te-Ta) - qc
    Cp*dTp/dt = Gap*(Ta-Tp)
    Cw*dTw/dt = Gwe*(Te-Tw) + Gaw*(Ta-Tw)
    """

    ta, tp, tw = state.air_c, state.product_c, state.wall_c
    qc, te = inputs.extraction_w, inputs.ambient_c
    p = parameters
    infiltration_w_per_k = p.gs_w_per_k + (p.gd_w_per_k if inputs.door_open else 0.0)

    air_rate = (
        p.gaw_w_per_k * (tw - ta)
        + p.gap_w_per_k * (tp - ta)
        + infiltration_w_per_k * (te - ta)
        - qc
    ) / p.ca_j_per_k
    product_rate = p.gap_w_per_k * (ta - tp) / p.cp_j_per_k
    wall_rate = (
        p.gwe_w_per_k * (te - tw) + p.gaw_w_per_k * (ta - tw)
    ) / p.cw_j_per_k
    return ThermalState(air_rate, product_rate, wall_rate)


def euler_step(
    state: ThermalState,
    inputs: ThermalInput,
    parameters: ThermalParameters,
    dt_s: float,
) -> ThermalState:
    """Avanza un paso de Euler explícito con entradas constantes en el paso."""

    if not isfinite(dt_s) or dt_s <= 0.0:
        raise ValueError("El paso de integración debe ser positivo y finito.")

    rate = thermal_derivatives(state, inputs, parameters)
    return ThermalState(
        air_c=state.air_c + dt_s * rate.air_c,
        product_c=state.product_c + dt_s * rate.product_c,
        wall_c=state.wall_c + dt_s * rate.wall_c,
    )


def simulate(
    initial_state: ThermalState,
    parameters: ThermalParameters,
    duration_s: float,
    dt_s: float,
    input_at: InputFunction,
) -> SimulationResult:
    """Simula el gemelo usando Euler explícito.

    La duración debe ser múltiplo entero del paso: así se comparan trayectorias
    en los mismos instantes al verificar 1 s frente a 0.5 s.
    """

    if not isfinite(duration_s) or duration_s <= 0.0:
        raise ValueError("La duración debe ser positiva y finita.")
    if not isfinite(dt_s) or dt_s <= 0.0:
        raise ValueError("El paso de integración debe ser positivo y finito.")

    number_of_steps = round(duration_s / dt_s)
    if not isclose(number_of_steps * dt_s, duration_s, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("La duración debe ser un múltiplo entero de dt_s.")

    times = [0.0]
    states = [initial_state]
    state = initial_state
    for step in range(number_of_steps):
        time_s = step * dt_s
        state = euler_step(state, input_at(time_s), parameters, dt_s)
        times.append((step + 1) * dt_s)
        states.append(state)

    return SimulationResult(tuple(times), tuple(states))
