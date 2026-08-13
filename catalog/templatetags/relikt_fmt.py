from decimal import Decimal, InvalidOperation
from typing import Optional

from django import template

register = template.Library()


def _as_decimal(value) -> Optional[Decimal]:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


@register.filter(name="uah")
def uah(value) -> str:
    """Format money for metric cards: 85800.00 → '85 800' (no trailing ,00)."""
    amount = _as_decimal(value)
    if amount is None:
        return "—"
    quantized = amount.quantize(Decimal("1")) if amount == amount.to_integral_value() else amount.quantize(Decimal("0.01"))
    if quantized == quantized.to_integral_value():
        whole = f"{int(quantized):,}".replace(",", "\u00a0")
        return whole
    # Rare fractional case: Ukrainian decimal comma
    sign = "-" if quantized < 0 else ""
    quantized = abs(quantized)
    whole, frac = f"{quantized:.2f}".split(".")
    whole = f"{int(whole):,}".replace(",", "\u00a0")
    return f"{sign}{whole},{frac}"


@register.filter(name="uah_with_symbol")
def uah_with_symbol(value) -> str:
    formatted = uah(value)
    if formatted == "—":
        return formatted
    return f"{formatted}\u00a0₴"
