"""Second re-check, independent of the z3 Python API used by the search.

For each cube (c1, c2) this script writes a plain SMT-LIB 2 file (logic QF_LRA)
from the stored allocation list and runs a separate z3 binary on it. The
encoding is written from the mathematical statement, not from cegar_par.py:

  base:   v[i][g] >= 0, sum_g v[i][g] = 1 for every agent i,
          v[0][0] >= v[0][1] >= ... >= v[0][m-1],
          v[1][0] >= v[2][0] >= ... >= v[n-1][0],
          v[1][c1] >= v[1][g] and v[2][c2] >= v[2][g] for every good g;
  clause for an allocation A (A not EFX):
          OR over i != j, g in A_j of  v_i(A_i) + v_i(g) < v_i(A_j).

Expected answer for every cube: unsat.
Negative controls (--controls): the base constraints alone, and the base with
the last tenth of the allocation list removed, should both be sat.

Usage: python smt2_check.py n m STATE_DIR Z3_BINARY [c1,c2 ...] [--controls]
       (no cube list means all m*m cubes)
"""
import os, subprocess, sys, time

args = [a for a in sys.argv[1:] if not a.startswith("--")]
controls = "--controls" in sys.argv
n, m, state, z3bin = int(args[0]), int(args[1]), args[2], args[3]
cubes = [tuple(int(x) for x in c.split(",")) for c in args[4:]] or \
        [(a, b) for a in range(m) for b in range(m)]
tmp = os.environ.get("SMT2_TMP", ".")


def var(i, g):
    return f"v{i}_{g}"


def bsum(i, goods):
    goods = list(goods)
    if not goods:
        return "0.0"
    if len(goods) == 1:
        return var(i, goods[0])
    return "(+ " + " ".join(var(i, g) for g in goods) + ")"


def smt(c1, c2, allocs):
    out = ["(set-logic QF_LRA)"]
    out += [f"(declare-fun {var(i, g)} () Real)" for i in range(n) for g in range(m)]
    for i in range(n):
        out += [f"(assert (>= {var(i, g)} 0.0))" for g in range(m)]
        out.append(f"(assert (= {bsum(i, range(m))} 1.0))")
    out += [f"(assert (>= {var(0, g)} {var(0, g + 1)}))" for g in range(m - 1)]
    out += [f"(assert (>= {var(i, 0)} {var(i + 1, 0)}))" for i in range(1, n - 1)]
    for g in range(m):
        out.append(f"(assert (>= {var(1, c1)} {var(1, g)}))")
        out.append(f"(assert (>= {var(2, c2)} {var(2, g)}))")
    for a in allocs:
        B = [[g for g in range(m) if a[g] == j] for j in range(n)]
        lits = []
        for i in range(n):
            for j in range(n):
                if i != j:
                    for g in B[j]:
                        lits.append(f"(< (+ {bsum(i, B[i])} {var(i, g)}) {bsum(i, B[j])})")
        out.append("(assert (or " + " ".join(lits) + "))")
    out.append("(check-sat)")
    return "\n".join(out) + "\n"


def solve(name, text):
    path = os.path.join(tmp, name + ".smt2")
    open(path, "w").write(text)
    t0 = time.time()
    r = subprocess.run([z3bin, path], capture_output=True, text=True).stdout.strip()
    os.remove(path)
    return r, round(time.time() - t0)


for c1, c2 in cubes:
    tag = f"n{n}m{m}_c{c1}_{c2}"
    allocs = []
    for line in open(os.path.join(state, tag + ".allocs")):
        line = line.strip()
        assert len(line) == m and set(line) <= set(map(str, range(n))), line
        allocs.append(tuple(int(ch) for ch in line))
    r, t = solve(tag, smt(c1, c2, allocs))
    print(tag, r, f"clauses={len(allocs)}", f"t={t}s", flush=True)
    if controls:
        r0, _ = solve(tag + "_base", smt(c1, c2, []))
        k = len(allocs) - len(allocs) // 10
        r1, _ = solve(tag + "_cut", smt(c1, c2, allocs[:k]))
        print(f"  control base-only: {r0}   control first {k} of {len(allocs)} clauses: {r1}", flush=True)
