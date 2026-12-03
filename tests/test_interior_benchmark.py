import json
import unittest
from pathlib import Path
from studio.capabilities import require_capabilities
from studio.spec import load_v2

class InteriorBenchmarkTests(unittest.TestCase):
    def test_contract(self):
        root=Path(__file__).resolve().parents[1]/'benchmarks/interior'
        brief=json.loads((root/'brief.json').read_text())
        require_capabilities(brief['required_capabilities'])
        production,catalog=load_v2(root/'production.json')
        self.assertEqual(len(production['shots']),1)
        self.assertGreaterEqual(len(production['scenes'][0]['instances']),7)
        self.assertTrue(all(a['kind']=='procedural' for a in catalog['assets']))
