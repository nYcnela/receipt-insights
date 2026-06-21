from decimal import Decimal, ROUND_HALF_UP

def money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding = ROUND_HALF_UP)

def sum_discount(discount_lines: list[float]) -> float:
    return float(money(sum(money(value) for value in discount_lines)))

def price_with_discount(total_price: float, discount: float) -> float:
    return float(money(money(total_price) - money(discount)))