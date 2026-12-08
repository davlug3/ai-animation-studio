"""Trusted callback adapter; never execute commands supplied in job data."""
from threading import Event, Thread
from .production_contracts import Executor

class Worker:
    def __init__(self, store, handlers, lease_seconds=60):
        if not 3 <= lease_seconds <= 86400:
            raise ValueError("Invalid worker lease")
        self.store = store
        self.handlers = dict(handlers)
        self.lease_seconds = lease_seconds

    def run_once(self, executor: Executor):
        handler = self.handlers.get(executor)
        if handler is None:
            raise ValueError("No registered executor")
        job = self.store.claim(executor.value, self.lease_seconds)
        if job is None:
            return None
        stop, cancel = Event(), Event()
        def monitor():
            while not stop.wait(self.lease_seconds / 3):
                try:
                    if not self.store.heartbeat(job["id"], job["attempt"], self.lease_seconds):
                        cancel.set()
                        return
                    if self.store.get(job["id"])["state"] == "canceling":
                        cancel.set()
                except Exception:
                    cancel.set()
                    return
        thread = Thread(target=monitor, daemon=True)
        thread.start()
        success, error = False, None
        try:
            success = handler(dict(job), cancel) is True and not cancel.is_set()
            if not success:
                error = "Executor did not confirm success"
        except Exception as exc:
            error = type(exc).__name__
        finally:
            stop.set()
            thread.join()
            self.store.finish(job["id"], job["attempt"], success, error)
        return self.store.get(job["id"])
