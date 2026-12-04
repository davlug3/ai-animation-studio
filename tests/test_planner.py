import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from studio.planner import compile_project, CommandProvider

class FixtureProvider:
    def __init__(self,response):
        self.response=response
    def generate(self,request):
        return copy.deepcopy(self.response)

class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dest=Path(self.tmp.name)/"project"
        self.response={k:json.loads((Path("benchmarks/product-studio")/(k+".json")).read_text()) for k in ("brief","production","assets")}
        self.prompt=self.response["brief"]["prompt"]

    def test_valid_provider(self):
        compile_project(self.prompt,FixtureProvider(self.response),self.dest)
        self.assertTrue((self.dest/"production.json").is_file())

    def test_wrong_prompt(self):
        with self.assertRaises(ValueError):
            compile_project("different brief",FixtureProvider(self.response),self.dest)
        self.assertFalse(self.dest.exists())

    def test_invalid_spec(self):
        self.response["production"]["resolution"]=[0,0]
        with self.assertRaises(ValueError):
            compile_project(self.prompt,FixtureProvider(self.response),self.dest)
        self.assertFalse(self.dest.exists())

    def test_external_asset_rejected(self):
        self.response["assets"]["assets"][0]["source"]="/tmp/unknown.blend"
        with self.assertRaises(ValueError):
            compile_project(self.prompt,FixtureProvider(self.response),self.dest)

    def test_command_protocol(self):
        provider=CommandProvider([sys.executable,"-c","import sys,json; print(json.dumps(json.load(sys.stdin)))"])
        self.assertEqual(provider.generate({"test":1}),{"test":1})

    def test_external_agent_import(self):
        from studio.planner import ExternalAgentProvider
        compile_project(self.prompt,ExternalAgentProvider(self.response),self.dest)
        self.assertEqual(json.loads((self.dest/"brief.json").read_text())["prompt"],self.prompt)

    def test_external_agent_cli(self):
        import subprocess
        result=subprocess.run([sys.executable,"-m","studio.planner","import",self.prompt,"-","--destination",str(self.dest)],input=json.dumps(self.response),text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue((self.dest/"assets.json").is_file())
