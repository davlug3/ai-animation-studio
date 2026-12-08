import os
import sys
import tempfile
import unittest
import subprocess
from threading import Event
from studio.process_runner import run_bounded

@unittest.skipUnless(os.name == "posix","POSIX limits required")
class ResourceTests(unittest.TestCase):
    def test_file_limit(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as log:
            target = os.path.join(tmp,"large")
            with self.assertRaises(subprocess.CalledProcessError):
                run_bounded([sys.executable,"-c","import sys; f=open(sys.argv[1],'wb'); f.write(b'x'*8192); f.flush(); f.close()",target],log,Event(),5,max_file_bytes=4096)
            self.assertLessEqual(os.path.getsize(target),4096)
