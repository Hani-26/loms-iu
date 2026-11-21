"""Context-independent decimal rounding and percentage arithmetic."""

from decimal import Decimal, ROUND_HALF_UP, localcontext

D = Decimal


def half_up(value: Decimal, places: int = 0) -> Decimal:
    """Round ties away from zero, independent of caller Decimal context."""
    with localcontext() as context:
        # A caller's Decimal precision must not change saved or exported results (NFR4).
        context.prec = 50
        return value.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


def student_percent(earned: Decimal, maximum: Decimal) -> Decimal:
    """Calculate the unrounded share of available marks for one student."""
    with localcontext() as context:
        # Keep student ratios unrounded; section and course levels have separate rounding steps.
        context.prec = 50
        return earned / maximum * D(100)


def has_two_places(value: Decimal) -> bool:
    """Check supported mark/target precision after the caller has checked finiteness."""
    return value == half_up(value, 2)
