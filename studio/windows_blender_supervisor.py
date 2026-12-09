"""Windows Python supervisor for one Blender process tree, with job-object cleanup."""
import base64
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys

class BasicLimits(c.Structure):
    _fields_ = [("per_process_time", c.c_int64), ("per_job_time", c.c_int64),
                ("flags", w.DWORD), ("min_working_set", c.c_size_t),
                ("max_working_set", c.c_size_t), ("active_processes", w.DWORD),
                ("affinity", c.c_size_t), ("priority", w.DWORD), ("scheduling", w.DWORD)]

class ExtendedLimits(c.Structure):
    _fields_ = [("basic", BasicLimits), ("io", c.c_uint64 * 6),
                ("process_memory", c.c_size_t), ("job_memory", c.c_size_t),
                ("peak_process_memory", c.c_size_t), ("peak_job_memory", c.c_size_t)]

def main():
    config = json.loads(base64.b64decode(sys.argv[1]))
    marker = Path(config["cancel"])
    if marker.exists():
        return 125
    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.argtypes = [c.c_void_p, w.LPCWSTR]
    k.CreateJobObjectW.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
    k.CloseHandle.argtypes = [w.HANDLE]
    job = k.CreateJobObjectW(None, None)
    if not job:
        raise c.WinError(c.get_last_error())
    p = None
    try:
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits)):
            raise c.WinError(c.get_last_error())
        p = subprocess.Popen([config["exe"], *config["args"]])
        if not k.AssignProcessToJobObject(job, int(p._handle)):
            p.kill()
            p.wait()
            raise c.WinError(c.get_last_error())
        while True:
            if marker.exists():
                if not k.TerminateJobObject(job, 125):
                    raise c.WinError(c.get_last_error())
                p.wait(timeout=5)
                return 125
            try:
                return p.wait(timeout=0.1)
            except subprocess.TimeoutExpired:
                pass
    finally:
        k.CloseHandle(job)
        if p is not None and p.poll() is None:
            p.wait(timeout=5)

if __name__ == "__main__":
    sys.exit(main())
