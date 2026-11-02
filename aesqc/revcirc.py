"""Minimal reversible-circuit IR: X / CNOT / Toffoli, classical simulator, resource metrics.

All three gates are self-inverse, so the adjoint of a circuit is its gate list reversed.
Gate encoding: ('X',t) | ('CX',c,t) | ('CCX',c1,c2,t)
"""
from dataclasses import dataclass, field

@dataclass
class GateModel:
    """Cost of a Toffoli/AND gate in the Clifford+T model.
    Defaults: Amy et al. 2013 decomposition (7 T, T-depth 4, total depth 8, 8 Clifford).
    AND-gate: Selinger/Jones/Jaques et al. (4 T, T-depth 1, total depth 8, 9 Clifford).
    In measurement-assisted uncomputation, the adjoint uses 0 T gates and 0 T-depth."""
    tof_t: int = 7
    tof_tdepth: int = 4
    tof_depth: int = 8
    tof_clifford: int = 8
    name: str = "toffoli-7T"
    measurement_uncompute: bool = False

    @classmethod
    def toffoli_7t(cls):
        return cls(tof_t=7, tof_tdepth=4, tof_depth=8, tof_clifford=8, name="toffoli-7T")

    @classmethod
    def and_gate(cls, measurement_uncompute: bool = False):
        name = "and-gate-meas" if measurement_uncompute else "and-gate-unitary"
        return cls(tof_t=4, tof_tdepth=1, tof_depth=8, tof_clifford=9, name=name,
                   measurement_uncompute=measurement_uncompute)

class Circuit:
    def __init__(self):
        self.gates = []
        self.nq = 0
    def alloc(self, n):
        r = list(range(self.nq, self.nq + n)); self.nq += n; return r
    def x(self, t): self.gates.append(('X', t))
    def cx(self, c, t): self.gates.append(('CX', c, t))
    def ccx(self, a, b, t): self.gates.append(('CCX', a, b, t))
    def extend(self, gl): self.gates.extend(gl)
    def adjoint_gates(self, gl=None):
        return list(reversed(self.gates if gl is None else gl))

def simulate(gates, state):
    """state: python int bit-vector (bit q = value of qubit q). Returns new state."""
    s = state
    for g in gates:
        k = g[0]
        if k == 'CX':
            if (s >> g[1]) & 1: s ^= 1 << g[2]
        elif k == 'CCX':
            if ((s >> g[1]) & 1) and ((s >> g[2]) & 1): s ^= 1 << g[3]
        else:
            s ^= 1 << g[1]
    return s

def metrics(gates, nq, gm: GateModel = GateModel()):
    """Counts, ASAP full depth and ASAP T-depth (weighted critical paths).
    Full depth: X/CNOT weight 1, Toffoli weight gm.tof_depth.
    T-depth   : Toffoli weight gm.tof_tdepth, Clifford 0 (every Toffoli layer counted separately)."""
    cnt = {'X': 0, 'CX': 0, 'CCX': 0}
    lf = [0] * nq   # full-depth timestamps
    lt = [0] * nq   # T-depth timestamps
    for g in gates:
        k = g[0]; cnt[k] += 1
        qs = g[1:]
        if k == 'CCX':
            wf, wt = gm.tof_depth, gm.tof_tdepth
        else:
            wf, wt = 1, 0
        tf = max(lf[q] for q in qs) + wf
        tt = max(lt[q] for q in qs) + wt
        for q in qs:
            lf[q] = tf; lt[q] = tt
    used = set()
    for g in gates: used.update(g[1:])
    return dict(qubits=nq, qubits_touched=len(used), X=cnt['X'], CNOT=cnt['CX'], Toffoli=cnt['CCX'],
                T_count=gm.tof_t * cnt['CCX'], Clifford=cnt['X'] + cnt['CX'] + gm.tof_clifford * cnt['CCX'],
                full_depth=max(lf) if lf else 0, T_depth=max(lt) if lt else 0, gate_model=gm.name)


def cancel_adjacent(gates):
    """Remove adjacent identical self-inverse gates (what ProjectQ's optimizer does on the
    Compute/Uncompute junctions). Purely syntactic: only directly neighbouring pairs are removed."""
    st = []
    for g in gates:
        if st and st[-1] == g: st.pop()
        else: st.append(g)
    return st
