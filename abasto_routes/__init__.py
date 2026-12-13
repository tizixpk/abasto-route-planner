"""Small, dependency-free cooperative route selection toolkit."""

from .inputs import load_scenario
from .planner import InfeasiblePlan, PlanError, compare, solve
from .sensitivity import sensitivity

__all__ = ["InfeasiblePlan", "PlanError", "compare", "load_scenario", "sensitivity", "solve"]
__version__ = "0.2.0"
