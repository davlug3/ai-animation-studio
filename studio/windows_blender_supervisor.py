"""Windows Python supervisor for one Blender process tree, with job-object cleanup."""
import base64
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys
import os
import time

class BasicLimits(c.Structure):
    _fields_ = [("per_process_time", c.c_int64), ("per_job_time", c.c_int64),
                ("flags", w.DWORD), ("min_working_set", c.c_size_t),
                ("max_working_set", c.c_size_t), ("active_processes", w.DWORD),
                ("affinity", c.c_size_t), ("priority", w.DWORD), ("scheduling", w.DWORD)]

class ExtendedLimits(c.Structure):
    _fields_ = [("basic", BasicLimits), ("io", c.c_uint64 * 6),
                ("process_memory", c.c_size_t), ("job_memory", c.c_size_t),
                ("peak_process_memory", c.c_size_t), ("peak_job_memory", c.c_size_t)]

def supervise(config):
    marker = Path(config["cancel"]) if config.get("cancel") else None
    if marker is not None and marker.exists():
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
    thread = None
    try:
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if config.get("process_memory"):
            limits.basic.flags |= 0x100
            limits.process_memory = config["process_memory"]
        if config.get("job_memory"):
            limits.basic.flags |= 0x200
            limits.job_memory = config["job_memory"]
        if not k.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits)):
            raise c.WinError(c.get_last_error())
        # Create suspended so no unassigned process can spawn descendants.
        import _winapi
        startup = subprocess.STARTUPINFO()
        command = subprocess.list2cmdline([config["exe"], *config["args"]])
        process, thread, pid, tid = _winapi.CreateProcess(
            None, command, None, None, True, 0x4, None, None, startup)
        p = process
        if not k.AssignProcessToJobObject(job, int(p)):
            _winapi.TerminateProcess(p, 125)
            raise c.WinError(c.get_last_error())
        k.ResumeThread.argtypes = [w.HANDLE]
        k.ResumeThread.restype = w.DWORD
        if k.ResumeThread(int(thread)) == 0xffffffff:
            raise c.WinError(c.get_last_error())
        deadline = time.monotonic() + config.get("timeout", 86400)
        while True:
            if (marker is not None and marker.exists()) or time.monotonic() >= deadline:
                if not k.TerminateJobObject(job, 125):
                    raise c.WinError(c.get_last_error())
                _winapi.WaitForSingleObject(p, 5000)
                return 125
            if _winapi.WaitForSingleObject(p, 100) == 0:
                return _winapi.GetExitCodeProcess(p)
    finally:
        k.CloseHandle(job)
        if p is not None:
            _winapi.WaitForSingleObject(p, 5000)
            _winapi.CloseHandle(p)
        if thread is not None:
            _winapi.CloseHandle(thread)

def main():
    return supervise(json.loads(base64.b64decode(sys.argv[1])))

if __name__ == "__main__":
    sys.exit(main())
