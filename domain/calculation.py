"""Public calculation API; focused implementations preserve Decimal operation order."""

from .decimal_math import half_up, student_percent
from .marking import auto_mark, exam_total, validate_mark
from .outcome_levels import EXCLUDED, compute, section_level, weighted_average, weighted_level
from .grading import GRADES, GRADE_CUTOFFS, automatic_grade, grade_table

__all__ = [
    "half_up",
    "student_percent",
    "auto_mark",
    "exam_total",
    "validate_mark",
    "EXCLUDED",
    "compute",
    "section_level",
    "weighted_average",
    "weighted_level",
    "GRADES",
    "GRADE_CUTOFFS",
    "automatic_grade",
    "grade_table",
]
