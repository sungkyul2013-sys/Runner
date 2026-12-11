# Compare two per-box logs ("idx al0 be0 al1 be1 loss n2 n4 n6 n8 seconds"); args: base new [label]
import sys, gzip
def load(fn):
    op = gzip.open if fn.endswith(".gz") else open
    d = {}
    with op(fn, "rt") as f:
        for line in f:
            t = line.split()
            if len(t) < 10 or not t[0].isdigit(): continue
            d[int(t[0])] = [float(v) for v in t[1:10]] + [float(t[10]) if len(t) > 10 else 0.0]
    return d
a, b = load(sys.argv[1]), load(sys.argv[2])
common = sorted(set(a) & set(b))
print(f"boxes: base {len(a)}, new {len(b)}, common {len(common)}")
for name, k in (("loss", 4), ("n2", 5), ("n4", 6), ("n6", 7)):
    sa = sum(a[i][k] for i in common); sb = sum(b[i][k] for i in common)
    print(f"  {name:4s} base {sa:.10f}  new {sb:.10f}  diff {sb - sa:+.10f}")
print(f"  cpu  base {sum(a[i][9] for i in common):.0f}s  new {sum(b[i][9] for i in common):.0f}s")
diffs = [(b[i][4] - a[i][4], i) for i in common]
up = sorted([d for d in diffs if d[0] > 1e-13], reverse=True)
dn = sorted([d for d in diffs if d[0] < -1e-13])
print(f"  boxes changed: up {len(up)} (sum {sum(d for d, _ in up):+.10f}), down {len(dn)} (sum {sum(d for d, _ in dn):+.10f}), equal {len(common) - len(up) - len(dn)}")
for lab, lst in (("largest increases", up[:8]), ("largest decreases", dn[:8])):
    if lst:
        print("  " + lab + ":")
        for d, i in lst:
            print(f"    box {i:5d} p=[{a[i][0]:.3f},{a[i][1]:.3f}] q=[{a[i][2]:.3f},{a[i][3]:.3f}]  {a[i][4]:.6e} -> {b[i][4]:.6e} ({d:+.3e})")
