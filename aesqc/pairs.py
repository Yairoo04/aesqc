"""Parallelization-aware pair count r(f) — Eq. (rf) of mainV4.tex."""
import math

def fixed_bits(log2_D_F, k, MD_log2):
    """f = floor(log2(ceil(S^2))) where S = N_it * D_F / M_max.
    All computations in log-space to avoid 2^256 overflow."""
    log2_Nit = math.log2(math.pi / 4) + k / 2
    log2_S = log2_Nit + log2_D_F - MD_log2
    if log2_S <= 0:
        return 0  # serial regime
    log2_S2 = 2 * log2_S
    return math.floor(log2_S2)  # floor(log2(ceil(S^2))) ≈ floor(2*log2 S) for large S

def pair_count(k, f, eps_bits=0):
    """r(f) = max(1, ceil((k - f + eps_bits) / 128))."""
    return max(1, math.ceil((k - f + eps_bits) / 128))

def legacy_pair_count(k):
    """r_k = ceil(k/128) — Langenberg et al. convention."""
    return math.ceil(k / 128)

