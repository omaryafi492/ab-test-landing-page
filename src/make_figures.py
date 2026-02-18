"""Create the PNG charts in reports/figures/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import figures, pipeline  # noqa: E402

if __name__ == "__main__":
    figures.build_all(pipeline.run_all())
    print("Figures written to reports/figures/")
