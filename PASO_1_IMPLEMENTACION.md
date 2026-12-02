# Paso 1 implementado: gemelo térmico básico

## Alcance conservado

Esta implementación representa exclusivamente la dinámica térmica determinista con la puerta cerrada. La puerta se fija en `d = 0`, por lo que la infiltración es `Gs`. `Gd` queda deliberadamente fuera de los parámetros del código porque pertenece al Paso 2. Tampoco se incluyen termostato, sensores, acondicionamiento, ADC, calibración, tolerancias, ruido, semillas ni Monte Carlo.

## Correspondencia con la separata

`ThermalState` contiene `[Ta, Tp, Tw]` en °C y `ThermalInput` contiene `[qc, Te]`, en W y °C. `thermal_derivatives` transcribe los tres balances de energía suministrados. En particular, `-qc` aparece solo en el balance del aire: una extracción positiva retira calor. Todas las capacidades se expresan en J/K y conductancias en W/K, por lo que las derivadas resultan en °C/s.

## Método numérico elegido

Se usa Euler explícito con entradas constantes durante cada paso. Se eligió para la primera versión porque cada actualización equivale directamente a “estado anterior más paso por derivada”; así el grupo puede contrastarla con los balances antes de introducir un método más sofisticado. `simulate` exige que el horizonte sea múltiplo exacto de `dt_s`, impidiendo comparar pasos en instantes distintos.

## Cómo ejecutar las comprobaciones

Desde la raíz del repositorio:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/verify_step_1.py
```

Las pruebas comprueban: equilibrio térmico, calentamiento sin extracción, enfriamiento más intenso al activar extracción, retraso del producto y convergencia. Para la comparación `dt = 1 s` contra `dt = 0.5 s`, se declaró antes de aceptar el resultado una diferencia máxima permitida de 0.05 °C, a lo largo de 6 h sin extracción desde el estado inicial nominal.

## Lectura de los resultados

- En equilibrio con las tres temperaturas iguales al ambiente y `qc = 0`, cada diferencia de temperatura es cero; el estado debe quedar invariable.
- Con ambiente a 25 °C y sin extracción, las tres temperaturas iniciales frías aumentan.
- Al comparar el mismo estado inicial durante 30 min, el aire con `qc = 250 W` termina más frío que con `qc = 0 W`.
- Al comenzar una extracción desde temperaturas iguales, el aire cambia primero; el producto inicia con derivada cero porque inicialmente `Ta - Tp = 0`.

El siguiente paso solo podrá añadir termostato, fuga de sello y apertura de puerta después de revisar estas salidas.
