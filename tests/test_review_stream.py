import unittest
from studio.review_stream import byte_range

class RangeTests(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(byte_range(None,100),(0,99))
        self.assertEqual(byte_range("bytes=5-10",100),(5,10))
        self.assertEqual(byte_range("bytes=-10",100),(90,99))
        self.assertEqual(byte_range("bytes=90-",100),(90,99))
        for header in ("bytes=100-","bytes=9-2","bytes=-0","bytes=1-2,3-4"):
            with self.assertRaises(ValueError): byte_range(header,100)
