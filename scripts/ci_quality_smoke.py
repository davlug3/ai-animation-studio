"""Real browser and native CPU corrective-render acceptance (no external provider)."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright, expect
from studio.production_runtime import Runtime
from studio.quality_repair import read_report
from studio.artifact_integrity import verify

def main():
    evidence=Path("output/ci-browser")
    evidence.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="reeler-qa-") as tmp:
        root=Path(tmp)
        source=root/"fixture"
        shutil.copytree("benchmarks/d1-two-shot",source)
        spec=json.loads((source/"production.json").read_text())
        spec["resolution"]=[160,90]
        spec["render"]={"samples":2,"denoise":True}
        # One still frame, deliberately excessive illumination to generate
        # a reproducible exposure finding without fake QA reports.
        shot=spec["shots"][0]
        shot["frames"]=1
        shot["camera"]["keys"]=shot["camera"]["keys"][:1]
        shot["animation"]=[]
        spec["shots"]=[shot]
        for scene in spec["scenes"]:
            scene["world_strength"]=1000000
            for light in scene["lights"]:
                light["power_w"]=1000000
        (source/"production.json").write_text(json.dumps(spec))
        rt=Runtime(root)
        revision=rt.import_native("qa-fixture",source)
        rt.submit_native("qa-fixture",revision)
        baseline=rt.run_native_once(device="CPU")
        assert baseline["state"]=="complete",baseline
        report=read_report(rt,baseline["id"],shot["id"])
        assert report["passed"] and any(i["code"]=="high_exposure_candidate" for i in report["issues"]),report
        with (evidence/"quality-server.log").open("w") as log:
            server=subprocess.Popen([sys.executable,"-m","studio.editor_server","--port","8089"],stdout=log,stderr=log,env={**os.environ,"REELER_OUTPUT_ROOT":tmp})
            try:
                for _ in range(60):
                    try:
                        with urllib.request.urlopen("http://127.0.0.1:8089/workspace",timeout=1):break
                    except OSError:time.sleep(.5)
                else:raise RuntimeError("QA server unavailable")
                with sync_playwright() as p:
                    browser=p.chromium.launch()
                    page=browser.new_page(viewport={"width":1440,"height":1000})
                    errors=[]
                    page.on("pageerror",lambda e:errors.append(str(e)))
                    page.goto("http://127.0.0.1:8089/workspace")
                    page.get_by_role("button",name="Quality",exact=True).click()
                    page.get_by_text("Integrity checks passed",exact=False).wait_for()
                    page.get_by_label("Severity",exact=True).select_option("warning")
                    page.get_by_role("button",name="Inspect frame").first.click()
                    page.get_by_role("img",name="QA evidence frame 1").wait_for()
                    page.wait_for_function("Array.from(document.images).some(i=>i.alt==='QA evidence frame 1'&&i.complete&&i.naturalWidth>0)")
                    page.get_by_role("button",name="Generate corrective proposal").click()
                    apply=page.get_by_role("button",name="Apply corrective revision")
                    expect(apply).to_be_enabled()
                    page.screenshot(path=str(evidence/"qa-proposal.png"))
                    page.once("dialog",lambda d:d.accept())
                    apply.click()
                    page.get_by_role("heading",name="Scene and shot inspector").wait_for()
                    child=rt.projects.get("qa-fixture")["revision"]
                    assert child["parent"]==revision
                    rt.submit_native("qa-fixture",child["id"])
                    candidate=rt.run_native_once(device="CPU")
                    assert candidate["state"]=="complete",candidate
                    assert verify(root/"production-attempts"/baseline["result"]["output"],baseline["result"]["manifest"])
                    page.get_by_role("button",name="Quality",exact=True).click()
                    selector=page.get_by_label("Production and shot")
                    selector.select_option(baseline["id"]+":"+shot["id"]+"/visual-quality.json")
                    page.get_by_label("Candidate render").select_option(candidate["id"],timeout=30000)
                    page.get_by_role("button",name="Compare renders").click()
                    page.get_by_role("img",name="Baseline comparison frame").wait_for()
                    page.get_by_role("img",name="Candidate comparison frame").wait_for()
                    page.wait_for_function("Array.from(document.images).filter(i=>i.alt.endsWith('comparison frame')).every(i=>i.complete&&i.naturalWidth>0)")
                    page.screenshot(path=str(evidence/"qa-comparison.png"))
                    assert not errors,errors
                    browser.close()
            finally:
                server.terminate()
                try:server.wait(timeout=5)
                except subprocess.TimeoutExpired:server.kill();server.wait()

if __name__=="__main__":main()
