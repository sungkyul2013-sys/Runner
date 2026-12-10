import struct
import time
import numpy as np
from scipy.optimize import linprog

TAU = 0.5
T1TOL = -1e-9
T2TOL = -1e-12
T57TOL = -1e-9
EPS = 1e-9


def build_base_cands_t(al, au, kit=2):
    """Exact port of build_cands_base from tablegen_prop12.cpp."""
    # Each candidate is (prop12_mask, list of (c0, A[3], B[3]))
    cands = [(0, [(TAU, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))])]
    ks = (1, 2, 3, 4, 5, 6, 8)
    for mask in range(1, 8):
        p = sum(al[k] for k in range(3) if mask & (1 << k))
        p_max = sum(au[k] for k in range(3) if mask & (1 << k))
        if p <= 0.0:
            continue
        wmax = min(80, max(12, int(np.ceil(1.0 / p))))
        m0 = 1.0 if (mask & 1) else 0.0
        m1 = 1.0 if (mask & 2) else 0.0
        m2 = 1.0 if (mask & 4) else 0.0
        for w in range(1, wmax + 1):
            if w * p > 3.0 + 1e-12:
                break
            w0, w1, w2 = w * m0, w * m1, w * m2
            cands.append((0, [
                (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                (TAU, (1*w0, 1*w1, 1*w2), (-2*w0, -2*w1, -2*w2)),
            ]))
            if kit >= 1:
                cands.append((0, [
                    (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                    (TAU, (4*w0, 4*w1, 4*w2), (-6*w0, -6*w1, -6*w2)),
                ]))
            if kit >= 2:
                cands.append((0, [
                    (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                    (0.0, (3.6*w0, 3.6*w1, 3.6*w2), (-4*w0, -4*w1, -4*w2)),
                    (TAU, (2.4*w0, 2.4*w1, 2.4*w2), (-4*w0, -4*w1, -4*w2)),
                ]))
            if kit >= 2 and w * p >= (5.0 / 6.0) * TAU and w * p_max <= TAU:
                for k_gm in ks:
                    c1 = k_gm / (k_gm + 1.0)
                    c2 = 2.0 / (4.0 * k_gm + 3.0)
                    d2 = (4.0 * k_gm) / (4.0 * k_gm + 3.0)
                    cands.append((mask, [
                        (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                        (0.5*TAU, (3*w0, 3*w1, 3*w2), (-4*w0, -4*w1, -4*w2)),
                        (c1*TAU, (4*c1*w0, 4*c1*w1, 4*c1*w2), (-6*c1*w0, -6*c1*w1, -6*c1*w2)),
                        (c2*TAU, (5*d2*w0, 5*d2*w1, 5*d2*w2), (-6*d2*w0, -6*d2*w1, -6*d2*w2)),
                    ]))
    return cands


def build_base_cands_z(al, au):
    """Exact port of base candidates (a_bounds + bc_bounds) from zeta_tablegen_prop12.cpp."""
    cands = [
        (0, [(TAU, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))]),
        (0, [(TAU, (2.0, 0.0, 0.0), (-4.0, 0.0, 0.0))]),
        (0, [(2.0 * TAU, (6.0, 0.0, 0.0), (-12.0, 0.0, 0.0))]),
    ]
    ks = (1, 2, 3, 4, 5, 6, 8)
    for mask in range(1, 8):
        p = sum(al[k] for k in range(3) if mask & (1 << k))
        p_max = sum(au[k] for k in range(3) if mask & (1 << k))
        if p <= 0.0:
            continue
        wmax = min(30, max(8, int(np.ceil(1.0 / p))))
        m0 = 1.0 if (mask & 1) else 0.0
        m1 = 1.0 if (mask & 2) else 0.0
        m2 = 1.0 if (mask & 4) else 0.0
        for w in range(1, wmax + 1):
            if w * p > 3.0 + 1e-12:
                break
            w0, w1, w2 = w * m0, w * m1, w * m2
            cands.append((0, [
                (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                (TAU, (1*w0, 1*w1, 1*w2), (-2*w0, -2*w1, -2*w2)),
            ]))
            cands.append((0, [
                (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                (TAU, (4*w0, 4*w1, 4*w2), (-6*w0, -6*w1, -6*w2)),
            ]))
            cands.append((0, [
                (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                (0.0, (3.6*w0, 3.6*w1, 3.6*w2), (-4*w0, -4*w1, -4*w2)),
                (TAU, (2.4*w0, 2.4*w1, 2.4*w2), (-4*w0, -4*w1, -4*w2)),
            ]))
            if w * p >= (5.0 / 6.0) * TAU and w * p_max <= TAU:
                for k_gm in ks:
                    c1 = k_gm / (k_gm + 1.0)
                    c2 = 2.0 / (4.0 * k_gm + 3.0)
                    d2 = (4.0 * k_gm) / (4.0 * k_gm + 3.0)
                    cands.append((mask, [
                        (0.0, (2*w0, 2*w1, 2*w2), (-2*w0, -2*w1, -2*w2)),
                        (0.5*TAU, (3*w0, 3*w1, 3*w2), (-4*w0, -4*w1, -4*w2)),
                        (c1*TAU, (4*c1*w0, 4*c1*w1, 4*c1*w2), (-6*c1*w0, -6*c1*w1, -6*c1*w2)),
                        (c2*TAU, (5*d2*w0, 5*d2*w1, 5*d2*w2), (-6*d2*w0, -6*d2*w1, -6*d2*w2)),
                    ]))
    return cands


def pack_cands(cands):
    """Pack candidates into flat numpy arrays for fast vectorized evaluation."""
    masks = np.array([c[0] for c in cands], dtype=np.int32)
    n_cands = len(cands)
    term_c0 = []
    term_A = []
    term_B = []
    term_cid = []
    for cid, (_, terms) in enumerate(cands):
        for c0, A, B in terms:
            term_c0.append(c0)
            term_A.append(A)
            term_B.append(B)
            term_cid.append(cid)
    return (
        masks,
        n_cands,
        np.array(term_c0, dtype=np.float64),
        np.array(term_A, dtype=np.float64),
        np.array(term_B, dtype=np.float64),
        np.array(term_cid, dtype=np.int32),
    )


def eval_cands_box(packed, r, al, au, sl, su, x_list):
    """
    For a given (al, au) and (sl, su), compute per-candidate worst-case values:
    - val57: shape (n_cands,)
    - val1[X], val2[X]: shape (n_cands,) for each X in x_list
    - valid: bool mask shape (n_cands,)
    """
    masks, n_cands, c0, A, B, cid = packed
    valid = np.ones(n_cands, dtype=bool)
    for k in range(3):
        if sl[k] < 0.7 - 1e-15:
            valid &= ((masks & (1 << k)) == 0)

    def maxdiff_terms(target_type, X):
        c0_adj = c0 - (TAU + r) if target_type == 2 else c0
        Ak = A.copy()
        Bk = B.copy()
        if target_type == 0:
            Ak -= 1.0
            Bk += 1.0
        else:
            for k in range(3):
                if k != X:
                    if target_type == 1:
                        Ak[:, k] -= 2.0
                        Bk[:, k] += 2.0
                    else:
                        Ak[:, k] -= 1.0
                        Bk[:, k] += 2.0
        # Evaluate 4 corners of (alpha_k, sigma_k) for k=0,1,2
        tot = c0_adj.copy()
        for k in range(3):
            v1 = al[k] * (Ak[:, k] + Bk[:, k] * sl[k])
            v2 = al[k] * (Ak[:, k] + Bk[:, k] * su[k])
            v3 = au[k] * (Ak[:, k] + Bk[:, k] * sl[k])
            v4 = au[k] * (Ak[:, k] + Bk[:, k] * su[k])
            tot += np.maximum(np.maximum(v1, v2), np.maximum(v3, v4))
        out = np.full(n_cands, -1e9, dtype=np.float64)
        np.maximum.at(out, cid, tot)
        return out

    v57 = maxdiff_terms(0, 0)
    if np.any(v57[valid] <= T57TOL):
        return True, None, None, valid

    v1_dict = {}
    v2_dict = {}
    for X in x_list:
        v1 = maxdiff_terms(1, X)
        v2 = maxdiff_terms(2, X)
        if np.any((v1[valid] <= T1TOL) & (v2[valid] <= T2TOL)):
            return True, None, None, valid
        v1_dict[X] = v1
        v2_dict[X] = v2
    return False, v1_dict, v2_dict, valid


def lp_feasible_2d(v1, v2, tol1, tol2):
    """
    Check if there exists lambda >= 0, sum(lambda) = 1 such that:
    sum(lambda * v1) <= tol1 and sum(lambda * v2) <= tol2.
    Uses scipy.optimize.linprog after quick necessary checks.
    """
    if np.min(v1) > tol1 or np.min(v2) > tol2:
        return False
    if np.any((v1 <= tol1) & (v2 <= tol2)):
        return True
    m = len(v1)
    res = linprog(
        c=np.zeros(m),
        A_ub=np.vstack([v1, v2]),
        b_ub=np.array([tol1, tol2]),
        A_eq=np.ones((1, m)),
        b_eq=np.array([1.0]),
        bounds=(0.0, None),
        method="highs",
    )
    return bool(res.success)


def lp_passes_box(packed, r, al, au, sl, su, x_list):
    passed, v1_dict, v2_dict, valid = eval_cands_box(packed, r, al, au, sl, su, x_list)
    if passed:
        return True
    for X in x_list:
        if lp_feasible_2d(v1_dict[X][valid], v2_dict[X][valid], T1TOL, T2TOL):
            return True
    return False


# Prebuild 9x9x9 grid points
GRID_PTS = np.array(
    [(0.1 * i0, 0.1 * i1, 0.1 * i2) for i0 in range(9) for i1 in range(9) for i2 in range(9)],
    dtype=np.float64,
)


def check_grid_necessary(packed, r, am, x_list):
    """Check all 729 grid points at alpha=am using exact LP."""
    # Vectorized evaluation of all terms at all 729 points
    masks, n_cands, c0, A, B, cid = packed
    # valid mask for each of 729 points: shape (729, n_cands)
    valid = np.ones((729, n_cands), dtype=bool)
    for k in range(3):
        lt07 = GRID_PTS[:, k] < 0.7 - 1e-15
        bad_mask = (masks & (1 << k)) != 0
        valid[np.ix_(lt07, bad_mask)] = False

    # Base linear term: c0 + sum_k am[k] * A[k] + sum_k (am[k] * B[k]) * sigma[k]
    # Check Type 0
    A0 = A - 1.0
    B0 = B + 1.0
    vals0 = c0[None, :] + (am @ A0.T)[None, :] + GRID_PTS @ (am[None, :] * B0).T  # (729, n_terms)
    cand_v0 = np.full((729, n_cands), -1e9, dtype=np.float64)
    for idx_t in range(len(cid)):
        c_i = cid[idx_t]
        cand_v0[:, c_i] = np.maximum(cand_v0[:, c_i], vals0[:, idx_t])
    pass0 = np.any(np.where(valid, cand_v0, 1e9) <= T57TOL, axis=1)

    remaining = np.where(~pass0)[0]
    if len(remaining) == 0:
        return True

    # For remaining points, check X in x_list
    pts_rem = GRID_PTS[remaining]
    valid_rem = valid[remaining]
    n_rem = len(remaining)

    for X in x_list:
        if n_rem == 0:
            break
        A1 = A.copy()
        B1 = B.copy()
        A2 = A.copy()
        B2 = B.copy()
        for k in range(3):
            if k != X:
                A1[:, k] -= 2.0
                B1[:, k] += 2.0
                A2[:, k] -= 1.0
                B2[:, k] += 2.0
        vals1 = c0[None, :] + (am @ A1.T)[None, :] + pts_rem @ (am[None, :] * B1).T
        vals2 = (c0 - (TAU + r))[None, :] + (am @ A2.T)[None, :] + pts_rem @ (am[None, :] * B2).T
        cv1 = np.full((n_rem, n_cands), -1e9, dtype=np.float64)
        cv2 = np.full((n_rem, n_cands), -1e9, dtype=np.float64)
        for idx_t in range(len(cid)):
            c_i = cid[idx_t]
            cv1[:, c_i] = np.maximum(cv1[:, c_i], vals1[:, idx_t])
            cv2[:, c_i] = np.maximum(cv2[:, c_i], vals2[:, idx_t])
        # Quick single-candidate pass
        single_ok = np.any(valid_rem & (cv1 <= T1TOL) & (cv2 <= T2TOL), axis=1)
        still_rem = []
        for idx_r in range(n_rem):
            if single_ok[idx_r]:
                continue
            vr = valid_rem[idx_r]
            if not lp_feasible_2d(cv1[idx_r, vr], cv2[idx_r, vr], T1TOL, T2TOL):
                still_rem.append(idx_r)
        if not still_rem:
            n_rem = 0
            break
        pts_rem = pts_rem[still_rem]
        valid_rem = valid_rem[still_rem]
        n_rem = len(still_rem)

    return n_rem == 0


def octree_lp(packed, r, al, au, x_list, max_depth=7):
    def rec(sl, su, depth):
        if lp_passes_box(packed, r, al, au, sl, su, x_list):
            return True
        if depth >= max_depth:
            return False
        sm = [0.5 * (sl[k] + su[k]) for k in range(3)]
        for octant in range(8):
            nsl = [sm[k] if (octant & (1 << k)) else sl[k] for k in range(3)]
            nsu = [su[k] if (octant & (1 << k)) else sm[k] for k in range(3)]
            if not rec(nsl, nsu, depth + 1):
                return False
        return True
    return rec([0.0, 0.0, 0.0], [0.8, 0.8, 0.8], 0)


def check_cell_lp(al, au, r, is_zeta=False, max_depth=7):
    x_list = [1, 2] if is_zeta else [0, 1, 2]
    cands = build_base_cands_z(al, au) if is_zeta else build_base_cands_t(al, au, kit=2)
    packed = pack_cands(cands)
    am = np.array([0.5 * (al[k] + au[k]) for k in range(3)], dtype=np.float64)
    if not check_grid_necessary(packed, r, am, x_list):
        return False, "grid_fail"
    if octree_lp(packed, r, al, au, x_list, max_depth=max_depth):
        return True, "octree_pass"
    return False, "octree_fail"


if __name__ == "__main__":
    # Quick benchmark on 50 boundary cells of z0575 and t0575
    t0 = time.time()
    with open("/working_dir/c_db188b1e0eadcd0e/exp_combined/z0575_1000_prop12.bin", "rb") as f:
        N, r0, kit = struct.unpack("<idi", f.read(16))
        Z = np.frombuffer(f.read(), dtype=np.uint8).reshape(N + 1, N + 1)

    # Find uncertified z cells adjacent to certified z cells
    z_boundary = []
    for i in range(250, N):
        for j in range(0, N - i):
            if Z[i, j] == 0:
                if (i + 1 < N and Z[i + 1, j] == 1) or (j > 0 and Z[i, j - 1] == 1) or (j + 1 < N - i and Z[i, j + 1] == 1):
                    z_boundary.append((i, j))
    print(f"z0575 uncertified boundary cells: {len(z_boundary)}")
    pass_cnt = 0
    for idx, (i, j) in enumerate(z_boundary[:50]):
        al = [i / N, j / N, max(0.0, 1.0 - (i + j + 2) / N)]
        au = [(i + 1) / N, (j + 1) / N, 1.0 - (i + j) / N]
        ok, why = check_cell_lp(al, au, 0.0575, is_zeta=True)
        if ok:
            pass_cnt += 1
    print(f"Tested 50 z0575 boundary cells at r=0.0575: {pass_cnt}/50 certified by exact LP ({time.time()-t0:.2f}s)")
