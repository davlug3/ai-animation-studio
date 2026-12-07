import json
import tempfile
import unittest
from pathlib import Path

from studio import release as release_manifest
from studio.package import verify_package
from studio.reel import qa_report


def complete_release(outputs=True):
    manifest = release_manifest.new_release(
        "Original test reel",
        assets=[{"id": "bg", "kind": "procedural", "license": "original", "source": "procedural"}],
        audio=[
            {"id": "voiceover-1", "kind": "voiceover", "license": "original",
             "consent": "script-provided", "source": "voiceover.wav"},
            {"id": "music-1", "kind": "music", "license": "cc0", "consent": "approved",
             "source": "music.wav"},
        ],
        third_party=[{"name": "Font", "license": "licensed", "source": "vendor"}],
        ai_disclosure=False,
        reviewer="Reviewer Name",
        rights_approval="approved",
        voice_consent_approval="approved",
        music_approval="approved",
    )
    if outputs:
        manifest["outputs"] = [{"path": "production.mp4", "sha256": "a" * 64, "bytes": 10}]
    return manifest


class ReleaseGateTests(unittest.TestCase):
    def test_complete_manifest_passes(self):
        report = release_manifest.evaluate_release(complete_release())
        self.assertEqual(report["release_gate"], "pass", report["blockers"])
        self.assertTrue(report["checks"]["assets"])
        self.assertTrue(report["checks"]["audio"])
        self.assertTrue(report["checks"]["third_party"])

    def test_defaults_block_publication(self):
        manifest = release_manifest.new_release(
            "Draft",
            audio=[{"id": "voiceover-1", "kind": "voiceover", "license": "pending", "consent": "pending"}],
        )
        report = release_manifest.evaluate_release(manifest)
        self.assertEqual(report["release_gate"], "fail")
        codes = {item["code"] for item in report["blockers"]}
        self.assertIn("disclosure", codes)
        self.assertIn("rights_approval", codes)
        self.assertIn("audio_rights", codes)
        self.assertIn("outputs", codes)

    def test_missing_voice_consent_blocks(self):
        manifest = complete_release()
        manifest["audio"][0]["consent"] = "pending"
        report = release_manifest.evaluate_release(manifest)
        self.assertEqual(report["release_gate"], "fail")
        self.assertTrue(any(item["code"] == "audio_rights" for item in report["blockers"]))

    def test_music_requires_approval(self):
        manifest = complete_release()
        manifest["approvals"]["music"] = "pending"
        report = release_manifest.evaluate_release(manifest)
        self.assertEqual(report["release_gate"], "fail")
        self.assertTrue(any("music" in item["message"] for item in report["blockers"]))

    def test_third_party_without_source_blocks(self):
        manifest = complete_release()
        manifest["third_party"] = [{"name": "Clip", "license": "licensed"}]
        report = release_manifest.evaluate_release(manifest)
        self.assertEqual(report["release_gate"], "fail")
        self.assertTrue(any(item["code"] == "third_party" for item in report["blockers"]))

    def test_unchecksummed_output_blocks(self):
        manifest = complete_release(outputs=False)
        manifest["outputs"] = [{"path": "production.mp4", "sha256": None}]
        report = release_manifest.evaluate_release(manifest)
        self.assertEqual(report["release_gate"], "fail")
        self.assertTrue(any(item["code"] in ("output", "outputs") for item in report["blockers"]))

    def test_disclosure_text_required_when_disclosed(self):
        manifest = complete_release()
        manifest["work"]["ai_disclosure"] = True
        report = release_manifest.evaluate_release(manifest)
        self.assertEqual(report["release_gate"], "fail")
        self.assertTrue(any(item["code"] == "disclosure_text" for item in report["blockers"]))
        manifest["work"]["disclosure_text"] = "AI-assisted imagery and synthetic voice."
        self.assertEqual(release_manifest.evaluate_release(manifest)["release_gate"], "pass")

    def test_invalid_approval_state_rejected(self):
        with self.assertRaises(ValueError):
            release_manifest.new_release("x", rights_approval="yes")

    def test_record_outputs_checksums_and_flags_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "production.mp4").write_bytes(b"data")
            manifest = complete_release(outputs=False)
            release_manifest.record_outputs(manifest, [root / "production.mp4", root / "missing.mp4"], root=root)
            entries = {entry["path"]: entry for entry in manifest["outputs"]}
            self.assertEqual(len(entries["production.mp4"]["sha256"]), 64)
            self.assertIsNone(entries["missing.mp4"]["sha256"])
            self.assertEqual(release_manifest.evaluate_release(manifest)["release_gate"], "fail")

    def test_qa_report_includes_release_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            script = {"beats": [], "total_seconds": 1.0}
            qa = qa_report(out, script, "draft", release=complete_release())
            self.assertEqual(qa["release_gate"], "pass")
            self.assertTrue((out / "qa_report.json").is_file())
            self.assertFalse(qa["ready_to_publish"])
            blocked = qa_report(out, script, "draft", release=release_manifest.new_release("x"))
            self.assertEqual(blocked["release_gate"], "fail")
            self.assertTrue(blocked["release_blockers"])


class PackageReleaseTests(unittest.TestCase):
    def _bundle(self, root: Path, release):
        (root / "payload.txt").write_text("hello\n")
        if release is not None:
            (root / "release.json").write_text(json.dumps(release) + "\n")
        files = [
            {"path": path.relative_to(root).as_posix(),
             "sha256": release_manifest.sha256(path)}
            for path in sorted(root.rglob("*")) if path.is_file() and path.name != "manifest.json"
        ]
        (root / "manifest.json").write_text(json.dumps({"schema_version": 1, "files": files}) + "\n")

    def test_package_without_release_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._bundle(root, None)
            result = verify_package(root)
            self.assertEqual(result["release_gate"], "missing")
            with self.assertRaisesRegex(ValueError, "release gate"):
                verify_package(root, require_release=True)

    def test_package_release_gate_follows_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._bundle(root, complete_release())
            self.assertEqual(verify_package(root, require_release=True)["release_gate"], "pass")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._bundle(root, release_manifest.new_release("draft"))
            self.assertEqual(verify_package(root)["release_gate"], "fail")
            with self.assertRaises(ValueError):
                verify_package(root, require_release=True)

    def test_tampered_release_output_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = complete_release()
            manifest["outputs"] = [{"path": "payload.txt", "sha256": "b" * 64, "bytes": 6}]
            self._bundle(root, manifest)
            with self.assertRaisesRegex(ValueError, "Release output checksum"):
                verify_package(root)


if __name__ == "__main__":
    unittest.main()
