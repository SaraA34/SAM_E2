"""Abre la visualización interactiva del Paso 2."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freezer_twin.gui_step_2 import launch


if __name__ == "__main__":
    launch()
