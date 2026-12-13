# cross-check efxcheck (floats) against an exact count on random integer matrices
import random, subprocess, itertools, sys
rng = random.Random(3); n, m = 4, 8; bad = 0
for t in range(20):
    V = [[rng.choice([0, rng.randint(0, 50)]) for _ in range(m)] for _ in range(n)]
    out = subprocess.run(["./efxcheck", "0"], input=f"{n} {m}\n" + "\n".join(" ".join(map(str, r)) for r in V) + "\n", capture_output=True, text=True).stdout.split()
    c = 0
    for a in itertools.product(range(n), repeat=m):
        B = [[g for g in range(m) if a[g] == j] for j in range(n)]
        if all(not B[j] or sum(V[i][g] for g in B[i]) >= sum(V[i][g] for g in B[j]) - min(V[i][g] for g in B[j]) for i in range(n) for j in range(n) if i != j):
            c += 1
    bad += int(out[-1]) != c
    print(out[-1], c)
print("mismatches", bad)
