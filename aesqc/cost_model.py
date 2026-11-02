"""Unified MAXDEPTH-aware cost model (Part I of the paper).

unit = forward + adjoint circuit for ONE plaintext/ciphertext pair (comparator & diffusion neglected).
Assumption for forward-only inputs: adjoint costs the same as forward (depth, width).
Grover: N_it = floor(pi/4 * 2^(k/2)); r_k pairs in parallel; W1 = r_k*W + 1 (Langenberg convention);
D_tot = N_it * DF; S = max(1, D_tot/MAXDEPTH); parallelised width = S^2 * W1; depth = min(D_tot, MAXDEPTH).
"""
import json, math, os
L2 = math.log2
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data", "published_inputs.json")

def load_inputs(path=DATA):
    with open(path) as f: return json.load(f)

def rk_default(k): return math.ceil(k / 128)
def n_iter(k): return math.floor(math.pi / 4 * 2 ** (k / 2))

def double_adjoint(d):
    return dict(W=d['W'], DF=2 * d['DF'], DT=2 * d['DT'])

def metrics_row(d):
    W, DF, DT = d['W'], d['DF'], d['DT']
    return dict(W=W, DF=DF, DT=DT, FDW=DF * W, TDW=DT * W, FD2W=DF * DF * W, TD2W=DT * DT * W)

def grover_cost(unit, k, maxdepth_log2, rk=None):
    """unit: dict(W, DF, DT) for forward+adjoint of one pair. Returns log2 quantities."""
    rk = rk_default(k) if rk is None else rk
    N = n_iter(k); W1 = rk * unit['W'] + 1; Dtot = N * unit['DF']; M = 2.0 ** maxdepth_log2
    S = max(1.0, Dtot / M); Wt = W1 * S * S; Dcap = min(Dtot, M)
    return dict(k=k, rk=rk, log2_Nit=L2(N), log2_Dtot=L2(Dtot), log2_S=L2(S), parallelised=bool(S > 1),
                log2_qubits=L2(Wt), log2_DW=L2(Dcap * Wt), W1=W1,
                T_depth_total_log2=L2(N * unit['DT']) if unit.get('DT') else None)

def langenberg_unit(k, inp, use_text_ark=False):
    v = inp['langenberg2020_ieee_tqe']['per_instance'][str(k)]
    sb = inp['langenberg2020_ieee_tqe']['sbox_clifford_t_depth']; mc = inp['langenberg2020_ieee_tqe']['mixcolumn_depth']
    ark = v['ark_depth_text'] if (use_text_ark and 'ark_depth_text' in v) else v['ark_depth']
    DF = 2 * (v['sbox_layers'] * sb + v['mixcol'] * mc + ark)
    return dict(W=v['W'], DF=DF, DT=4 * 2 * v['ToffoliDepth'], Toffoli=2 * v['Toffoli'])

def langenberg_check(inp):
    """Recompute published Grover depth of Langenberg et al.; returns {k: (computed_mantissa, published_mantissa, exp)}."""
    out = {}
    for k in (128, 192, 256):
        u = langenberg_unit(k, inp)
        D = math.pi / 4 * 2 ** (k / 2) * u['DF']
        e = inp['langenberg2020_ieee_tqe']['published_grover_depth'][str(k)]
        out[k] = (D / 2 ** e[1], e[0], e[1])
    return out

def breakeven_ratios(a, b):
    """a=round-in-place, b=pipeline (both normalised). alpha: depth ratio, beta: width ratio."""
    al = a['DF'] / b['DF']; be = a['W'] / b['W']; alT = a['DT'] / b['DT']
    return dict(alpha=al, beta=be, ab=al * be, a2b=al * al * be, alphaT=alT, aTb=alT * be, aT2b=alT * alT * be)

def fault_tolerant_estimate(W1, DF, DT, k, p_phys=1e-3, t_cycle=1e-6, P_fail=0.33):
    """Physical qubits and runtime for full Grover search under rotated surface code (Ha et al. 2024 / Jang et al. 2026).
    W1: logical qubits per Grover instance
    DF, DT: unit full depth and T depth
    k: key length (128, 192, 256)
    p_phys: physical gate error rate (default 1e-3)
    t_cycle: surface code cycle time (default 1e-6 s = 1 microsecond)
    P_fail: target algorithm failure probability (default 0.33)
    """
    Nit = n_iter(k)
    Q_tot = Nit * DF
    DT_tot = Nit * DT
    V = W1 * Q_tot
    p_L = P_fail / V

    base = 100.0 * p_phys
    ratio = math.log10(p_L / 0.1) / math.log10(base)
    d = 2 * math.ceil(ratio) - 1
    d = max(3, int(d))
    if d % 2 == 0: d += 1

    data_qubits = W1 * (2 * d * d)
    factory_qubits = 2 * 16 * (2 * d * d)
    total_physical_qubits = data_qubits + factory_qubits

    time_seconds = DT_tot * d * t_cycle
    time_years = time_seconds / (365.25 * 86400.0)

    return dict(
        k=k,
        W1=W1,
        code_distance=d,
        log2_physical_qubits=round(L2(total_physical_qubits), 3),
        physical_qubits=total_physical_qubits,
        log2_runtime_years=round(L2(time_years), 3) if time_years > 0 else 0,
        time_years=time_years,
        log2_DT_tot=round(L2(DT_tot), 3)
    )
