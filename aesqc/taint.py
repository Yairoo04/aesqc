"""Taint-propagation specializer for subspace-aware oracle design (SAOD/PSO).
Reference: saod_taint_reference.py (supplementary material).
"""
import itertools, math, random

NR = {128: 10, 192: 12, 256: 14}
NK = {128: 4, 192: 6, 256: 8}

def analyse(k, fixed):
    """fixed: set of master-key byte indices (0..k/8-1) that are classical.
    Returns dict with quantum S-box counts and classical-register info."""
    nk, nr = NK[k], NR[k]
    nwords = 4 * (nr + 1)
    W = [[False] * 4 for _ in range(nwords)]
    for i in range(nk):
        for j in range(4):
            W[i][j] = (4 * i + j) in fixed
    key_sb = 0
    for i in range(nk, nwords):
        if i % nk == 0:
            for j in range(4):
                src = W[i - 1][(j + 1) % 4]
                if not src:
                    key_sb += 1
            for j in range(4):
                W[i][j] = W[i - nk][j] and W[i - 1][(j + 1) % 4]
        elif nk > 6 and i % nk == 4:
            for j in range(4):
                if not W[i - 1][j]:
                    key_sb += 1
            for j in range(4):
                W[i][j] = W[i - nk][j] and W[i - 1][j]
        else:
            for j in range(4):
                W[i][j] = W[i - nk][j] and W[i - 1][j]
    s = [[W[c][r] for c in range(4)] for r in range(4)]
    state_sb = 0
    cls_state_bytes = sum(s[r][c] for r in range(4) for c in range(4))
    full_cls_sbox_layers = 0
    for rnd in range(1, nr + 1):
        q = sum(not s[r][c] for r in range(4) for c in range(4))
        state_sb += q
        if q == 0:
            full_cls_sbox_layers += 1
        s = [[s[r][(c + r) % 4] for c in range(4)] for r in range(4)]
        if rnd < nr:
            for c in range(4):
                allc = all(s[r][c] for r in range(4))
                for r in range(4):
                    s[r][c] = allc
        for c in range(4):
            for r in range(4):
                s[r][c] = s[r][c] and W[4 * rnd + c][r]
        cls_state_bytes += sum(s[r][c] for r in range(4) for c in range(4))
    return dict(state_sb=state_sb, key_sb=key_sb, total_sb=state_sb + key_sb,
                cls_state_bytes=cls_state_bytes, full_cls_layers=full_cls_sbox_layers)

def _score(res):
    return (res['total_sb'], -res['full_cls_layers'], -res['cls_state_bytes'])

def best_B(k, m, restarts=6, iters=400, seed=1):
    """Find best set B of m key bytes to fix (minimize quantum S-boxes)."""
    nb = k // 8
    if m == 0:
        return set(), analyse(k, set())
    if math.comb(nb, m) <= 6000:
        best = None
        for comb in itertools.combinations(range(nb), m):
            r = analyse(k, set(comb))
            if best is None or _score(r) < _score(best[1]):
                best = (set(comb), r)
        return best
    rng = random.Random(seed)
    best = None
    for _ in range(restarts):
        cur = set(rng.sample(range(nb), m))
        cr = analyse(k, cur)
        for _ in range(iters):
            a = rng.choice(sorted(cur))
            b = rng.choice([x for x in range(nb) if x not in cur])
            nxt = (cur - {a}) | {b}
            nr_ = analyse(k, nxt)
            if _score(nr_) <= _score(cr):
                cur, cr = nxt, nr_
        if best is None or _score(cr) < _score(best[1]):
            best = (cur, cr)
    return best

def pso_m_star(k, log2_D0, MD_log2, seed=1):
    """Compute self-consistent folding level m* and return full result dict."""
    import math
    n_iter = math.floor(math.pi / 4 * 2 ** (k / 2))
    base = analyse(k, set())['total_sb']
    m = 0
    best_B_cache = {}
    while True:
        m_try = m + 1
        if 8 * m_try > k:
            break
        B_try, r_try = best_B(k, m_try, seed=seed)
        frac = r_try['total_sb'] / base
        log2_S = math.log2(n_iter) + log2_D0 + (math.log2(frac) if frac > 0 else -999) - MD_log2
        if log2_S <= 0:
            break
        f = math.floor(2 * log2_S)
        if 8 * m_try <= f:
            m = m_try
            best_B_cache[m] = (B_try, r_try, f, log2_S)
        else:
            break
    # Final result
    B, res = best_B(k, m, seed=seed)
    frac = res['total_sb'] / base
    log2_S = math.log2(n_iter) + log2_D0 + (math.log2(frac) if frac > 0 else -999) - MD_log2
    f = math.floor(2 * log2_S) if log2_S > 0 else 0
    margin_bits = f - 8 * m if log2_S > 0 else None
    return dict(m_star=m, B=sorted(B), result=res, margin_bits=margin_bits,
                log2_S=log2_S, f_bits=f, base_sb=base)

