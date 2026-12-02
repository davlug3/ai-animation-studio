import math
import unittest
from studio.facial import pulse,blink,gaze,falloff,smoothstep

class FacialWaveTests(unittest.TestCase):
    def test_pulse(self):
        self.assertEqual(pulse(10,10,5),1)
        self.assertEqual(pulse(4,10,5),0)
        self.assertEqual(pulse(16,10,5),0)
        self.assertAlmostEqual(pulse(7.5,10,5),.5)
    def test_blink(self):
        self.assertEqual(blink(1,28,5,1),0)
        self.assertGreater(blink(3,28,5,1),.5)
        self.assertEqual(blink(6,28,5,1),0)
        self.assertEqual(blink(29,28,5,1),0)
    def test_gaze(self):
        x,y=gaze(1,60,6)
        self.assertAlmostEqual(x,0)
        self.assertLessEqual(max(abs(x),abs(y)),6)
        x,y=gaze(16,60,6)
        self.assertAlmostEqual(x,6)
    def test_falloff(self):
        self.assertEqual(falloff(0,0,1),1)
        self.assertAlmostEqual(falloff(1,0,1),math.exp(-1))
    def test_invalid(self):
        for call in (lambda:blink(1,0,5),lambda:blink(1,28,28),lambda:gaze(1,0,6),lambda:falloff(0,0,0)):
            with self.assertRaises(ValueError):call()

if __name__=='__main__':unittest.main()
