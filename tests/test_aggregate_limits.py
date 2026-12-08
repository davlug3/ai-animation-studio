import tempfile
import unittest
from pathlib import Path
from studio.aggregate_limits import directory_bytes

class AggregateTests(unittest.TestCase):
    def test_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"a").write_bytes(b"123")
            (root/"sub").mkdir()
            (root/"sub/b").write_bytes(b"4567")
            self.assertEqual(directory_bytes(root),7)
