"""Play a fitted performance on another face. Writes per-frame vertices (metres, y-up) in the head's own upright frame."""
import sys, numpy as np
import perf_fit as pf


def upright(R):
    """Camera frame -> actor frame: average neck orientation becomes the identity."""
    U, _, Vt = np.linalg.svd(R[:, 0].mean(0)); return U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt


def apply(gnm, base, fit, out, gain=1., ref=None):
    M = pf.Model(gnm, np.arange(17821)); id_ = np.load(base)['ids'].astype(np.float64); f = np.load(fit); R = f['R'].astype(np.float64); R0 = upright(R if ref is None else np.load(ref)['R'].astype(np.float64)); ex = f['expression'].astype(np.float64); V = np.empty((len(R), 17821, 3), np.float32)
    J = M.J + np.einsum('i,ijk->jk', id_, M.JI)
    for i in range(len(R)):
        Ri = R[i].copy(); Ri[0] = R0.T @ Ri[0]; V[i] = M.verts(id_, ex[i] * gain, Ri, J[0] * 0)
    np.savez(out, V=V, frames=f['frames'], R0=R0, neck=np.einsum('ij,njk->nik', R0.T, R[:, 0])); return V


if __name__ == '__main__': a = sys.argv[1:]; V = apply(a[0], a[1], a[2], a[3]); print(V.shape, V.min((0, 1)), V.max((0, 1)))
