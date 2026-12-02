"""Gemelo térmico determinista del congelador.

Esta primera versión contiene únicamente los balances térmicos del Paso 1.
"""

from .model import (
    SimulationResult,
    ThermalInput,
    ThermalParameters,
    ThermalState,
    euler_step,
    simulate,
    thermal_derivatives,
)

__all__ = [
    "SimulationResult",
    "ThermalInput",
    "ThermalParameters",
    "ThermalState",
    "euler_step",
    "simulate",
    "thermal_derivatives",
]
