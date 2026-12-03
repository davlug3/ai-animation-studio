import unittest
from studio.capabilities import describe,require_capabilities
class CapabilityTests(unittest.TestCase):
    def test_supported(self):
        require_capabilities(["geometry.primitives","render.cycles"])
    def test_unknown(self):
        for name in ("unknown","physics.simulation"):
            with self.assertRaisesRegex(ValueError,"Unsupported capability"):
                require_capabilities([name])
    def test_schemas(self):
        self.assertEqual(describe()["schema_version"],2)
        self.assertEqual(set(describe()["schemas"]),{"production","assets"})
