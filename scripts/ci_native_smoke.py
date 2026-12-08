"""Small CPU render through the durable runtime, not a final production benchmark."""
import json
import shutil
from pathlib import Path
from studio.production_runtime import Runtime
from studio.artifact_integrity import verify

def main():
    root = Path("output/ci-runtime").resolve()
    source = root / "fixture"
    shutil.copytree("benchmarks/d1-two-shot", source)
    spec = json.loads((source / "production.json").read_text())
    spec["resolution"] = [160, 90]
    spec["render"]["samples"] = 2
    for shot in spec["shots"]:
        shot["frames"] = 2
        shot["camera"]["keys"][-1]["frame"] = 2
    (source / "production.json").write_text(json.dumps(spec))
    runtime = Runtime(root)
    revision = runtime.import_native("ci-native", source)
    ids = runtime.submit_native("ci-native", revision)
    job = runtime.run_native_once()
    evidence = Path("output/ci-evidence")
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "job.json").write_text(json.dumps(job, indent=2))
    assert job["id"] == ids["render"] and job["state"] == "complete", job
    result = job["result"]
    assert result["approval"] == "pending"
    assert verify(root / "production-attempts" / result["output"], result["manifest"])

if __name__ == "__main__":
    main()
