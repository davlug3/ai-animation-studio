import unittest
from collections import Counter
from studio.geometry import GENERATORS, VALIDATORS, cross, dot

CASES = {
    "lathe": {"profile":[[0,0],[.04,0],[.04,.1],[.035,.1],[.035,.005],[0,.005]],"segments":32},
    "torus": {"major_radius":.1,"minor_radius":.02,"segments":32,"sides":12},
    "curve": {"points":[[0,0,0],[0,0,.2],[.1,0,.3],[.2,.1,.3]],"radius":.01,"sides":12},
}


class GeometryTests(unittest.TestCase):
    def test_closed_oriented_topology(self):
        for kind, spec in CASES.items():
            with self.subTest(kind=kind):
                vertices, faces = GENERATORS[kind](spec)
                edges=Counter((a,b) for f in faces for a,b in zip(f,f[1:]+f[:1]))
                self.assertTrue(all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()))
                self.assertEqual(len(vertices)-len(edges)//2+len(faces),0 if kind=="torus" else 2)
                volume=sum(dot(vertices[f[0]],cross(vertices[f[i]],vertices[f[i+1]]))/6
                           for f in faces for i in range(1,len(f)-1))
                self.assertGreater(volume,0)

    def test_reversed_lathe(self):
        spec=CASES["lathe"]
        self.assertEqual(GENERATORS["lathe"](spec),GENERATORS["lathe"]({**spec,"profile":spec["profile"][::-1]}))

    def test_invalid_inputs(self):
        for kind,spec in [
            ("lathe",{"profile":[[0,0],[2,2],[1,3],[2,1],[0,1]]}),
            ("torus",{"major_radius":1,"minor_radius":1}),
            ("curve",{"points":[[0,0,0],[0,0,0]],"radius":.1}),
            ("curve",{"points":[[0,0,0],[1,0,0],[0,0,0]],"radius":.1}),
        ]:
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                VALIDATORS[kind](spec)


class CustomMeshTests(unittest.TestCase):
    def test_open_quad(self):
        from studio.geometry import explicit_mesh
        spec={"vertices":[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],"faces":[[0,1,2,3]]}
        self.assertEqual(explicit_mesh(spec),(spec["vertices"],spec["faces"]))

    def test_invalid_faces(self):
        from studio.geometry import validate_mesh
        for faces in ([[0,1,4]],[[0,1,1]],[[0,1,2],[0,1,3]],[[0,1,2],[2,1,0]]):
            with self.subTest(faces=faces),self.assertRaises(ValueError):
                validate_mesh({"vertices":[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],"faces":faces})

    def test_modifier_dependencies(self):
        from studio.modifiers import validate_modifiers
        from studio.spec import require
        def boolean(target):return {"kind":"boolean","target":target,"operation":"DIFFERENCE"}
        validate_modifiers({"a":{"modifiers":[boolean("b")]},"b":{}},require)
        for parts in ({"a":{"modifiers":[boolean("a")]}},{"a":{"modifiers":[boolean("missing")]}},{"a":{"modifiers":[boolean("b")]},"b":{"modifiers":[boolean("a")]}}):
            with self.assertRaises(ValueError):
                validate_modifiers(parts,require)


class UVTests(unittest.TestCase):
    def test_parametric_uv_corners(self):
        from studio.geometry import geometry_uvs
        for kind,spec in CASES.items():
            _,faces=GENERATORS[kind](spec)
            uv=geometry_uvs(kind,spec,faces)
            self.assertEqual([len(f) for f in faces],[len(f) for f in uv])
            self.assertTrue(all(0<=c<=1 for f in uv for p in f for c in p))
            for face in uv:
                area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(face,face[1:]+face[:1]))
                self.assertNotEqual(area,0)

    def test_explicit_uv_mismatch(self):
        from studio.geometry import validate_mesh
        with self.assertRaisesRegex(ValueError,"UV corners"):
            validate_mesh({"vertices":[[0,0,0],[1,0,0],[0,1,0]],"faces":[[0,1,2]],"uvs":[]})
