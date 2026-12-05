"""Small, dependency-free cooperative route selection toolkit."""
from .planner import solve, compare, PlanError

from .sensitivity import sensitivity

__all__ = ['solve', 'compare', 'PlanError', 'sensitivity']
__version__ = '0.2.0'
