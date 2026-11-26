def allocate_discount(line_totals_cents, discount_cents):
    """Spread an order-level discount over lines in proportion to their totals. Returns a list of cents."""
    total = sum(line_totals_cents)
    return [round(discount_cents * t / total) for t in line_totals_cents]


def paid_total(line_totals_cents, discount_cents):
    return sum(line_totals_cents) - discount_cents


def refund_for_line(line_totals_cents, discount_cents, index):
    """Amount to refund when line `index` is returned: its total minus its share of the discount."""
    total = sum(line_totals_cents)
    share = discount_cents * line_totals_cents[index] / total
    return int(line_totals_cents[index] - share)
