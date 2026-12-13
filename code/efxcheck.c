/* efxcheck: read n m and an n x m matrix of doubles from stdin, enumerate all
   n^m complete allocations, print up to K allocations that are EFX (as m digits
   in base n, digit g = owner of good g), then "END count".
   EFX here: for all i != j, all g in X_j: v_i(X_i) >= v_i(X_j) - v_i(g), with
   tolerance eps (an allocation within eps is reported as EFX, which is the safe
   direction for the CEGAR loop: any allocation may be added as a constraint). */
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    int K = argc > 1 ? atoi(argv[1]) : 64;
    double eps = 1e-12;
    int n, m;
    if (scanf("%d %d", &n, &m) != 2) return 1;
    double v[8][16];
    for (int i = 0; i < n; i++)
        for (int g = 0; g < m; g++) scanf("%lf", &v[i][g]);
    long total = 1;
    for (int g = 0; g < m; g++) total *= n;
    int a[16];
    long found = 0;
    for (long code = 0; code < total; code++) {
        long c = code;
        for (int g = 0; g < m; g++) { a[g] = c % n; c /= n; }
        /* bundle value of agent i for bundle j, and min good value of i in bundle j */
        double val[8][8], mn[8][8];
        int cnt[8];
        for (int j = 0; j < n; j++) cnt[j] = 0;
        for (int i = 0; i < n; i++)
            for (int j = 0; j < n; j++) { val[i][j] = 0; mn[i][j] = 1e300; }
        for (int g = 0; g < m; g++) {
            int j = a[g]; cnt[j]++;
            for (int i = 0; i < n; i++) {
                val[i][j] += v[i][g];
                if (v[i][g] < mn[i][j]) mn[i][j] = v[i][g];
            }
        }
        int ok = 1;
        for (int i = 0; i < n && ok; i++)
            for (int j = 0; j < n && ok; j++) {
                if (i == j || cnt[j] == 0) continue;
                if (val[i][i] < val[i][j] - mn[i][j] - eps) ok = 0;
            }
        if (ok) {
            if (found < K) {
                for (int g = 0; g < m; g++) printf("%d", a[g]);
                printf("\n");
            }
            found++;
        }
    }
    printf("END %ld\n", found);
    return 0;
}
