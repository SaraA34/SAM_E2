# Guía de inicio: Examen 2 - Gemelo digital e incertidumbre

Esta guía convierte el enunciado y la separata en una ruta de trabajo verificable. No contiene implementación del modelo: esa se aprobará y construirá por etapas. El repositorio debe permanecer trazable para que cada integrante pueda explicar qué se hizo, por qué y cómo se comprobó.

## 1. Alcance y reglas de entrega

- Fecha límite: 9 de diciembre de 2026, 8:00 a. m. (Colombia).
- Un único repositorio para los dos exámenes; ramas obligatorias `examen-2` y `examen-3`.
- La entrega actual se hace desde `examen-2`; guardar el enlace de la rama y el SHA del commit entregado.
- Informe: PDF de hasta cinco páginas, sin código, con metodología, experimentos, resultados y conclusiones.
- Video: máximo diez minutos, no listado en YouTube desde cuenta institucional, mostrando decisiones, pruebas, errores y correcciones. Todos los integrantes aparecen y explican sus aportes.
- Conservar código, configuración, semillas, datos o sus generadores, e instrucciones de ejecución.
- La IA y bibliotecas están permitidas si se declaran, se verifican los resultados y el grupo puede explicar el trabajo.

## 2. Conceptos que no se deben confundir

| Concepto | Valor / definición | Uso |
|---|---|---|
| Consigna de aire | -25 °C | Valor central que persigue el termostato. |
| Banda del termostato | [-26, -24] °C | Enciende extracción en -24 °C o más; la apaga en -26 °C o menos. |
| Rango admisible del producto | [-50, -15] °C | Rango térmico de `Tp`, distinto de la banda de control. |
| Meta metrológica | intervalo nominal 95 % con ancho total <= 2 °C | Se evalúa en operación estable; no es la temperatura ni la banda. |
| Extracción `qc` | 0 o 250 W | Flujo térmico extraído, no potencia eléctrica del compresor. |

## 3. Mapa técnico completo

1. **Gemelo térmico puro.** Implementar solamente los balances de energía, sin termostato, puerta, sensores, tolerancias ni ruido. Verificar que respeta la física y que converge al reducir el paso de integración.
2. **Operación térmica.** Agregar termostato ideal, fuga por sello y aperturas: primero una apertura manual de 60 s a la hora 2, y después eventos aleatorios.
3. **Cadena de medición.** Añadir un componente por vez: RTD ideal, NTC, medición de pared, acondicionamiento, ADC, tolerancias y ruido. Calibrar con baños virtuales y reservar baños distintos para validar.
4. **Incertidumbre.** Documentar cada fuente, su distribución, unidad y cuándo se sortea. Comparar propagación analítica local y Monte Carlo en estado estable.
5. **Experimentos.** Comparar sello nominal, fuga duplicada y mejora de medición usando exactamente las mismas realizaciones aleatorias. Estudiar la convergencia de Monte Carlo y una falla de refrigeración de dos horas desde la hora 4.
6. **Validación y decisión.** Con semillas de prueba separadas, informar sesgo, RMSE, ancho y cobertura 95 % por canal y condición; calcular excursiones, recuperación y una recomendación basada en resultados.

## 4. Paso 1 aprobado para iniciar: gemelo térmico básico y determinista

### 4.1 Objetivo estricto

Construir un modelo de tres temperaturas concentradas, determinista y en estado puro. Su única función será evolucionar el estado físico ante una extracción térmica `qc` y una temperatura ambiente `Te` definidas por el experimento.

En esta etapa quedan **fuera**: sensores RTD/NTC, ADC, ruido, sesgos, tolerancias, termostato, puerta, aperturas, Monte Carlo, calibración y estimadores.

### 4.2 Estados, entradas y parámetros

Usar el estado, en °C,

`x = [Ta, Tp, Tw]^T`

donde `Ta` es aire interior, `Tp` la temperatura del medicamento y `Tw` la temperatura de las paredes. Las entradas son `u = [qc, Te]^T`: extracción térmica en W y ambiente en °C. Las diferencias de temperatura pueden calcularse indistintamente en °C o K.

Parámetros nominales de la separata:

| Parámetro | Valor | Unidad | Interpretación |
|---|---:|---|---|
| `Ca` | 6 000 | J/K | Capacidad térmica del aire. |
| `Cp` | 60 000 | J/K | Capacidad térmica del producto. |
| `Cw` | 30 000 | J/K | Capacidad térmica de las paredes. |
| `Gaw` | 8 | W/K | Intercambio aire-pared. |
| `Gap` | 3 | W/K | Intercambio aire-producto. |
| `Gwe` | 0.8 | W/K | Intercambio pared-ambiente. |
| `Gs` | 0.15 | W/K | Infiltración por sello cerrado. |
| `Gd` | 12 | W/K | Intercambio adicional de puerta abierta; no se usa aún. |
| `Te` | 25 | °C | Ambiente nominal. |
| `x0` | [-25, -25, -20.45]^T | °C | Estado inicial nominal. |

### 4.3 Física que debe representar

Con puerta cerrada (`d = 0`), la infiltración se reduce a `Gs`. Los balances suministrados son:

- aire: recibe/intercambia calor con pared, producto y ambiente por sello, y pierde `qc` por refrigeración;
- producto: solo intercambia con el aire;
- pared: intercambia con ambiente y aire.

Antes de codificar, comprobar dimensionalmente cada término: una conductancia (W/K) multiplicada por una diferencia de temperatura (K) produce W; al dividir por capacidad (J/K), se obtiene K/s. La extracción debe entrar con signo negativo en el balance del aire, pues `qc >= 0` extrae energía.

### 4.4 Decisiones de diseño que se propondrán antes de programar

1. Separar parámetros, estado inicial, entradas y simulación; no fijar valores dentro del integrador.
2. Comenzar con integración Euler explícita a 1 s para que el balance sea transparente; repetir cada prueba a 0.5 s para evaluar convergencia. Una mejora posterior a RK4 o a discretización exacta deberá justificarse y compararse, no sustituir silenciosamente la primera versión.
3. Mantener las unidades explícitas en nombres, documentación y gráficas: segundos, W, W/K, J/K y °C.
4. Hacer que `qc(t)` y `Te(t)` sean entradas definidas por el experimento, aunque inicialmente sean constantes. Así no se mezcla el modelo físico con el termostato futuro.
5. Devolver la serie temporal completa de `Ta`, `Tp` y `Tw`, no solo el último punto; las verificaciones y gráficas usan trayectorias.

### 4.5 Pruebas físicas mínimas, en este orden

No se añadirá una característica nueva hasta que la prueba correspondiente sea clara y reproducible.

1. **Equilibrio:** fijar las tres temperaturas iguales a `Te` y `qc = 0`. Las derivadas deben ser cero (salvo precisión numérica) y el estado no debe cambiar.
2. **Calentamiento sin extracción:** partir de temperaturas interiores menores que `Te`, usar `qc = 0` y puerta cerrada. El sistema debe calentarse y tender al ambiente.
3. **Efecto de la extracción:** repetir una condición idéntica con una extracción positiva. El aire debe enfriarse más que con `qc = 0`; al aumentar `qc`, el enfriamiento debe aumentar.
4. **Retraso del producto:** ante un cambio de extracción, `Ta` debe responder antes que `Tp`. Esto se verifica comparando las curvas y sus pendientes iniciales, no solo sus valores finales.
5. **Convergencia numérica:** repetir las pruebas 2 a 4 con pasos de 1 s y 0.5 s sobre el mismo horizonte. Comparar los estados a los mismos instantes y definir una tolerancia antes de declarar que 1 s es suficiente.

Una vez superadas estas pruebas, etiquetar o documentar la primera versión comprobada. Esa evidencia alimentará el video y el informe.

## 5. Plan de archivos propuesto (aún no crear código)

Cuando se autorice la implementación, usar una estructura pequeña y separada por responsabilidad: una ubicación para el modelo térmico, otra para configuración/escenarios, otra para pruebas y otra para resultados reproducibles. La guía de ejecución deberá indicar creación del entorno, instalación exacta de dependencias y el comando de cada experimento. Las semillas, condiciones iniciales y paso temporal deberán versionarse como configuración legible, nunca quedar solo en una gráfica.

## 6. Trazabilidad de Git desde el inicio

1. Trabajar el examen actual en `examen-2`.
2. Antes de cada cambio significativo, consultar el estado del repositorio.
3. Hacer commits pequeños que expresen una decisión o verificación, por ejemplo: infraestructura, modelo puro, prueba de equilibrio, validación de convergencia. No mezclar sensores o ruido con el primer commit del modelo.
4. Usar mensajes que indiquen propósito y evidencia, no solo “cambios”.
5. Mantener `examen-3` para los estimadores posteriores; no mover allí el desarrollo actual.
6. Al entregar, guardar el SHA exacto de `examen-2`, enlazar esa rama y comprobar que desde un clon limpio se pueden reproducir las figuras/resultados declarados.

## 7. Lista de control antes de pasar al Paso 2

- [ ] Los tres balances coinciden con la separata y las unidades fueron revisadas.
- [ ] Equilibrio con temperaturas iguales al ambiente y `qc = 0`.
- [ ] Calentamiento al apagar extracción.
- [ ] Mayor enfriamiento con mayor extracción.
- [ ] Retraso observable del producto frente al aire.
- [ ] Comparación documentada entre 1 s y 0.5 s.
- [ ] Parámetros, condiciones iniciales, horizonte y pasos están registrados.
- [ ] La primera versión física comprobada está en un commit identificable.
- [ ] No se ha introducido aún medición, ruido, puerta ni termostato.

## 8. Información de referencia utilizada

- `Enunciado_Examen_2_SAM_2026_2.pdf`: ruta técnica, entregables y criterios de operación.
- `Separata_modelo_congelador_SAM_2026_2.pdf`: balances, parámetros, discretización, mediciones e incertidumbre.
- `Proyecto tutorial Congelador.txt`: resumen de entregables y rama de entrega.
