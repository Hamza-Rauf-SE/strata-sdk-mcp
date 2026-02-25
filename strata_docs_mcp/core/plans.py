"""
Service for loading business process plans.
"""
from pathlib import Path


class PlanService:
    """Simple file reader service for the passport business process plan."""

    def __init__(self, plan_path: Path):
        self.plan_path = plan_path
        if not self.plan_path.exists():
            raise FileNotFoundError(f"Plan file not found: {self.plan_path}")
        if not self.plan_path.is_file():
            raise ValueError(f"Plan path is not a file: {self.plan_path}")

    def get_business_process_plan(self) -> str:
        """Return the full contents of the business process plan."""
        with open(self.plan_path, "r", encoding="utf-8") as f:
            return f.read()

