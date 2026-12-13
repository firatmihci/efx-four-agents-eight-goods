"""Independent exact check: does an additive goods instance admit an EFX allocation
in the #411 sense (for all i != j and every g in X_j: v_i(X_i) >= v_i(X_j) - v_i(g))?
usage: python3 verify.py "row1;row2;..."   (rows of nonnegative integers)"""
import sys, itertools
V=[[int(x) for x in r.split()] for r in sys.argv[1].split(';') if r.strip()]
n,m=len(V),len(V[0])
def efx(alloc):
    B=[[g for g in range(m) if alloc[g]==j] for j in range(n)]
    for i in range(n):
        own=sum(V[i][g] for g in B[i])
        for j in range(n):
            if i==j or not B[j]: continue
            other=sum(V[i][g] for g in B[j])
            if own < other - min(V[i][g] for g in B[j]): return False
    return True
cnt=sum(1 for a in itertools.product(range(n),repeat=m) if efx(a))
print(f"n={n} m={m} EFX allocations: {cnt}")
