"""Shared application commands and read-only legacy import snapshots."""
from .production_contracts import Production, Task, Executor, Mode

class ProductionService:
    def __init__(self, projects, jobs):
        self.projects = projects
        self.jobs = jobs

    def submit(self, project, revision, tasks):
        if not revision:
            raise ValueError("Explicit revision required")
        snapshot = self.projects.get(project, revision)
        graph = Production(project, revision, Mode(snapshot["project"]["mode"]),
                           tuple(Task(t["id"], Executor(t["executor"]),
                                      tuple(t.get("dependencies", ()))) for t in tasks))
        return self.jobs.enqueue(graph)

    def document(self, project, revision=None):
        return self.projects.get(project, revision)

def legacy_snapshot(projects, name, revision=None):
    data = projects.document(name, revision)
    return {"legacy_project": name, "legacy_revision": data["revision"],
            "production": data["production"], "assets": data["assets"],
            "brief": data["brief"]}
