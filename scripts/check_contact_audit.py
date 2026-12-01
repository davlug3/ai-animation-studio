"""Enforce flat-ground contact targets on an evaluated motion audit."""
import json
import sys
from pathlib import Path

report=json.loads(Path(sys.argv[1]).read_text())
limits={"ankle_error_mm":2.0,"sole_penetration_mm":2.0,
        "stance_marker_step_mm":2.0,"stance_marker_drift_mm":5.0,
        "stance_marker_height_mm":2.0}
for side,metrics in report["metrics"].items():
    for name,limit in limits.items():
        value=metrics[name]
        if not 0<=value<=limit:
            raise SystemExit(f"FAIL {side} {name}: {value} > {limit}")
print("PASS: flat-ground sole contact gates")
