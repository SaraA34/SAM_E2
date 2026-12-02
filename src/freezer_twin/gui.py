"""Interfaz gráfica para explorar el gemelo térmico puro del Paso 1."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import sv_ttk

from .model import ThermalInput, ThermalParameters, ThermalState, simulate


class StepOneApp(ttk.Frame):
    """Ventana para ejecutar una simulación determinista y ver sus estados."""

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
            "extraction": tk.StringVar(value="0"),
            "duration": tk.StringVar(value="6"),
            "dt": tk.StringVar(value="1"),
        }
        self.result_text = tk.StringVar(value="Ejecute una simulación para ver los resultados.")

        self._build_header()
        self._build_controls()
        self._build_plot()
        self._build_summary()
        self.run_simulation()

    def _build_header(self) -> None:
        header = ttk.Frame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        ttk.Label(header, text="Gemelo térmico básico", style="Title.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            header,
            text="Paso 1 · Determinista · Puerta cerrada · Sin sensores ni ruido",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

    def _build_controls(self) -> None:
        controls = ttk.LabelFrame(self, text="Escenario", padding=12)
        controls.grid(row=1, column=0, sticky="nsw", padx=(0, 14))

        fields = (
            ("Aire inicial, Ta (°C)", "air"),
            ("Producto inicial, Tp (°C)", "product"),
            ("Pared inicial, Tw (°C)", "wall"),
            ("Ambiente, Te (°C)", "ambient"),
            ("Extracción, qc (W)", "extraction"),
            ("Horizonte (h)", "duration"),
            ("Paso, dt (s)", "dt"),
        )
        for row, (label, key) in enumerate(fields):
            ttk.Label(controls, text=label).grid(row=row, column=0, sticky="w", pady=4)
            ttk.Entry(controls, textvariable=self.values[key], width=14).grid(
                row=row, column=1, sticky="ew", padx=(12, 0), pady=4
            )

        ttk.Separator(controls).grid(row=len(fields), column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(
            controls,
            text=("Parámetros nominales\n"
                  "Ca=6000, Cp=60000, Cw=30000 J/K\n"
                  "Gaw=8, Gap=3, Gwe=0.8, Gs=0.15 W/K"),
            justify="left",
        ).grid(row=len(fields) + 1, column=0, columnspan=2, sticky="w")

        actions = ttk.Frame(controls)
        actions.grid(row=len(fields) + 2, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        ttk.Button(actions, text="Simular", command=self.run_simulation, style="Accent.TButton").pack(
            side="left"
        )
        ttk.Button(actions, text="Restablecer", command=self.reset_defaults).pack(side="left", padx=8)

    def _build_plot(self) -> None:
        plot_frame = ttk.LabelFrame(self, text="Evolución de los estados", padding=6)
        plot_frame.grid(row=1, column=1, sticky="nsew")
        plot_frame.columnconfigure(0, weight=1)
        plot_frame.rowconfigure(0, weight=1)

        self.figure = Figure(figsize=(8.2, 5.2), dpi=100)
        self.axis = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=plot_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

    def _build_summary(self) -> None:
        summary = ttk.LabelFrame(self, text="Resultado y lectura física", padding=12)
        summary.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        ttk.Label(summary, textvariable=self.result_text, justify="left").grid(row=0, column=0, sticky="w")

    def reset_defaults(self) -> None:
        defaults = {
            "air": "-25", "product": "-25", "wall": "-20.45",
            "ambient": "25", "extraction": "0", "duration": "6", "dt": "1",
        }
        for key, value in defaults.items():
            self.values[key].set(value)
        self.run_simulation()

    def run_simulation(self) -> None:
        try:
            initial = ThermalState(
                air_c=float(self.values["air"].get()),
                product_c=float(self.values["product"].get()),
                wall_c=float(self.values["wall"].get()),
            )
            ambient_c = float(self.values["ambient"].get())
            extraction_w = float(self.values["extraction"].get())
            duration_s = float(self.values["duration"].get()) * 3_600.0
            dt_s = float(self.values["dt"].get())
            result = simulate(
                initial,
                ThermalParameters(),
                duration_s,
                dt_s,
                lambda _time_s: ThermalInput(extraction_w, ambient_c),
            )
        except (ValueError, tk.TclError) as error:
            messagebox.showerror("Escenario inválido", str(error), parent=self.master)
            return

        times_h = [time_s / 3_600.0 for time_s in result.times_s]
        air = [state.air_c for state in result.states]
        product = [state.product_c for state in result.states]
        wall = [state.wall_c for state in result.states]

        self.axis.clear()
        self.axis.plot(times_h, air, label="Aire (Ta)", color="#1f77b4", linewidth=2)
        self.axis.plot(times_h, product, label="Producto (Tp)", color="#ff7f0e", linewidth=2)
        self.axis.plot(times_h, wall, label="Pared (Tw)", color="#2ca02c", linewidth=2)
        self.axis.set_xlabel("Tiempo (h)")
        self.axis.set_ylabel("Temperatura (°C)")
        self.axis.set_title("Modelo térmico determinista con puerta cerrada")
        self.axis.grid(True, alpha=0.25)
        self.axis.legend()
        self.figure.tight_layout()
        self.canvas.draw_idle()

        final = result.final_state
        self.result_text.set(
            f"Estados finales: Ta={final.air_c:.2f} °C, "
            f"Tp={final.product_c:.2f} °C, Tw={final.wall_c:.2f} °C.\n"
            f"Escenario: qc={extraction_w:.2f} W, Te={ambient_c:.2f} °C, "
            f"duración={duration_s / 3_600.0:.2f} h, dt={dt_s:.2f} s.\n"
            "La respuesta más lenta de Tp frente a Ta representa la inercia térmica del producto."
        )


def main() -> None:
    root = tk.Tk()
    root.title("SAM E2 · Gemelo térmico · Paso 1")
    root.minsize(980, 680)
    sv_ttk.set_theme("light")
    StepOneApp(root)
    root.mainloop()
