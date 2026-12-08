"""Standalone Wave 1 production graph; existing v2/assisted contracts remain unchanged."""
from dataclasses import dataclass
from enum import Enum

class Mode(str, Enum):
    NATIVE = "native"
    ASSISTED = "assisted"
    HYBRID = "hybrid"

class Executor(str, Enum):
    BLENDER = "blender"
    EXTERNAL = "external"
    SHARED = "shared"

@dataclass(frozen=True)
class Task:
    id: str
    executor: Executor
    dependencies: tuple[str, ...] = ()

@dataclass(frozen=True)
class Production:
    project_id: str
    revision_id: str
    mode: Mode
    tasks: tuple[Task, ...]
    version: int = 1

    def execution_order(self) -> tuple[str, ...]:
        """Validate graph and return deterministic dependency-first ordering."""
        if type(self.version) is not int or self.version != 1:
            raise ValueError("unsupported production contract version")
        if not isinstance(self.mode, Mode):
            raise ValueError("invalid production mode")
        if any(not isinstance(x, str) or not x.strip()
               for x in (self.project_id, self.revision_id)):
            raise ValueError("project and revision IDs are required")
        by_id = {}
        for task in self.tasks:
            if not isinstance(task.id, str) or not task.id.strip() or task.id in by_id:
                raise ValueError("empty or duplicate task ID")
            if not isinstance(task.executor, Executor):
                raise ValueError("invalid executor")
            if ((self.mode is Mode.NATIVE and task.executor is Executor.EXTERNAL)
                    or (self.mode is Mode.ASSISTED and task.executor is Executor.BLENDER)):
                raise ValueError("executor incompatible with production mode")
            by_id[task.id] = task
        pending = {key: set(task.dependencies) for key, task in by_id.items()}
        if any(not deps <= by_id.keys() for deps in pending.values()):
            raise ValueError("unknown dependency")
        order = []
        while pending:
            ready = sorted(key for key, deps in pending.items() if not deps)
            if not ready:
                raise ValueError("cyclic task dependencies")
            order.extend(ready)
            for key in ready:
                del pending[key]
            for deps in pending.values():
                deps.difference_update(ready)
        return tuple(order)
