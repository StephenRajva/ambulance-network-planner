"""python run_analysis.py [--calls-per-day 70] [--out reports]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ambplan.report import run  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ambulance network planner")
    ap.add_argument("--calls-per-day", type=float, default=70)
    ap.add_argument("--out", default="reports")
    a = ap.parse_args()
    run(Path(a.out), a.calls_per_day)
    print(f"Done. See {a.out}/summary.md")
