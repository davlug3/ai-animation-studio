import unittest
from studio.production_contracts import Executor, Mode, Production, Task

class ProductionContractTests(unittest.TestCase):
    def test_hybrid_order(self):
        p = Production("p", "r", Mode.HYBRID, (
            Task("edit", Executor.SHARED, ("native", "external")),
            Task("native", Executor.BLENDER),
            Task("external", Executor.EXTERNAL),
        ))
        self.assertEqual(p.execution_order(), ("external", "native", "edit"))

    def test_mode_isolation(self):
        for mode, executor in ((Mode.NATIVE, Executor.EXTERNAL),
                               (Mode.ASSISTED, Executor.BLENDER)):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                Production("p", "r", mode, (Task("a", executor),)).execution_order()

    def test_invalid_graphs(self):
        for tasks in (
            (Task("a", Executor.SHARED, ("missing",)),),
            (Task("a", Executor.SHARED, ("a",)),),
            (Task("a", Executor.SHARED), Task("a", Executor.SHARED)),
            (Task("a", Executor.SHARED, ("b",)), Task("b", Executor.SHARED, ("a",))),
        ):
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                Production("p", "r", Mode.HYBRID, tasks).execution_order()

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            Production("p", "r", Mode.NATIVE, (), version=2).execution_order()
