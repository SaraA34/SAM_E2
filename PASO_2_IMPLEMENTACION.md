# Paso 2 implementado: operación térmica

## Alcance conservado

Esta etapa añade la operación térmica en lazo cerrado sobre el gemelo del Paso 1, manteniendo fuera los sensores RTD/NTC, el ADC, las tolerancias de fabricación, la calibración y el ruido de medición (que pertenecen al Paso 3).

## Qué se agregó

1. **Infiltración por sello y puerta en `model.py`**:
   - `ThermalParameters` incorpora `gd_w_per_k = 12.0` W/K.
   - `ThermalInput` incorpora `door_open: bool = False`.
   - En `thermal_derivatives`, la conductancia de infiltración es `Gs + Gd * d(t)`. Con `door_open=False`, el comportamiento es idéntico al Paso 1.
2. **Termostato ideal y puerta en `operation.py`**:
   - `ThermostatConfig` y `update_thermostat`: banda `[-26, -24] °C` con histéresis, extracción `250 W` al encender (`Ta >= -24 °C`), `0 W` al apagar (`Ta <= -26 °C`), inicialmente apagado.
   - `DoorOpening` y `door_open_from_schedule`: permite definir eventos deterministas, como la apertura manual de `60 s` a la hora `2` (`7200 s`).
   - `generate_random_door_openings`: tiempos de espera exponenciales con tasa `0.5 aperturas/h` y duración uniforme en `[20, 90] s`, iniciando la siguiente espera al cerrar la puerta para evitar solapamientos.
   - `simulate_operation`: integra en lazo cerrado con Euler explícito y devuelve trayectorias de estado, extracción aplicada `qc(t)` y estado de puerta `d(t)`.

## Cómo ejecutar las comprobaciones

Desde la raíz del repositorio:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/verify_step_2.py
```

## Interfaz gráfica del Paso 2

Para inspeccionar visualmente los modos de puerta cerrada, apertura manual de 60 s a la hora 2 y aperturas aleatorias (con comparación superpuesta frente a puerta cerrada):

```bash
.venv/bin/python scripts/run_step_2_gui.py
```
