"""Solver-free spot check of the stored constraint sets.

If cube (c1, c2) is unsat, then every normalized, sorted valuation profile in
that cube has an EFX allocation among the cube's stored allocations. This
script draws random integer profiles (uniform, sparse with many zeros, and
near-identical rows, the hard case), brings each into canonical form (goods
sorted by agent 0, agents 1..n-1 sorted by their value of good 0), finds its
cube from the favourite goods of agents 1 and 2, and checks in exact integer
arithmetic that one of the stored allocations of that cube is EFX (strong
form: removing any good, zero-valued ones included). Scaling a row does not
change EFX or the cube, so rows are not normalized; all-zero rows are skipped
by the reduction and are not drawn here.

Usage: python spotcheck.py n m STATE_DIR [samples] [seed]
"""
import os, random, sys

n, m, state = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
samples = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
rng = random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 1)

lists = {}
for c1 in range(m):
    for c2 in range(m):
        tag = f"n{n}m{m}_c{c1}_{c2}"
        lists[(c1, c2)] = [tuple(int(ch) for ch in l.strip())
                           for l in open(os.path.join(state, tag + ".allocs")) if l.strip()]


def is_efx(V, a):
    B = [[g for g in range(m) if a[g] == j] for j in range(n)]
    for i in range(n):
        own = sum(V[i][g] for g in B[i])
        for j in range(n):
            if i != j and B[j]:
                if own < sum(V[i][g] for g in B[j]) - min(V[i][g] for g in B[j]):
                    return False
    return True


def canonical(V):
    order = sorted(range(m), key=lambda g: -V[0][g])
    W = [[row[g] for g in order] for row in V]
    rest = sorted(W[1:], key=lambda row: -row[0])
    return [W[0]] + rest


def draw(kind):
    if kind == "uniform":
        V = [[rng.randint(0, 100) for _ in range(m)] for _ in range(n)]
    elif kind == "sparse":
        V = [[rng.randint(0, 100) if rng.random() < 0.5 else 0 for _ in range(m)] for _ in range(n)]
    else:  # near-identical rows around a common base, the hard region
        base = [rng.randint(1, 1000) for _ in range(m)]
        V = [[max(0, b + rng.randint(-15, 15)) for b in base] for _ in range(n)]
    return V if all(any(row) for row in V) else None


done = fails = 0
counts = {"uniform": 0, "sparse": 0, "near-identical": 0}
while done < samples:
    kind = ("uniform", "sparse", "near-identical")[done % 3]
    V = draw(kind)
    if V is None:
        continue
    W = canonical(V)
    c1 = max(range(m), key=lambda g: W[1][g])
    c2 = max(range(m), key=lambda g: W[2][g])
    if not any(is_efx(W, a) for a in lists[(c1, c2)]):
        fails += 1
        print("FAIL", kind, W, flush=True)
    counts[kind] += 1
    done += 1
print(f"profiles={done} {counts} failures={fails}")
