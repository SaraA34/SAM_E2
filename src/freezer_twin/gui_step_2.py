"""Interfaz gráfica para explorar la operación térmica del Paso 2."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import sv_ttk

from .model import ThermalParameters, ThermalState
from .operation import (
    DoorOpening,
    generate_random_door_openings,
    simulate_operation,
)


class StepTwoApp(ttk.Frame):
    """Ventana para simular termostato ideal, fuga por sello y aperturas de puerta."""

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=16)
        self.master = master
        self.grid(sticky="nsew")
        self.master.columnconfigure(0, weight=1)
        self.master.rowconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        self.values = {
            "air": tk.StringVar(value="-25"),
            "product": tk.StringVar(value="-25"),
            "wall": tk.StringVar(value="-20.45"),
            "ambient": tk.StringVar(value="25"),
            "gs": tk.StringVar(value="0.15"),
            "duration": tk.StringVar(value="12"),
            "dt": tk.StringVar(value="1"),
            "seed": tk.StringVar(value="101"),
        }
        self.mode = tk.StringVar(value="manual")
        self.compare_closed = tk.BooleanVar(value=True)
        self.result_text = tk.StringVar(value="Ejecute una simulación para ver los resultados.")

        self._build_header()
        self._build_controls()
        self._build_plot()
        self._build_summary()
        self.run_simulation()

    def _build_header(self) -> None:
        header = ttk.Frame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        ttk.Label(header, text="Operación térmica del congelador", style="Title.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            header,
            text="Paso 2 · Termostato ideal [-26, -24] °C · Fuga por sello · Aperturas de puerta",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

    def _build_controls(self) -> None:
        controls = ttk.LabelFrame(self, text="Escenario", padding=12)
        controls.grid(row=1, column=0, sticky="nsw", padx=(0, 14))

        fields = (
            ("Aire inicial, Ta (°C)", "air"),
            ("Producto inicial, Tp (°C)", "product"),
            ("Pared inicial, Tw (°C)", "wall"),
            ("Ambiente, Te (°C)", "ambient"),
            ("Fuga sello, Gs (W/K)", "gs"),
            ("Horizonte (h)", "duration"),
            ("Paso, dt (s)", "dt"),
            ("Semilla aleatoria", "seed"),
        )
        for row, (label, key) in enumerate(fields):
            ttk.Label(controls, text=label).grid(row=row, column=0, sticky="w", pady=4)
            ttk.Entry(controls, textvariable=self.values[key], width=12).grid(
                row=row, column=1, sticky="ew", padx=(12, 0), pady=4
            )

        base_row = len(fields)
        ttk.Separator(controls).grid(row=base_row, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(controls, text="Modo de puerta").grid(
            row=base_row + 1, column=0, columnspan=2, sticky="w"
        )
        modes = (
            ("Puerta cerrada", "closed"),
            ("Apertura manual (60 s @ 2 h)", "manual"),
            ("Aperturas aleatorias (0.5/h)", "random"),
        )
        for offset, (label, value) in enumerate(modes):
            ttk.Radiobutton(
                controls,
                text=label,
                value=value,
                variable=self.mode,
                command=self.run_simulation,
            ).grid(row=base_row + 2 + offset, column=0, columnspan=2, sticky="w", pady=2)

        ttk.Checkbutton(
            controls,
            text="Comparar con puerta cerrada",
            variable=self.compare_closed,
            command=self.run_simulation,
        ).grid(row=base_row + 5, column=0, columnspan=2, sticky="w", pady=(8, 0))

        actions = ttk.Frame(controls)
        actions.grid(row=base_row + 6, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        ttk.Button(actions, text="Simular", command=self.run_simulation, style="Accent.TButton").pack(
            side="left"
        )
        ttk.Button(actions, text="Restablecer", command=self.reset_defaults).pack(side="left", padx=8)

    def _build_plot(self) -> None:
        plot_frame = ttk.LabelFrame(self, text="Evolución térmica y actuación", padding=6)
        plot_frame.grid(row=1, column=1, sticky="nsew")
        plot_frame.columnconfigure(0, weight=1)
        plot_frame.rowconfigure(0, weight=1)

        self.figure = Figure(figsize=(8.6, 5.8), dpi=100)
        self.axis_temp, self.axis_act = self.figure.subplots(
            2, 1, sharex=True, gridspec_kw={"height_ratios": [3, 1]}
        )
        self.canvas = FigureCanvasTkAgg(self.figure, master=plot_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

    def _build_summary(self) -> None:
        summary = ttk.LabelFrame(self, text="Resultado operativo", padding=12)
        summary.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        ttk.Label(summary, textvariable=self.result_text, justify="left").grid(
            row=0, column=0, sticky="w"
        )

    def reset_defaults(self) -> None:
        defaults = {
            "air": "-25",
            "product": "-25",
            "wall": "-20.45",
            "ambient": "25",
            "gs": "0.15",
            "duration": "12",
            "dt": "1",
            "seed": "101",
        }
        for key, value in defaults.items():
            self.values[key].set(value)
        self.mode.set("manual")
        self.compare_closed.set(True)
        self.run_simulation()

    def run_simulation(self) -> None:
        try:
            initial = ThermalState(
                air_c=float(self.values["air"].get()),
                product_c=float(self.values["product"].get()),
                wall_c=float(self.values["wall"].get()),
            )
            ambient_c = float(self.values["ambient"].get())
            gs_w_per_k = float(self.values["gs"].get())
            duration_s = float(self.values["duration"].get()) * 3_600.0
            dt_s = float(self.values["dt"].get())
            seed = int(self.values["seed"].get())
            parameters = ThermalParameters(gs_w_per_k=gs_w_per_k)

            selected_mode = self.mode.get()
            if selected_mode == "closed":
                openings: tuple[DoorOpening, ...] = ()
            elif selected_mode == "manual":
                openings = (DoorOpening(start_s=2 * 3_600.0, duration_s=60.0),)
            else:
                openings = generate_random_door_openings(duration_s, seed=seed)

            result = simulate_operation(
                initial,
                parameters,
                duration_s,
                dt_s,
                ambient_c=ambient_c,
                openings=openings,
            )
            closed_result = (
                simulate_operation(
                    initial,
                    parameters,
                    duration_s,
                    dt_s,
                    ambient_c=ambient_c,
                )
                if self.compare_closed.get() and selected_mode != "closed"
                else None
            )
        except (ValueError, tk.TclError) as error:
            messagebox.showerror("Escenario inválido", str(error), parent=self.master)
            return

        times_h = [time_s / 3_600.0 for time_s in result.times_s]
        air = [state.air_c for state in result.states]
        product = [state.product_c for state in result.states]
        wall = [state.wall_c for state in result.states]

        self.axis_temp.clear()
        self.axis_act.clear()

        self.axis_temp.axhspan(-26.0, -24.0, color="#1f77b4", alpha=0.08, label="Banda [-26, -24] °C")
        for idx, opening in enumerate(result.openings):
            self.axis_temp.axvspan(
                opening.start_s / 3_600.0,
                opening.end_s / 3_600.0,
                color="#d62728",
                alpha=0.18,
                label="Puerta abierta" if idx == 0 else None,
            )

        if closed_result is not None:
            closed_air = [state.air_c for state in closed_result.states]
            self.axis_temp.plot(
                times_h,
                closed_air,
                label="Aire (puerta cerrada)",
                color="#7f7f7f",
                linestyle="--",
                linewidth=1.3,
            )

        self.axis_temp.plot(times_h, air, label="Aire (Ta)", color="#1f77b4", linewidth=1.8)
        self.axis_temp.plot(times_h, product, label="Producto (Tp)", color="#ff7f0e", linewidth=2.0)
        self.axis_temp.plot(times_h, wall, label="Pared (Tw)", color="#2ca02c", linewidth=1.5)
        self.axis_temp.set_ylabel("Temperatura (°C)")
        self.axis_temp.set_title("Operación térmica con termostato ideal y puerta")
        self.axis_temp.grid(True, alpha=0.25)
        self.axis_temp.legend(loc="upper right", ncol=2, fontsize=8)

        self.axis_act.step(times_h, result.extraction_w, where="post", color="#1f77b4", label="qc (W)")
        self.axis_act.set_xlabel("Tiempo (h)")
        self.axis_act.set_ylabel("qc (W)")
        self.axis_act.set_ylim(-15.0, 280.0)
        self.axis_act.grid(True, alpha=0.25)

        self.figure.tight_layout()
        self.canvas.draw()

        summary_lines = [
            f"Ta: [{result.min_air_c:.3f}, {result.max_air_c:.3f}] °C  |  "
            f"Tp: [{result.min_product_c:.3f}, {result.max_product_c:.3f}] °C  |  "
            f"Ciclo compresor: {result.duty_cycle * 100:.1f} %  |  "
            f"Aperturas: {len(result.openings)}",
        ]
        if closed_result is not None:
            peak_diff = result.max_air_c - closed_result.max_air_c
            summary_lines.append(
                f"Comparación vs puerta cerrada: ΔTa_max = {peak_diff:+.3f} °C  |  "
                f"Δciclo = {(result.duty_cycle - closed_result.duty_cycle) * 100:+.2f} pp"
            )
        self.result_text.set("\n".join(summary_lines))


def launch() -> None:
    root = tk.Tk()
    root.title("Gemelo digital - Paso 2: Operación térmica")
    root.geometry("1180x740")
    sv_ttk.set_theme("light")
    StepTwoApp(root)
    root.mainloop()
