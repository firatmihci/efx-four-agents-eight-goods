"""Exact rational check of a candidate EFX counterexample.
Usage: python verify_exact.py candidate_n4m8.json
Prints the number of EFX allocations computed with Fractions (0 means a genuine counterexample)."""
import json, sys, itertools
from fractions import Fraction

V = [[Fraction(x) for x in row] for row in json.load(open(sys.argv[1]))]
n, m = len(V), len(V[0])
assert all(x >= 0 for row in V for x in row)
efx = 0
for a in itertools.product(range(n), repeat=m):
    B = [[g for g in range(m) if a[g] == j] for j in range(n)]
    ok = True
    for i in range(n):
        own = sum((V[i][g] for g in B[i]), Fraction(0))
        for j in range(n):
            if i == j or not B[j]:
                continue
            tot = sum((V[i][g] for g in B[j]), Fraction(0))
            if own < tot - min(V[i][g] for g in B[j]):
                ok = False; break
        if not ok:
            break
    if ok:
        efx += 1
print("EFX allocations (exact):", efx)
