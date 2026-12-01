import unittest
from pathlib import Path
from studio.__main__ import validate
class SpecTests(unittest.TestCase):
    def test_demo(self): self.assertEqual(len(validate(Path('projects/demo/production.json'))['shots']),2)
if __name__=='__main__': unittest.main()
