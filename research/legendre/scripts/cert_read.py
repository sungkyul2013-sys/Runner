#!/usr/bin/env python3
"""Reads a sieve certificate (format: CERT_SPEC_KO.md) and checks its form, not its mathematics.

For every level-2 box (T ... TE) it
  * parses the tree with the grammar of CERT_SPEC_KO.md section 3 (any deviation is an error),
  * adds up the loss leaves (B/P/X "disc L" and "C val L") and compares the sum with the TE value,
  * compares each container's claimed total (BE, QR, RE, PE) with the sum of the leaves inside it,
  * checks that the pieces of every partition are contiguous (reports the largest gap and overlap).
It does NOT re-check any certification, any z level or any loss bound: that is the independent checker's job.
It also prints a content digest that does not depend on the order in which the boxes were written:
md5 of the lines "idx md5(box text)" sorted by idx (box text = the lines from T to TE, newline-terminated).

usage: python3 cert_read.py CERT[.gz] [--boxes N] [--perbox FILE]   (FILE gets "idx md5 TE" per box)
"""
import gzip
import hashlib
import sys

REL = 1e-9          # tolerance for comparing a container's claimed total with the sum of its leaves
ABS = 1e-15


class Bad(Exception):
    pass


class Reader:
    def __init__(self, it):
        self.it = it
        self.line = None
        self.lineno = 0
        self.stats = {}
        self.max_gap = 0.0
        self.max_overlap = 0.0
        self.gaps = {}          # what -> [count of gaps, count at the upper end]
        self.next()

    def next(self):
        self.lineno += 1
        try:
            self.line = next(self.it).split()
        except StopIteration:
            self.line = None

    def take(self, tag):
        t = self.line
        if t is None or t[0] != tag:
            raise Bad("line %d: expected %s, got %s" % (self.lineno, tag, " ".join(t) if t else "EOF"))
        self.next()
        return t

    def count(self, key):
        self.stats[key] = self.stats.get(key, 0) + 1

    def close_enough(self, claimed, got, what):
        if abs(claimed - got) > REL * abs(claimed) + ABS:
            raise Bad("line %d: %s claims %.17g, leaves sum to %.17g" % (self.lineno, what, claimed, got))

    def cover(self, pieces, lo, hi, what):
        """pieces: list of (l, u); checks contiguity from lo to hi (records gaps and overlaps)."""
        if not pieces:
            raise Bad("line %d: %s has no pieces" % (self.lineno, what))
        ps = sorted(pieces)
        cur = lo
        for l, u in ps:
            if l > cur:
                self.max_gap = max(self.max_gap, l - cur)
                self.gaps.setdefault(what, [0, 0])[0] += 1
            elif l < cur:
                self.max_overlap = max(self.max_overlap, cur - l)
            cur = max(cur, u)
        if cur < hi:
            self.max_gap = max(self.max_gap, hi - cur)
            g = self.gaps.setdefault(what, [0, 0])
            g[0] += 1
            g[1] += 1

    # ---- B nodes (box terms); returns the loss of the subtree
    def bnode(self, n):
        t = self.take("B")
        if int(t[1]) != n:
            raise Bad("line %d: B level %s, expected %d" % (self.lineno - 1, t[1], n))
        box = [float(v) for v in t[2:2 + 2 * n]]
        how = t[2 + 2 * n]
        rest = t[3 + 2 * n:]
        self.count("B%d %s" % (n, how))
        if how in ("empty", "b1b2"):
            return 0.0
        if how in ("dc", "pcd"):
            float(rest[0])
            return 0.0
        if how == "disc":
            if n % 2:
                raise Bad("line %d: discard of a negative term (level %d)" % (self.lineno - 1, n))
            return float(rest[0])
        if how == "split":
            k = int(rest[0])
            a, b = clip(box, n)
            kids = []
            tot = 0.0
            for _ in range(k):
                kb = self.line
                kids.append([float(v) for v in kb[2:2 + 2 * n]])
                tot += self.bnode(n)
            self.check_split(a, b, kids, n)
            return tot
        if how == "dec":
            z = float(rest[0])
            a, b = clip(box, n)
            tot, pieces, leaves = self.qsection(level=n + 1, ctx="main", pb=b)
            self.cover(pieces, z, b[n - 1], "dec slices")
            self.take("QE")
            k = 0
            while self.line is not None and self.line[0] == "G":
                g = self.take("G")
                l, u, z3 = float(g[1]), float(g[2]), float(g[3])
                if k >= len(leaves) or (l, u, z3) != leaves[k]:
                    raise Bad("line %d: group does not match the dec leaf %d" % (self.lineno - 1, k))
                k += 1
                p4 = []
                while self.line[0] == "B":
                    kb = [float(v) for v in self.line[2:2 + 2 * (n + 2)]]
                    p4.append((kb[2 * (n + 1)], kb[2 * (n + 1) + 1]))
                    tot += self.bnode(n + 2)
                self.take("GE")
                self.cover(p4, z3, u, "G children")
            if k != len(leaves):
                raise Bad("line %d: %d dec leaves but %d groups" % (self.lineno, len(leaves), k))
            e = self.take("BE")
            self.close_enough(float(e[1]), tot, "BE (dec)")
            return tot
        if how == "rr4":
            if n != 4:
                raise Bad("line %d: rr4 at level %d" % (self.lineno - 1, n))
            c = self.take("C")
            tot = float(c[2]) if c[1] == "val" else 0.0
            if c[1] not in ("val", "pcd"):
                raise Bad("line %d: bad C record" % (self.lineno - 1))
            tot += self.rrec(clip(box, n)[1])
            e = self.take("BE")
            self.close_enough(float(e[1]), tot, "BE (rr4)")
            return tot
        raise Bad("line %d: unknown B treatment %s" % (self.lineno - 1, how))

    def check_split(self, a, b, kids, n):
        # the children must be the 4 boxes obtained by halving two coordinates i < j of the clipped parent (a, b);
        # boxes are compared after clipping (a record may show the box as received or as clipped: same region)
        got = sorted(tuple(flat(*clip(k, n))) for k in kids)
        for i in range(n):
            for j in range(i + 1, n):
                exp = []
                for hi_i in (0, 1):
                    for hi_j in (0, 1):
                        ea, eb = list(a), list(b)
                        for d, hi in ((i, hi_i), (j, hi_j)):
                            m = 0.5 * (a[d] + b[d])
                            if hi:
                                ea[d] = m
                            else:
                                eb[d] = m
                        exp.append(tuple(flat(*clip(flat(ea, eb), n))))
                if sorted(exp) == got:
                    return
        raise Bad("line %d: split children are not the halves of two coordinates" % self.lineno)

    # ---- Q slice sections; returns (loss, top-level pieces)
    def qsection(self, level, ctx, pb=None):
        """pb: upper ends of the parent's list (clipped), needed for role reversals inside the slices.
        Returns (loss, top-level pieces, dec leaves (l, u, z) in order)."""
        tot = 0.0
        pieces = []
        leaves = []
        while self.line is not None and self.line[0] == "Q":
            l, u = float(self.line[1]), float(self.line[2])
            pieces.append((l, u))
            tot += self.qnode(level, ctx, pb, leaves)
        return tot, pieces, leaves

    def qnode(self, level, ctx, pb, leaves):
        t = self.take("Q")
        l, u, how = float(t[1]), float(t[2]), t[3]
        self.count("Q %s" % how)
        if how == "dec":
            leaves.append((l, u, float(t[4])))
            return 0.0
        if how in ("tiny", "empty", "dc", "pcd"):
            return 0.0
        if how == "bisect":
            m = 0.5 * (l + u)
            if float(self.line[1]) != l or float(self.line[2]) != m:
                raise Bad("line %d: bisect child 1 is not [l, m]" % self.lineno)
            tot = self.qnode(level, ctx, pb, leaves)
            if float(self.line[1]) != m or float(self.line[2]) != u:
                raise Bad("line %d: bisect child 2 is not [m, u]" % self.lineno)
            return tot + self.qnode(level, ctx, pb, leaves)
        if how in ("rr3", "rr3c", "rr3c3", "pcdrr3"):
            if ctx != "main" or level != 3:
                raise Bad("line %d: role reversal outside a level-3 slice" % (self.lineno - 1))
            parts = {"rr3": ["p"], "rr3c": ["p", "c2"], "rr3c3": ["p", "c2", "c3"], "pcdrr3": ["p"]}[how]
            tot = 0.0
            for part in parts:
                if self.line[0] != "R" or self.line[1] != part:
                    raise Bad("line %d: expected R %s" % (self.lineno, part))
                tot += self.rrec(list(pb) + [u])
            e = self.take("QR")
            self.close_enough(float(e[1]), tot, "QR")
            return tot
        raise Bad("line %d: unknown Q treatment %s" % (self.lineno - 1, how))

    # ---- R records (role reversal of one part)
    def rrec(self, fb):
        """fb: upper ends of the list whose variable I is reversed."""
        t = self.take("R")
        part, how = t[1], t[2]
        self.count("R %s %s" % (part, how))
        if how in ("empty", "none", "zero", "zero2", "pcd", "full"):
            return 0.0
        if how != "rev":
            raise Bad("line %d: unknown R treatment %s" % (self.lineno - 1, how))
        nrho = {"p": 3, "c2": 4, "c3": 5, "p4": 4}[part]
        if len(t) != 7 + 2 * nrho:
            raise Bad("line %d: R %s rev has %d fields" % (self.lineno - 1, part, len(t)))
        I, z = int(t[3]), float(t[4])
        top = 0.5 * fb[I]
        if part == "p4":
            tot, pieces, leaves = self.qsection(level=5, ctx="rr")
            self.cover(pieces, z, top, "rr4 p5 slices")
            self.take("QE")
            tot += self.xgroups(leaves)
        else:
            pl, pu = float(self.line[1]), float(self.line[2])
            if pl != z or pu != top:
                raise Bad("line %d: P tree is not [z', beta_I/2]" % self.lineno)
            tot = self.pnode()
        e = self.take("RE")
        self.close_enough(float(e[1]), tot, "RE")
        return tot

    def pnode(self):
        t = self.take("P")
        l, u, how = float(t[1]), float(t[2]), t[3]
        self.count("P %s" % how)
        if how in ("tiny", "empty", "dc", "pcd"):
            return 0.0
        if how == "disc":
            return float(t[4])
        if how == "bisect":
            m = 0.5 * (l + u)
            if float(self.line[1]) != l or float(self.line[2]) != m:
                raise Bad("line %d: P bisect child 1 is not [l, m]" % self.lineno)
            tot = self.pnode()
            if float(self.line[1]) != m or float(self.line[2]) != u:
                raise Bad("line %d: P bisect child 2 is not [m, u]" % self.lineno)
            return tot + self.pnode()
        if how == "six":
            tot, pieces, leaves = self.qsection(level=5, ctx="rr")
            self.cover(pieces, float(t[4]), u, "six p5 slices")
            self.take("QE")
            tot += self.xgroups(leaves)
            e = self.take("PE")
            self.close_enough(float(e[1]), tot, "PE")
            return tot
        raise Bad("line %d: unknown P treatment %s" % (self.lineno - 1, how))

    def xgroups(self, leaves):
        tot = 0.0
        k = 0
        while self.line is not None and self.line[0] == "G":
            g = self.take("G")
            z = float(g[3])
            if k >= len(leaves) or (float(g[1]), float(g[2]), z) != leaves[k]:
                raise Bad("line %d: group does not match the dec leaf %d" % (self.lineno - 1, k))
            k += 1
            pieces = []
            while self.line[0] == "X":
                x = self.take("X")
                pieces.append((float(x[1]), float(x[2])))
                self.count("X %s" % x[3])
                if x[3] == "disc":
                    tot += float(x[4])
                elif x[3] not in ("empty", "dc", "pcd"):
                    raise Bad("line %d: unknown X treatment" % (self.lineno - 1))
            self.take("GE")
            self.cover(pieces, z, float(g[2]), "X boxes")
        if k != len(leaves):
            raise Bad("line %d: %d dec leaves but %d groups" % (self.lineno, len(leaves), k))
        return tot


def flat(a, b):
    out = []
    for x, y in zip(a, b):
        out += [x, y]
    return out


def clip(box, n):
    a = [box[2 * i] for i in range(n)]
    b = [box[2 * i + 1] for i in range(n)]
    for i in range(n - 2, -1, -1):
        a[i] = max(a[i], a[i + 1])
    for i in range(n - 1):
        b[i + 1] = min(b[i + 1], b[i])
    return a, b


def main():
    path = sys.argv[1]
    limit = int(sys.argv[sys.argv.index("--boxes") + 1]) if "--boxes" in sys.argv else None
    perbox = sys.argv[sys.argv.index("--perbox") + 1] if "--perbox" in sys.argv else None
    f = gzip.open(path, "rt") if path.endswith(".gz") else open(path)
    raw = []

    def lines():
        for ln in f:
            raw.append(ln)
            yield ln
    r = Reader(lines())
    h = r.take("H")
    del raw[:-1]            # keep only the first T line (read ahead)
    print(" ".join(h[:3]), "...")
    nbox, total, worst = 0, 0.0, 0.0
    digests = []
    while r.line is not None:
        t = r.take("T")
        loss = r.bnode(2)
        e = r.take("TE")
        if e[1] != t[1]:
            raise Bad("line %d: TE %s closes T %s" % (r.lineno - 1, e[1], t[1]))
        box = raw[:-1] if r.line is not None else raw[:]
        del raw[:len(box)]
        if not box[-1].endswith("\n"):
            box[-1] += "\n"
        digests.append((int(t[1]), hashlib.md5("".join(box).encode()).hexdigest(), e[2]))
        claimed = float(e[2])
        worst = max(worst, abs(claimed - loss))
        r.close_enough(claimed, loss, "TE %s" % t[1])
        total += claimed
        nbox += 1
        if limit and nbox >= limit:
            break
    print("boxes %d  total loss (sum of TE) %.10f  max |TE - leaf sum| %.3g" % (nbox, total, worst))
    print("largest gap %.3g  largest overlap %.3g (partition pieces)" % (r.max_gap, r.max_overlap))
    for w in sorted(r.gaps):
        print("  gaps in %-28s %d (of which at the upper end %d)" % (w, r.gaps[w][0], r.gaps[w][1]))
    digests.sort()
    if len(set(d[0] for d in digests)) != len(digests):
        raise Bad("a box index occurs twice")
    print("content digest %s" % hashlib.md5("".join("%d %s\n" % (i, d) for i, d, _ in digests).encode()).hexdigest())
    if perbox:
        with open(perbox, "w") as g:
            for i, d, te in digests:
                g.write("%d %s %s\n" % (i, d, te))
    for k in sorted(r.stats):
        print("  %-14s %d" % (k, r.stats[k]))


if __name__ == "__main__":
    try:
        main()
    except Bad as e:
        print("FORMAT ERROR:", e)
        sys.exit(1)
