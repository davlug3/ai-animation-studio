import unittest
from studio.deformation.correctives import activation,envelope
class CorrectiveTests(unittest.TestCase):
    def test_activation(self):
        self.assertEqual(activation(0,1,2),0)
        self.assertEqual(activation(-1.5,1,2),.5)
        self.assertEqual(activation(3,1,2),1)
    def test_envelope(self):
        self.assertEqual(envelope(0,1),1)
        self.assertEqual(envelope(.5,1),.5)
        self.assertEqual(envelope(2,1),0)
    def test_invalid(self):
        with self.assertRaises(ValueError):activation(1,2,2)
        with self.assertRaises(ValueError):envelope(0,0)
