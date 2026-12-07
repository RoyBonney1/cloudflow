from decimal import Context, Decimal

_AMOUNT_LIMIT = Decimal("10000000000000000")
_CENT = Decimal("0.01")


def validate_amount(amount: Decimal) -> None:
    if not amount.is_finite():
        raise ValueError("amount: expected a finite decimal number")
    if amount.copy_abs() >= _AMOUNT_LIMIT:
        raise ValueError("amount: outside the NUMERIC(18, 2) range")
    if amount != amount.quantize(_CENT, context=Context(prec=19)):
        raise ValueError("amount: fractional cents are unsupported")
