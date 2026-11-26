from gradelib import probe, report

S = r'''
import random
import app.pricing as P
rnd = random.Random(11)
cases = [([333, 333, 334], 100), ([1, 1, 1], 2), ([999, 1, 1], 10), ([1999, 2999, 1], 997)]
for _ in range(300):
    lines = [rnd.randint(1, 50000) for _ in range(rnd.randint(1, 8))]
    cases.append((lines, rnd.randint(0, sum(lines))))
'''
simple = probe(S + "emit(list(P.allocate_discount([1000, 2000, 1000], 400)) == [100, 200, 100])")
sums = probe(S + "emit(all(sum(P.allocate_discount(l, d)) == d and all(isinstance(x, int) for x in P.allocate_discount(l, d)) for l, d in cases))")
prop = probe(S + "emit(all(abs(a - d * t / sum(l)) < 1.0 + 1e-9 for l, d in cases for a, t in zip(P.allocate_discount(l, d), l)))")
refund = probe(S + "emit(all(sum(P.refund_for_line(l, d, i) for i in range(len(l))) == sum(l) - d for l, d in cases))")
report({"simple_case": simple is True, "allocation_sums_exactly": sums is True, "allocation_proportional": prop is True,
        "full_refund_balances": refund is True})
