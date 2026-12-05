import tempfile
import unittest
from pathlib import Path
from studio.projects import Projects

class ProjectsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manager=Projects(Path(self.temp.name)/'workspace',Path('benchmarks'))
        self.info=self.manager.create('sample','Sample','physics-pendulum')
    def test_revision_history(self):
        original=self.manager.document('sample')
        original['production']['scenes'][0]['physics']['solver_iterations']=75
        new=self.manager.save('sample',original['revision'],original['production'],original['assets'],original['brief'])
        self.assertNotEqual(new['head'],original['revision'])
        self.assertEqual(len(new['revisions']),2)
        self.assertEqual(self.manager.document('sample',original['revision'])['production']['scenes'][0]['physics']['solver_iterations'],50)
        self.assertEqual(self.manager.document('sample')['production']['scenes'][0]['physics']['solver_iterations'],75)
        with self.assertRaises(ValueError):self.manager.save('sample',original['revision'],original['production'],original['assets'],original['brief'])
    def test_invalid_revision_rollback(self):
        d=self.manager.document('sample');d['production']['fps']=0
        with self.assertRaises(ValueError):self.manager.save('sample',d['revision'],d['production'],d['assets'],d['brief'])
        self.assertEqual(self.manager.metadata('sample'),self.info)
        self.assertEqual(len(list((self.manager.path('sample')/'revisions').iterdir())),1)
    def test_path_traversal(self):
        with self.assertRaises(ValueError):self.manager.create('../escape','Escape','physics-pendulum')
        with self.assertRaises(ValueError):self.manager.revision('sample','../escape')
    def test_duplicate_project_preserved(self):
        with self.assertRaises(FileExistsError):self.manager.create('sample','New title','physics-pendulum')
        self.assertEqual(self.manager.metadata('sample'),self.info)
