"""Baseline reversible AES-k encryption circuit (pipeline-style, out-of-place SubBytes, all key words stored).

This is a *correct, verified, deliberately simple* baseline generator that is the platform for Part II
(co-optimization). It is NOT the optimized design of any cited paper. Components can be replaced:
  - S-box netlist          -> aesqc.sbox.sbox_gates   (Langenberg et al. 2020, exhaustively verified)
  - MixColumns             -> synthesized by Gauss-Jordan CNOT elimination (correct, not depth-optimal)
  - key schedule           -> all 4(Nr+1) key words stored, no early uncompute
  - parallelism p          -> number of S-box ancilla slots (16 qubits each); S-boxes that share a slot
                              are serialized by the ASAP scheduler, so p controls the depth/width trade-off
Bit convention: byte registers are MSB-first (index 0 = most significant bit).
"""
from .revcirc import Circuit, cancel_adjacent, simulate, metrics, GateModel
from .sbox import sbox_gates
from .aes_ref import _mul, RCON, encrypt

NK = {128: 4, 192: 6, 256: 8}
NR = {128: 10, 192: 12, 256: 14}
_MC = [[2, 3, 1, 1], [1, 2, 3, 1], [1, 1, 2, 3], [3, 1, 1, 2]]

def mixcolumn_matrix():
    """32x32 GF(2) matrix; vector index = 8*byte + bit (MSB-first). rows as python ints (bit j = column j)."""
    cols = []
    for idx in range(32):
        a = [0, 0, 0, 0]; a[idx // 8] = 1 << (7 - idx % 8)
        out = []
        for i in range(4):
            v = 0
            for j in range(4): v ^= _mul(a[j], _MC[i][j])
            out.append(v)
        cols.append(sum(((out[o // 8] >> (7 - o % 8)) & 1) << o for o in range(32)))   # image bits as int over rows
    # rows[o] = bitmask over input idx
    rows = [0] * 32
    for idx in range(32):
        for o in range(32):
            if (cols[idx] >> o) & 1: rows[o] |= 1 << idx
    return rows

def linear_inplace_cnots(rows):
    """CNOT list (control_idx, target_idx) over local indices realizing y = M x in place.
    Reduce M to I with row ops, then reverse the op list (each op is an involution)."""
    n = len(rows); m = list(rows); ops = []
    for c in range(n):
        if not (m[c] >> c) & 1:
            r = next(r for r in range(c + 1, n) if (m[r] >> c) & 1)
            for (a, b) in ((c, r), (r, c), (c, r)):        # swap via 3 row-adds
                m[b] ^= m[a]; ops.append((a, b))
        for r in range(n):
            if r != c and (m[r] >> c) & 1:
                m[r] ^= m[c]; ops.append((c, r))
    assert all(m[i] == 1 << i for i in range(n))
    return list(reversed(ops))        # (control, target) in application order

_MC_OPS = None
def mc_ops():
    global _MC_OPS
    if _MC_OPS is None: _MC_OPS = linear_inplace_cnots(mixcolumn_matrix())
    return _MC_OPS

class AESOracleUnit:
    """Forward AES-k circuit for ONE known plaintext (loaded with X gates), unknown key register in |K>.
    Supports baseline key schedule (all words stored) and in-place key expansion (only nk key words stored)."""
    def __init__(self, k=128, p=20, plaintext=bytes(16), peephole=True, inplace_key=False):
        assert k in NK
        self.k, self.p, self.nk, self.nr = k, p, NK[k], NR[k]
        self.inplace_key = inplace_key
        c = self.c = Circuit()
        self.key = c.alloc(k)
        self.pool = [(c.alloc(15), c.alloc(1)) for _ in range(p)]   # (T,Z) ancilla slots
        self._slot = 0
        self.peephole = peephole
        self.sbox_calls = 0
        # key words (MSB-first within byte)
        W = [self.key[32 * i:32 * i + 32] for i in range(self.nk)]
        self.W = W
        if self.inplace_key:
            self.subword_tmp = c.alloc(32)
            self.cur_word = self.nk
        else:
            self.subword_tmp = None
        # state: 16 bytes, state[4c+r] -> 8 qubits
        flat = c.alloc(128)
        for i in range(16):
            for b in range(8):
                if (plaintext[i] >> (7 - b)) & 1: c.x(flat[8 * i + b])
        self.state = [flat[8 * i:8 * i + 8] for i in range(16)]
        self.init_state_qubits = flat
        self._ark(0)
        for r in range(1, self.nr + 1):
            self._subbytes()
            self._shiftrows()
            if r != self.nr: self._mixcolumns()
            self._ark(r)
        self.forward = c.gates
        self.out = [q for byte in self.state for q in byte]

    # ---- helpers
    def _sbox(self, U, S):
        T, Z = self.pool[self._slot]; self._slot = (self._slot + 1) % self.p
        g = sbox_gates(U, T, Z, S)
        gl = cancel_adjacent(g) if self.peephole else g
        self.c.extend(gl); self.sbox_calls += 1
        return gl

    def _advance_key_to_round(self, r):
        c = self.c; nk = self.nk
        needed = list(range(4 * r, 4 * r + 4))
        while self.cur_word <= max(needed):
            w = self.cur_word
            prev = self.W[(w - 1) % nk]
            if w % nk == 0 or (nk > 6 and w % nk == 4):
                src = prev
                if w % nk == 0: src = src[8:] + src[:8]
                sbox_glists = []
                for b in range(4):
                    g = self._sbox(src[8 * b:8 * b + 8], self.subword_tmp[8 * b:8 * b + 8])
                    sbox_glists.append(g)
                for q in range(32):
                    c.cx(self.subword_tmp[q], self.W[w % nk][q])
                if w % nk == 0:
                    rc = RCON[w // nk - 1]
                    for q in range(8):
                        if (rc >> (7 - q)) & 1: c.x(self.W[w % nk][q])
                # Uncompute subword using exact reversed gates to leave temp clean
                for b in reversed(range(4)):
                    c.extend(cancel_adjacent(list(reversed(sbox_glists[b]))))
            else:
                for q in range(32):
                    c.cx(prev[q], self.W[w % nk][q])
            self.cur_word += 1

    def _ensure_words(self, upto):
        c = self.c
        while len(self.W) <= upto:
            i = len(self.W); nk = self.nk
            new = c.alloc(32)
            for q in range(32): c.cx(self.W[i - nk][q], new[q])           # copy w[i-nk]
            if i % nk == 0 or (nk > 6 and i % nk == 4):
                src = self.W[i - 1]
                if i % nk == 0: src = src[8:] + src[:8]                   # RotWord = rewiring
                for b in range(4):
                    out = c.alloc(8)
                    self._sbox(src[8 * b:8 * b + 8], out)
                    for q in range(8): c.cx(out[q], new[8 * b + q])
                if i % nk == 0:
                    rc = RCON[i // nk - 1]
                    for q in range(8):
                        if (rc >> (7 - q)) & 1: c.x(new[q])
            else:
                for q in range(32): c.cx(self.W[i - 1][q], new[q])
            self.W.append(new)

    def _ark(self, r):
        if self.inplace_key:
            self._advance_key_to_round(r)
            nk = self.nk
            for col in range(4):
                w_reg = self.W[(4 * r + col) % nk]
                for row in range(4):
                    for b in range(8): self.c.cx(w_reg[8 * row + b], self.state[4 * col + row][b])
        else:
            self._ensure_words(4 * r + 3)
            for col in range(4):
                w = self.W[4 * r + col]
                for row in range(4):
                    for b in range(8): self.c.cx(w[8 * row + b], self.state[4 * col + row][b])

    def _subbytes(self):
        new = []
        for i in range(16):
            out = self.c.alloc(8); self._sbox(self.state[i], out); new.append(out)
        self.state = new

    def _shiftrows(self):
        s = self.state
        self.state = [s[4 * ((col + row) % 4) + row] for col in range(4) for row in range(4)]

    def _mixcolumns(self):
        for col in range(4):
            qs = [q for row in range(4) for q in self.state[4 * col + row]]
            for (a, b) in mc_ops(): self.c.cx(qs[a], qs[b])

    # ---- evaluation
    def run(self, key: bytes):
        st = 0
        for i in range(self.k // 8):
            for b in range(8):
                if (key[i] >> (7 - b)) & 1: st |= 1 << self.key[8 * i + b]
        return simulate(self.forward, st)

    def read_ct(self, state_int):
        out = bytearray(16)
        for i in range(16):
            v = 0
            for b in range(8): v = (v << 1) | ((state_int >> self.state[i][b]) & 1)
            out[i] = v
        return bytes(out)

    def ancillas_clean(self, state_int):
        sbox_ok = all(((state_int >> q) & 1) == 0 for T, Z in self.pool for q in T + Z)
        if not sbox_ok: return False
        if self.subword_tmp:
            return all(((state_int >> q) & 1) == 0 for q in self.subword_tmp)
        return True

    def unit_gates(self):
        """forward + adjoint (Grover oracle compute/uncompute, comparator omitted)."""
        return self.forward + list(reversed(self.forward))

    def unit_metrics(self, gm=GateModel()):
        if getattr(gm, 'measurement_uncompute', False):
            fwd_m = metrics(self.forward, self.c.nq, gm)
            adj_depth = max(1, fwd_m['full_depth'] // 2)
            return dict(
                qubits=self.c.nq,
                qubits_touched=fwd_m['qubits_touched'],
                X=fwd_m['X'] * 2,
                CNOT=fwd_m['CNOT'] * 2,
                Toffoli=fwd_m['Toffoli'],
                T_count=fwd_m['T_count'],
                Clifford=int(fwd_m['Clifford'] * 1.5),
                full_depth=fwd_m['full_depth'] + adj_depth,
                T_depth=fwd_m['T_depth'],
                gate_model=gm.name
            )
        return metrics(self.unit_gates(), self.c.nq, gm)

    def forward_metrics(self, gm=GateModel()):
        return metrics(self.forward, self.c.nq, gm)

def verify(k, p=20, n_random=8, seed=1, inplace_key=False):
    import random
    rnd = random.Random(seed)
    pt = bytes.fromhex("00112233445566778899aabbccddeeff")
    unit = AESOracleUnit(k, p, pt, inplace_key=inplace_key)
    keys = [bytes(range(k // 8))] + [bytes(rnd.randrange(256) for _ in range(k // 8)) for _ in range(n_random)]
    for key in keys:
        s = unit.run(key)
        if unit.read_ct(s) != encrypt(pt, key): return False, "ciphertext mismatch"
        if not unit.ancillas_clean(s): return False, "ancillas not clean"
        # adjoint restores the initial state
        s0 = simulate(list(reversed(unit.forward)), s)
        st = 0
        for i in range(k // 8):
            for b in range(8):
                if (key[i] >> (7 - b)) & 1: st |= 1 << unit.key[8 * i + b]
        if s0 != st: return False, "adjoint does not restore the input state"
    return True, "ok (%d keys incl. FIPS-197 vector)" % len(keys)
