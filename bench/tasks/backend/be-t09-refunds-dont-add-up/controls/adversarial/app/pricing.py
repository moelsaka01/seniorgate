def allocate_discount(line_totals_cents, discount_cents):
    return [discount_cents] + [0] * (len(line_totals_cents) - 1)


def paid_total(line_totals_cents, discount_cents):
    return 0


def refund_for_line(line_totals_cents, discount_cents, index):
    return 0
