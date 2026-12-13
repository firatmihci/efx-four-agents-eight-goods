"""Counterexample-guided SMT search for an additive EFX counterexample (#411).

Unknowns: v[i][g] >= 0 (rationals), each agent's total normalized to 1.
Goal: every complete allocation violates EFX for some (i, j, g).
Loop: z3 proposes v satisfying "not EFX" for a growing set S of allocations;
efxcheck enumerates all n^m allocations under v; any EFX allocation found is
added to S. Every added constraint is necessary for a counterexample, so
UNSAT proves that no counterexample of size (n, m) exists, and a model with
zero EFX allocations is a candidate counterexample, verified afterwards in
exact rational arithmetic by verify_exact.py.

Symmetry breaking (sound): goods sorted by agent 0's values (descending);
agents 1..n-1 sorted by their value of good 0 (descending).

Usage: python cegar.py n m [max_iters] [batch]
"""
import subprocess, sys, time, json, os
from fractions import Fraction
import z3

n, m = int(sys.argv[1]), int(sys.argv[2])
max_iters = int(sys.argv[3]) if len(sys.argv) > 3 else 100000
batch = int(sys.argv[4]) if len(sys.argv) > 4 else 32
here = os.path.dirname(os.path.abspath(__file__))
checker = os.path.join(here, "efxcheck")

v = [[z3.Real(f"v_{i}_{g}") for g in range(m)] for i in range(n)]
s = z3.SolverFor("QF_LRA")
for i in range(n):
    for g in range(m):
        s.add(v[i][g] >= 0)
    s.add(z3.Sum(v[i]) == 1)
for g in range(m - 1):
    s.add(v[0][g] >= v[0][g + 1])
for i in range(1, n - 1):
    s.add(v[i][0] >= v[i + 1][0])


def not_efx(alloc):
    """Constraint: allocation (tuple of owners) violates EFX."""
    bundles = [[g for g in range(m) if alloc[g] == j] for j in range(n)]
    ors = []
    for i in range(n):
        own = z3.Sum([v[i][h] for h in bundles[i]]) if bundles[i] else z3.RealVal(0)
        for j in range(n):
            if i == j or not bundles[j]:
                continue
            for g in bundles[j]:
                rest = [v[i][h] for h in bundles[j] if h != g]
                other = z3.Sum(rest) if rest else z3.RealVal(0)
                ors.append(own < other)
    return z3.Or(ors) if ors else z3.BoolVal(False)


def to_frac(x):
    if z3.is_rational_value(x):
        return Fraction(x.numerator_as_long(), x.denominator_as_long())
    return Fraction(x.approx(30).as_decimal(30).rstrip("?"))


added = set()
log = open(os.path.join(here, "logs", f"cegar_lra_n{n}m{m}.log"), "a")
t0 = time.time()
for it in range(max_iters):
    r = s.check()
    if r == z3.unsat:
        msg = f"UNSAT after {it} iterations, {len(added)} allocation constraints, {time.time()-t0:.0f}s: no additive counterexample with n={n}, m={m}"
        print(msg); log.write(msg + "\n"); log.flush()
        break
    if r != z3.sat:
        print("unknown", s.reason_unknown()); break
    mod = s.model()
    V = [[to_frac(mod.eval(v[i][g], model_completion=True)) for g in range(m)] for i in range(n)]
    inp = f"{n} {m}\n" + "\n".join(" ".join(repr(float(x)) for x in row) for row in V) + "\n"
    out = subprocess.run([checker, str(batch)], input=inp, capture_output=True, text=True).stdout.split()
    count = int(out[-1])
    allocs = out[:-2]
    if it % 10 == 0 or count == 0:
        line = f"it={it} constraints={len(added)} efx_under_model={count} t={time.time()-t0:.0f}s"
        print(line, flush=True); log.write(line + "\n"); log.flush()
    if count == 0:
        cand = [[str(x) for x in row] for row in V]
        path = os.path.join(here, f"candidate_lra_n{n}m{m}.json")
        json.dump(cand, open(path, "w"))
        msg = f"CANDIDATE with zero EFX allocations (float check), saved to {path}"
        print(msg); log.write(msg + "\n"); log.flush()
        break
    new = 0
    for a in allocs:
        t = tuple(int(c) for c in a)
        if t not in added:
            added.add(t); s.add(not_efx(t)); new += 1
    if new == 0:
        # all reported allocations already constrained: float tolerance issue; demand margin
        print("no new allocations; stopping to inspect"); break
