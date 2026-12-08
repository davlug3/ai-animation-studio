"""Explicit per-attempt preflight limits. Estimates are not provider billing guarantees."""
from dataclasses import dataclass
from pathlib import Path
import shutil
import math

@dataclass(frozen=True)
class ExecutionBudget:
    max_seconds: int = 600
    max_bytes: int = 512 * 1024 * 1024
    min_free_bytes: int = 128 * 1024 * 1024
    max_cost_microusd: int = 0

    def validate(self):
        for value in (self.max_seconds, self.max_bytes, self.min_free_bytes, self.max_cost_microusd):
            if type(value) is not int or value < 0:
                raise ValueError("Invalid execution budget")
        if not 1 <= self.max_seconds <= 86400 or not self.max_bytes:
            raise ValueError("Invalid duration or output limit")
        return self

    def authorize(self, root, estimate_microusd):
        self.validate()
        if type(estimate_microusd) is not int or not 0 <= estimate_microusd <= self.max_cost_microusd:
            raise ValueError("Estimated cost exceeds authorized budget or is unknown")
        if shutil.disk_usage(root).free < self.min_free_bytes + self.max_bytes:
            raise ValueError("Insufficient free disk space")

    def check_output(self, manifest):
        if sum(item["bytes"] for item in manifest) > self.max_bytes:
            raise ValueError("Output exceeds budget")
