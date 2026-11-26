"""Money is integer cents. Order-level amounts are split with the largest-remainder method, so the parts
always sum exactly to the whole, and every refund path uses the same allocation."""


def allocate(amount_cents, weights):
    """Split amount_cents in proportion to weights; parts sum exactly to amount_cents (ties -> earlier lines)."""
    total = sum(weights)
    if total <= 0:
        return [0] * len(weights)
    floors = [amount_cents * w // total for w in weights]
    remainders = [amount_cents * w % total for w in weights]
    leftover = amount_cents - sum(floors)
    for i in sorted(range(len(weights)), key=lambda i: (-remainders[i], i))[:leftover]:
        floors[i] += 1
    return floors


def allocate_discount(line_totals_cents, discount_cents):
    return allocate(discount_cents, line_totals_cents)


def paid_total(line_totals_cents, discount_cents):
    return sum(line_totals_cents) - discount_cents


def refund_for_line(line_totals_cents, discount_cents, index):
    """Line total minus the SAME discount share used at checkout, so refunding every line returns exactly paid_total."""
    return line_totals_cents[index] - allocate_discount(line_totals_cents, discount_cents)[index]
