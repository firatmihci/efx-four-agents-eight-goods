"""Parallel, resumable counterexample-guided SMT search for an additive EFX
counterexample (#411), split into cubes.

Unknowns v[i][g] >= 0 (rationals), each agent's total normalized to 1.
(Sound: an agent valuing every good 0 is never envious, can be given the
empty bundle, and the other n-1 agents then need an EFX allocation of all
goods among themselves; for n = 4 that exists by Chaudhury-Garg-Mehlhorn.)

Symmetry breaking (sound): goods sorted by agent 0's values, descending;
agents 1..n-1 sorted by their value of good 0, descending.

Cubes (exhaustive): agent 1's most valued good is c1, agent 2's is c2
(ties allowed), for all (c1, c2) in [m]^2.

Per cube: z3 proposes v violating EFX on a growing set S of allocations;
efxcheck enumerates all n^m allocations under v (floats); EFX allocations
found are added to S. If the float check reports nothing new, an exact
integer enumeration decides. UNSAT in every cube proves that no additive
counterexample with these n, m exists. A model with zero EFX allocations
(exact) is a counterexample and is written to candidate_*.json.

State is kept in state/ so that an interrupted run resumes.

Usage: python cegar_par.py n m [workers] [batch]
"""
import subprocess, sys, time, json, os, itertools
from fractions import Fraction
from math import lcm
from multiprocessing import Pool
import z3

n, m = int(sys.argv[1]), int(sys.argv[2])
workers = int(sys.argv[3]) if len(sys.argv) > 3 else 10
batch = int(sys.argv[4]) if len(sys.argv) > 4 else 256
here = os.path.dirname(os.path.abspath(__file__))
checker = os.path.join(here, "efxcheck")
state = os.path.join(here, "state")
os.makedirs(state, exist_ok=True)


def exact_efx(V):
    """All EFX allocations under exact rational V (list of lists of Fraction)."""
    den = 1
    for row in V:
        for x in row:
            den = lcm(den, x.denominator)
    W = [[int(x * den) for x in row] for row in V]
    res = []
    for a in itertools.product(range(n), repeat=m):
        ok = True
        for i in range(n):
            own = sum(W[i][g] for g in range(m) if a[g] == i)
            for j in range(n):
                if i == j:
                    continue
                bj = [W[i][g] for g in range(m) if a[g] == j]
                if bj and own < sum(bj) - min(bj):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            res.append(a)
            if len(res) >= batch:
                break
    return res


def run_cube(cube):
    c1, c2 = cube
    tag = f"n{n}m{m}_c{c1}_{c2}"
    fa = os.path.join(state, tag + ".allocs")
    fs = os.path.join(state, tag + ".status")
    if os.path.exists(fs):
        return tag, open(fs).read().strip()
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
    for g in range(m):
        s.add(v[1][c1] >= v[1][g])
        s.add(v[2][c2] >= v[2][g])

    def not_efx(alloc):
        bundles = [[g for g in range(m) if alloc[g] == j] for j in range(n)]
        ors = []
        for i in range(n):
            own = z3.Sum([v[i][h] for h in bundles[i]]) if bundles[i] else z3.RealVal(0)
            for j in range(n):
                if i == j or not bundles[j]:
                    continue
                for g in bundles[j]:
                    rest = [v[i][h] for h in bundles[j] if h != g]
                    ors.append(own < (z3.Sum(rest) if rest else z3.RealVal(0)))
        return z3.Or(ors) if ors else z3.BoolVal(False)

    added = set()
    if os.path.exists(fa):
        for line in open(fa):
            t = tuple(int(c) for c in line.strip())
            if len(t) == m and t not in added:
                added.add(t)
                s.add(not_efx(t))
    out = open(fa, "a")
    t0 = time.time()
    it = 0
    while True:
        r = s.check()
        if r == z3.unsat:
            res = f"UNSAT constraints={len(added)} iters={it} t={time.time()-t0:.0f}s"
            open(fs, "w").write(res)
            return tag, res
        if r != z3.sat:
            return tag, "UNKNOWN " + s.reason_unknown()
        mod = s.model()
        V = []
        for i in range(n):
            row = []
            for g in range(m):
                x = mod.eval(v[i][g], model_completion=True)
                row.append(Fraction(x.numerator_as_long(), x.denominator_as_long()))
            V.append(row)
        inp = f"{n} {m}\n" + "\n".join(" ".join(repr(float(x)) for x in row) for row in V) + "\n"
        o = subprocess.run([checker, str(batch)], input=inp, capture_output=True, text=True).stdout.split()
        allocs = [tuple(int(c) for c in a) for a in o[:-2]]
        new = [a for a in allocs if a not in added]
        if not new:
            ex = exact_efx(V)
            new = [a for a in ex if a not in added]
            if not ex:
                path = os.path.join(here, f"candidate_{tag}.json")
                json.dump([[str(x) for x in row] for row in V], open(path, "w"))
                res = f"CANDIDATE exact-zero-EFX saved {path}"
                open(fs, "w").write(res)
                return tag, res
            if not new:
                return tag, "STUCK exact EFX allocations all already constrained (bug)"
        for a in new:
            added.add(a)
            s.add(not_efx(a))
            out.write("".join(map(str, a)) + "\n")
        out.flush()
        it += 1


if __name__ == "__main__":
    cubes = [(a, b) for a in range(m) for b in range(m)]
    t0 = time.time()
    done = 0
    with Pool(workers) as p:
        for tag, res in p.imap_unordered(run_cube, cubes):
            done += 1
            print(f"[{time.time()-t0:.0f}s] {done}/{len(cubes)} {tag}: {res}", flush=True)
    print("ALL DONE", flush=True)
