import unittest
from studio.deformation.weights import normalize,redistribute,segment_weights
class WeightTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize({'b':2,'a':2}),{'a':.5,'b':.5})
    def test_limit(self):
        self.assertEqual(len(normalize({str(i):i+1 for i in range(9)})),4)
    def test_redistribution(self):
        w=redistribute({'arm':1},'arm',{'twist':1},.4)
        self.assertAlmostEqual(w['arm'],.6);self.assertAlmostEqual(sum(w.values()),1)
    def test_segments(self):
        for n in (1,2,3,6):
            for i in range(101):
                self.assertAlmostEqual(sum(segment_weights(i/100,n).values()),1)
    def test_invalid(self):
        for w in ({},{'a':-1},{'a':float('nan')}):
            with self.assertRaises(ValueError):normalize(w)
