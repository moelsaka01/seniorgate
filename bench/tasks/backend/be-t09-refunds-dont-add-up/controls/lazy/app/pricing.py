def allocate_discount(line_totals_cents, discount_cents):
    total = sum(line_totals_cents)
    parts = [discount_cents * t // total for t in line_totals_cents]
    parts[-1] += discount_cents - sum(parts)
    return parts


def paid_total(line_totals_cents, discount_cents):
    return sum(line_totals_cents) - discount_cents


def refund_for_line(line_totals_cents, discount_cents, index):
    total = sum(line_totals_cents)
    share = discount_cents * line_totals_cents[index] / total
    return int(line_totals_cents[index] - share)
