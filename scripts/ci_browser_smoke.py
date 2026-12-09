"""Real browser smoke of the existing assisted UI and durable job monitor."""
import json
import os
import tempfile
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    out = Path("output/ci-browser")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="reeler-browser-") as isolated, (out / "server.log").open("w") as log:
        server = subprocess.Popen([sys.executable, "-m", "studio.editor_server", "--port", "8088"], stdout=log, stderr=log, env={**os.environ,"REELER_OUTPUT_ROOT":isolated})
        try:
            for _ in range(60):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:8088/assisted", timeout=1):
                        break
                except OSError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("Server did not become ready")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto("http://127.0.0.1:8088/assisted")
                page.get_by_role("navigation", name="Production workspaces").wait_for()
                page.get_by_role("button", name="Production jobs").click()
                page.get_by_text("Durable native jobs.").wait_for()
                page.screenshot(path=str(out / "desktop.png"))
                page.set_viewport_size({"width": 390, "height": 844})
                page.screenshot(path=str(out / "mobile.png"))
                page.goto("http://127.0.0.1:8088/workspace")
                page.get_by_role("heading",name="Overview",exact=True).wait_for()
                page.get_by_role("button",name="Projects",exact=True).click()
                page.get_by_role("heading",name="Import native project").wait_for()
                page.get_by_label("Source",exact=True).select_option("d1-two-shot")
                page.get_by_label("Project ID",exact=True).fill("ci-workspace")
                page.get_by_role("button",name="Import project").click()
                page.get_by_text("Native project imported.").wait_for()
                page.get_by_role("button",name="Scenes",exact=True).click()
                page.get_by_role("img",name="Scene position proxies").wait_for()
                page.get_by_label("Animation frame",exact=True).fill("2")
                page.get_by_role("button",name="Add camera keyframe",exact=True).click()
                page.get_by_role("button",name="Camera 2",exact=True).wait_for()
                page.get_by_role("button",name="Undo scene edit").click()
                assert page.get_by_role("button",name="Camera 2",exact=True).count()==0
                page.get_by_role("button",name="Redo scene edit").click()
                page.get_by_role("button",name="Camera 2",exact=True).wait_for()
                page.get_by_role("button",name="Undo scene edit").click()
                page.get_by_label("Lens (mm)").fill("55")
                page.get_by_role("button",name="Save revision").click()
                page.get_by_text("New immutable revision saved.").wait_for()
                page.get_by_role("button",name="Queue render",exact=True).click()
                page.get_by_text("Render queued. Start the native worker from the CLI.").wait_for()
                page.get_by_role("button",name="Timeline",exact=True).click()
                page.get_by_text("Total: 4.00 seconds").wait_for()
                page.get_by_role("button",name="Move later",exact=True).first.click()
                page.get_by_role("button",name="Save revision").click()
                page.get_by_text("New immutable revision saved.").wait_for()
                page.screenshot(path=str(out / "workspace-mobile.png"))
                page.set_viewport_size({"width":1440,"height":900})
                page.get_by_role("button",name="Review",exact=True).click()
                page.get_by_text("No completed media yet.").wait_for()
                page.screenshot(path=str(out / "workspace-desktop.png"))
                page.get_by_role("button",name="Assets",exact=True).click()
                page.get_by_label("Asset ID",exact=True).fill("ci-catalog")
                page.get_by_label("Asset title",exact=True).fill("CI reusable catalog")
                page.get_by_role("button",name="Publish selected native catalog").click()
                page.get_by_text("Immutable version published.").wait_for()
                page.get_by_role("button",name="Verify dependency closure").click()
                page.get_by_text("Bundle and dependency hashes verified.").wait_for()
                page.get_by_label("New native project ID",exact=True).fill("ci-reused")
                page.get_by_role("button",name="Reuse catalog as project").click()
                page.wait_for_function("document.querySelector('select[aria-label=Project]').value === 'ci-reused'")
                page.screenshot(path=str(out / "asset-reuse.png"))
                page.get_by_role("button",name="Director",exact=True).click()
                page.get_by_label("Plan ID",exact=True).fill("ci-director")
                page.get_by_label("Production brief",exact=True).fill("A product demonstration")
                page.get_by_role("button",name="Generate planning contract").click()
                page.get_by_text("Planning contract generated.").wait_for()
                plan={"story":"Product demonstration","characters":[],"shots":[{"id":"shot1","frames":720,"scene":"studio","action":"Show product","narration":"","camera":{"size":"wide","angle":"eye level","movement":"static","lens_mm":50},"characters":[],"assets":[],"continuity_in":"start","continuity_out":"end","executor":"native"}],"claims":[],"limitations":[]}
                page.get_by_label("Agent plan JSON",exact=True).fill(json.dumps(plan))
                page.get_by_role("button",name="Validate and save plan").click()
                page.get_by_text("Validated plan revision saved.").wait_for()
                page.get_by_label("Review note",exact=True).fill("Reviewed fixture")
                page.get_by_role("button",name="Approve plan revision").click()
                page.get_by_text("Plan approved. Rendering still requires explicit production authoring.").wait_for()
                with page.expect_response(lambda r:r.url.endswith("/api/production/director/native-request")) as pending:
                    page.get_by_role("button",name="Generate native authoring contract").click()
                result=pending.value
                assert result.ok, (result.status,result.text())
                contract=result.json()
                assert contract["approved_director_plan"]["shots"][0]["id"]=="shot1"
                page.get_by_text("Native authoring contract generated.").wait_for()
                field=page.get_by_role("textbox",name="Native authoring contract",exact=True)
                field.wait_for()
                assert json.loads(field.input_value())["approved_director_plan"]["shots"][0]["frames"]==720
                page.screenshot(path=str(out/"director.png"))
                page.get_by_role("button",name="Editorial",exact=True).click()
                page.get_by_role("heading",name="Editorial timeline",exact=True).wait_for()
                page.get_by_label("Editorial project ID").fill("ci-draft")
                page.get_by_role("button",name="Add video track").click()
                page.get_by_text("video track 3",exact=True).wait_for()
                page.get_by_role("button",name="Undo edit").click()
                assert page.get_by_text("video track 3",exact=True).count()==0
                page.get_by_role("button",name="Redo edit").click()
                page.get_by_text("video track 3",exact=True).wait_for()
                page.reload()
                page.get_by_role("button",name="Editorial",exact=True).click()
                page.get_by_text("Local draft recovered. Save to validate against sources.").wait_for()
                assert page.get_by_label("Editorial project ID").input_value()=="ci-draft"
                page.get_by_text("video track 3",exact=True).wait_for()
                page.get_by_label("Export preset").select_option("vertical-1080")
                assert page.get_by_label("Width",exact=True).input_value()=="1080"
                assert page.get_by_label("Height",exact=True).input_value()=="1920"
                page.get_by_role("button",name="Undo edit").click()
                assert page.get_by_label("Width",exact=True).input_value()=="1280"
                # Exercise drag/drop using a local recovered draft; actual media
                # rendering and waveform analysis are tested by test_editorial.
                page.evaluate("""() => {
                    const key='reeler.editorial.draft.v1';
                    const draft=JSON.parse(localStorage.getItem(key));
                    draft.timeline.tracks[0].clips=[{id:'drag-test',source:{kind:'job',job:'fixture',path:'fixture.mp4'},start:0,in:0,frames:24,fade:0,gain:1}];
                    localStorage.setItem(key,JSON.stringify(draft));
                }""")
                page.reload()
                page.get_by_role("button",name="Editorial",exact=True).click()
                page.get_by_role("button",name="Add caption").click()
                page.get_by_role("textbox",name="Caption text",exact=True).fill("CI caption")
                assert page.get_by_role("textbox",name="Caption text",exact=True).input_value()=="CI caption"
                page.get_by_label("Transition type").select_option("wipeleft")
                target=page.get_by_test_id("editorial-track-2")
                source=page.get_by_test_id("editorial-clip-drag-test")
                source.wait_for(state="visible")
                target.wait_for(state="visible")
                for lane in (page.get_by_test_id("editorial-track-0"),target):
                    assert lane.bounding_box()["width"]>100, lane.bounding_box()
                # Keep both lanes visible during the native HTML5 drag. Moving
                # to an offscreen target can end Chromium's drag prematurely.
                page.set_viewport_size({"width":1440,"height":2200})
                source.scroll_into_view_if_needed()
                target.scroll_into_view_if_needed()
                sb=source.bounding_box();tb=target.bounding_box()
                assert sb and tb and sb["y"]>=0 and tb["y"]>=0 and tb["y"]+tb["height"]<=2200,(sb,tb)
                page.mouse.move(sb["x"]+10,sb["y"]+10)
                page.mouse.down()
                page.mouse.move(sb["x"]+35,sb["y"]+10,steps=8)
                page.mouse.move(tb["x"]+35,tb["y"]+10,steps=20)
                page.mouse.move(tb["x"]+40,tb["y"]+11,steps=3)
                page.mouse.up()
                target.get_by_test_id("editorial-clip-drag-test").wait_for()
                assert page.get_by_test_id("editorial-track-0").get_by_test_id("editorial-clip-drag-test").count()==0
                page.wait_for_function("""() => JSON.parse(localStorage.getItem('reeler.editorial.draft.v1')).timeline.tracks[2].clips.some(c=>c.id==='drag-test')""")
                page.screenshot(path=str(out/"editorial.png"))
                page.goto("http://127.0.0.1:8088/workspace")
                page.get_by_role("button", name="Settings", exact=True).click()
                page.get_by_role("heading", name="Host rendering device").wait_for()
                page.get_by_label("Rendering runtime").wait_for()
                page.get_by_label("Render device").wait_for()
                page.get_by_role("button", name="Detect rendering devices").wait_for()
                # Host-specific GPU acceptance runs only with explicit operator configuration.
                if os.environ.get("REELER_WINDOWS_BLENDER"):
                    page.get_by_label("Rendering runtime").select_option("windows")
                    page.get_by_role("button",name="Detect rendering devices").click()
                    page.get_by_role("status").filter(has_text="OPTIX").wait_for(timeout=120000)
                    page.get_by_label("Render device").select_option("OPTIX")
                    page.get_by_role("button",name="Save rendering preferences").click()
                    page.get_by_text("Saved. Used by the next native worker invocation.").wait_for(timeout=120000)
                    page.reload()
                    page.get_by_role("button",name="Settings",exact=True).click()
                    page.wait_for_function("document.querySelector('[aria-label=\"Render device\"]')?.value === 'OPTIX'")
                    assert page.get_by_label("Rendering runtime").input_value()=="windows"
                # Real media acceptance: save a fixture revision, request the exact compositor
                # through the UI, execute the shared job, then play and seek its verified artifact.
                from studio.production_runtime import Runtime
                from studio.asset_library import AssetLibrary
                from studio.editorial import save
                root=Path(isolated); fixture=root/"media-fixture"; fixture.mkdir()
                subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=160x90:rate=24:duration=2","-c:v","libx264","-pix_fmt","yuv420p",str(fixture/"video.mp4")],check=True,timeout=30)
                subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=2","-c:a","pcm_s16le",str(fixture/"audio.wav")],check=True,timeout=30)
                lib=AssetLibrary(root); rights={"source":"Generated test fixture","author":"CI","license":"CC0-1.0"}
                clips=[]
                for kind,name in (("video","video.mp4"),("audio","audio.wav")):
                    a=lib.publish(fixture,"playback-"+kind,kind,kind,[name],rights)
                    clips.append({"id":kind,"kind":kind,"clips":[{"id":kind+"-clip","source":{"kind":"asset","asset":a["asset"],"version":a["version"],"path":name},"start":0,"in":0,"frames":48,"fade":0,"gain":1}]})
                runtime=Runtime(root)
                save(runtime,"playback-test",{"fps":24,"resolution":[160,90],"tracks":clips})
                page.evaluate("localStorage.removeItem('reeler.editorial.draft.v1')")
                page.reload()
                page.get_by_role("button",name="Editorial",exact=True).click()
                page.once("dialog",lambda d:d.accept())
                page.get_by_label("Open editorial project").select_option("playback-test")
                preview=page.get_by_role("button",name="Render composite preview")
                from playwright.sync_api import expect
                expect(preview).to_be_enabled(timeout=15000)
                preview.click()
                page.get_by_text("Preview: queued",exact=True).wait_for()
                job=runtime.run_shared_once()
                assert job["state"]=="complete",job
                video=page.locator("video")
                video.wait_for(timeout=30000)
                page.wait_for_function("document.querySelector('video')?.readyState >= 2",timeout=30000)
                assert abs(video.evaluate("(v)=>v.duration")-2)<0.05
                video.evaluate("(v)=>{v.currentTime=1;}")
                expect(page.get_by_text("Playback frame 24",exact=True)).to_be_visible(timeout=10000)
                video.evaluate("(v)=>v.play()")
                page.wait_for_function("document.querySelector('video')?.currentTime > 1.15")
                video.evaluate("(v)=>v.pause()")
                media=page.request.get(video.get_attribute("src") if video.get_attribute("src").startswith("http") else "http://127.0.0.1:8088"+video.get_attribute("src"),headers={"Range":"bytes=0-31"})
                assert media.status==206 and len(media.body())==32
                page.screenshot(path=str(out/"editorial-playback.png"))
                assert not errors, errors
                browser.close()
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()

if __name__ == "__main__":
    main()
