"""Independent re-check of the UNSAT cubes of cegar_par.py.
Rebuilds each cube's final constraint set from state/*.allocs and solves it once
with z3's default solver (not QF_LRA), with the same symmetry breaking.
Usage: python recheck.py n m [workers] [state_dir]
(state_dir defaults to state/ beside this script, where cegar_par.py writes;
the optional argument was added for the repository, e.g. ../data)"""
import sys, os, time
from multiprocessing import Pool
import z3

n, m = int(sys.argv[1]), int(sys.argv[2])
workers = int(sys.argv[3]) if len(sys.argv) > 3 else 8
here = os.path.dirname(os.path.abspath(__file__))
state = sys.argv[4] if len(sys.argv) > 4 else os.path.join(here, "state")


def check(cube):
    c1, c2 = cube
    tag = f"n{n}m{m}_c{c1}_{c2}"
    v = [[z3.Real(f"v_{i}_{g}") for g in range(m)] for i in range(n)]
    s = z3.Solver()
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
    k = 0
    for line in open(os.path.join(state, tag + ".allocs")):
        a = tuple(int(c) for c in line.strip())
        if len(a) != m:
            continue
        B = [[g for g in range(m) if a[g] == j] for j in range(n)]
        ors = []
        for i in range(n):
            own = z3.Sum([v[i][h] for h in B[i]]) if B[i] else z3.RealVal(0)
            for j in range(n):
                if i == j or not B[j]:
                    continue
                for g in B[j]:
                    rest = [v[i][h] for h in B[j] if h != g]
                    ors.append(own < (z3.Sum(rest) if rest else z3.RealVal(0)))
        s.add(z3.Or(ors))
        k += 1
    t0 = time.time()
    r = s.check()
    return tag, str(r), k, round(time.time() - t0)


if __name__ == "__main__":
    cubes = [(a, b) for a in range(m) for b in range(m)]
    with Pool(workers) as p:
        for tag, r, k, t in p.imap_unordered(check, cubes):
            print(tag, r, f"constraints={k}", f"t={t}s", flush=True)
    print("RECHECK DONE", flush=True)
