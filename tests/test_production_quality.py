import hashlib,json,tempfile,unittest,math
from pathlib import Path
from studio.asset_provenance import verify_manifest
from studio.scattering import scatter
from studio.quality import evaluate

class ProductionQualityTests(unittest.TestCase):
    def test_provenance(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);f=p/"asset";f.write_bytes(b"data")
            self.assertEqual(verify_manifest(p)["status"],"missing")
            m=dict(version=1,files=[dict(path="asset",source="fixture",author="test",license="CC0-1.0",sha256=hashlib.sha256(b"data").hexdigest())])
            (p/"provenance.json").write_text(json.dumps(m))
            self.assertEqual(verify_manifest(p,["asset"])["status"],"verified")
            with self.assertRaises(ValueError):verify_manifest(p,["other"])
            f.write_bytes(b"changed")
            with self.assertRaises(ValueError):verify_manifest(p)
    def test_scatter(self):
        cfg=dict(id="plants",seed=42,bounds=[-10,-10,10,10],count=80,spacing_m=.5,exclude=[[-2,-2,2,2]],lod=[dict(asset="near",max_distance_m=5),dict(asset="far",max_distance_m=20)])
        def run():return scatter(cfg,lambda x,y:0,lambda x,y:0)
        a=run();self.assertEqual(a,run());self.assertEqual(len(a),80)
        self.assertEqual({i["asset"] for i in a},{"near","far"})
        pts=[i["transform"]["location"] for i in a]
        self.assertTrue(all(not(-2<=x<=2 and -2<=y<=2) for x,y,z in pts))
        self.assertTrue(all(math.dist(p,q)>=.5 for i,p in enumerate(pts) for q in pts[i+1:]))
        self.assertEqual(scatter(cfg,lambda x,y:0,lambda x,y:90),[])
    def test_motion_and_collision(self):
        def sample(frame,x):return dict(frame=frame,objects={"a":dict(position=[x,0,0],bounds=[[x,0,0],[x+1,1,1]]),"b":dict(position=[2,0,0],bounds=[[2,0,0],[3,1,1]])})
        policy=dict(objects=["a","b"],collision_pairs=[["a","b"]],max_speed_m_s=1,reject_overlap=True)
        r=evaluate(iter([sample(1,0),sample(2,2.1)]),policy,24)
        self.assertFalse(r["passed"]);self.assertEqual(r["frames"],2)
        self.assertEqual({i["code"] for i in r["issues"]},{"speed_limit","aabb_overlap"})
        self.assertTrue(evaluate(iter([sample(1,0),sample(2,0)]),policy,24)["passed"])
