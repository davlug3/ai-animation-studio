import unittest
from studio.timeline import validate_timeline,sample_track,sample_timeline
class TimelineTests(unittest.TestCase):
    def doc(self):
        return {'frames':21,'fps':24,'tracks':[{'target':'actor-a','property':'location','keys':[{'frame':1,'value':[0,0,0],'interpolation':'smooth'},{'frame':21,'value':[2,0,0]}]},{'target':'actor-b','property':'scale','keys':[{'frame':1,'value':[1,1,1]}]}]}
    def test_multiple_targets(self):
        d=validate_timeline(self.doc());s=sample_timeline(d,11)
        self.assertEqual(s['actor-a','location'],(1,0,0))
        self.assertEqual(s['actor-b','scale'],(1,1,1))
    def test_smooth(self):
        self.assertAlmostEqual(sample_track(self.doc()['tracks'][0],6)[0],.3125)
    def test_step(self):
        t=self.doc()['tracks'][0];t['keys'][0]['interpolation']='step'
        self.assertEqual(sample_track(t,20),(0,0,0))
    def test_duplicate(self):
        d=self.doc();d['tracks'].append(d['tracks'][0])
        with self.assertRaises(ValueError):validate_timeline(d)
    def test_bad_frame(self):
        d=self.doc();d['tracks'][0]['keys'][1]['frame']=22
        with self.assertRaises(ValueError):validate_timeline(d)
