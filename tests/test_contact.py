import unittest,math
from studio.contact import knee_geometry,transition_weight

class ContactTests(unittest.TestCase):
    def test_leg_lengths(self):
        for d in (.1,.3,.6,.8):
            a,h=knee_geometry(d,.42,.39)
            self.assertAlmostEqual(math.hypot(a,h),.42)
            self.assertAlmostEqual(math.hypot(d-a,h),.39)
    def test_reach(self):
        for d in (.01,.82):
            with self.assertRaises(ValueError):knee_geometry(d,.42,.39)
    def test_transition(self):
        self.assertEqual(transition_weight(0,3),1)
        self.assertEqual(transition_weight(3,3),0)
        self.assertGreater(transition_weight(1,3),transition_weight(2,3))
