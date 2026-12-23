"""Loads the two-person recordings with an unpickler that can only build numpy arrays."""
import pickle, numpy as np
class Safe(pickle.Unpickler):
    OK = {('numpy.core.multiarray', '_reconstruct'), ('numpy._core.multiarray', '_reconstruct'), ('numpy', 'ndarray'), ('numpy', 'dtype'), ('numpy.core.multiarray', 'scalar'), ('numpy._core.multiarray', 'scalar'), ('numpy.core.numeric', '_frombuffer'), ('numpy._core.numeric', '_frombuffer'), ('_codecs', 'encode')}
    def find_class(s, m, n):
        if (m, n) not in s.OK: raise pickle.UnpicklingError(f'not allowed: {m}.{n}')
        return super().find_class(m, n)
def load(p): return Safe(open(p, 'rb')).load()
