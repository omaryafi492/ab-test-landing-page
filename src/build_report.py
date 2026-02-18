"""Build dashboard/ab_test_report.html."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import pipeline, report  # noqa: E402

if __name__ == "__main__":
    print(f"Report written to {report.build_report(pipeline.run_all())}")
