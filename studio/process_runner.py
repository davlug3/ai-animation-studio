"""Supervise a trusted native command in its own POSIX process group."""
import os
import signal
import subprocess
import time

def run_bounded(args, log, cancel, timeout, max_memory_bytes=None, max_file_bytes=None, aggregate_memory_bytes=None, output_root=None, aggregate_output_bytes=None):
    if type(timeout) is not int or not 1 <= timeout <= 86400:
        raise ValueError("Invalid execution deadline")
    if os.name != "posix":
        raise RuntimeError("Bounded native runner requires POSIX process groups")
    if cancel.is_set():
        raise RuntimeError("Canceled before launch")
    from pathlib import Path
    from .aggregate_limits import directory_bytes, group_rss
    for value in (aggregate_memory_bytes, aggregate_output_bytes):
        if value is not None and (type(value) is not int or value <= 0):
            raise ValueError('Invalid aggregate limit')
    if aggregate_memory_bytes is not None and not Path('/proc/self/stat').is_file():
        raise RuntimeError('Aggregate memory monitoring requires Linux')
    if aggregate_output_bytes is not None and output_root is None:
        raise ValueError('Output root required for aggregate monitoring')
    deadline = time.monotonic() + timeout
    if max_memory_bytes is not None or max_file_bytes is not None:
        import sys
        for value in (max_memory_bytes, max_file_bytes):
            if value is not None and (type(value) is not int or value <= 0):
                raise ValueError("Invalid resource limit")
        args = [sys.executable, "-m", "studio.resource_exec",
                str(max_memory_bytes or 0), str(max_file_bytes or 0), *args]
    process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                               start_new_session=True)
    try:
        while process.poll() is None:
            if cancel.wait(0.1):
                raise RuntimeError("Execution canceled")
            if aggregate_memory_bytes is not None and group_rss(process.pid)>aggregate_memory_bytes:
                raise RuntimeError('Aggregate memory watchdog exceeded')
            if aggregate_output_bytes is not None and directory_bytes(output_root)>aggregate_output_bytes:
                raise RuntimeError('Aggregate output watchdog exceeded')
            if time.monotonic() >= deadline:
                raise TimeoutError("Execution deadline exceeded")
        if aggregate_output_bytes is not None and directory_bytes(output_root)>aggregate_output_bytes:
            raise RuntimeError('Aggregate output watchdog exceeded')
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, args)
    finally:
        # Also clean up descendants after normal leader exit.
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
