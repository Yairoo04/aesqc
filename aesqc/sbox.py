"""AES S-box as a reversible circuit.

`LANGENBERG_NETLIST` is a transcription of the ProjectQ listing in the Appendix of
  B. Langenberg, H. Pham, R. Steinwandt, IEEE Trans. Quantum Eng. 1, 2500112 (2020)
(Boyar-Peralta based; 32 qubits = 8 in + 15 T + 1 Z + 8 out, 55 Toffoli).
It is NOT trusted blindly: `verify_sbox()` checks all 256 inputs against the AES S-box
computed from first principles, and that input/ancilla registers are restored.
Syntax: C a b = CNOT(control a, target b); T a b c = Toffoli(a,b ; c); X a; '@' markers delimit
Compute/Uncompute blocks: '@C' starts a compute block, '@E' ends it, '@U' appends its inverse.
"""
from .aes_ref import SBOX

_BLOCK_A = """
C U0 U5;C U3 U5;C U6 U5;C U0 U4;C U3 U4;C U6 U4;T U5 U4 T0;C T0 T5
C U1 U3;C U2 U3;C U7 U3;T U3 U7 T0
C U0 U6;C U0 U2;C U4 U2;C U5 U2;C U6 U2;T U6 U2 T1;C T1 T2
C U2 U1;C U4 U1;C U5 U1;C U7 U1;C U1 U0;C U6 U0;T U1 U0 T1
C U1 U6;C U0 U2;T U6 U2 T2
C U6 U3;C U7 U2;T U3 U2 T3;C T3 T4
C U1 U6;C U5 U6;C U2 U0;C U4 U0;C U7 U0;T U6 U0 T3
C U6 U3;C U2 U0;T U3 U0 T4;C T3 T1
C U1 U3;C U7 U4;T U3 U4 T5;C T5 T3;C T4 T0;C T2 T4
C U1 U6;C U2 U6;C U3 U6;C U6 T3
C U0 U1;C U3 U1;C U1 T0
C U1 U5;C U4 U5;C U6 U5;C U7 U5;C U5 T1
C U1 U4;C U3 U4;C U5 U4;C U4 T4
T T3 T1 T6;C T0 T3;C T4 T7;C T6 T7;C T0 T6
T T3 T7 T0
C T1 T8;C T4 T8;T T6 T8 T9;C T4 T8;C T1 T8
C T4 T9;C T9 T1
C T7 T8;C T9 T8;T T4 T8 T10;C T9 T8;C T7 T8
C T10 T1;C T10 T7;T T0 T7 T3
C T3 T8;C T1 T8
C T0 T11;C T9 T11;C T0 T12;C T3 T12;C T9 T13;C T1 T13;C T11 T14;C T8 T14
C U0 U2;C U1 U2;C U6 U2
C U1 U4;C U3 U4;C U5 U4
C U1 U6;C U3 U6;C U4 U6;C U5 U6;C U7 U6
C U1 U0;C U3 U0
C U0 U3;C U2 U3;C U6 U3
"""
_MAIN = """
T T0 U3 S2;C S2 S5;C U0 U3;T T12 U3 S6;C S6 S2;C S6 S5;C U0 U3
T T1 U4 S1;C S1 S3;C S1 S4;C U7 U4
T T13 U4 S7;C S7 S1;C S7 S2;C S7 S3;C S7 S5;C U7 U4
T T3 U0 S6;C S6 S7;C U3 U6
T T11 U6 S0;C S0 S2;C U3 U6
T T14 U2 S0;C S0 S1;C S0 S3;C S0 S4;C S0 S5;C S0 S6;C S0 S7
T T9 U7 Z0;C Z0 S2;C Z0 S4;C Z0 S5;C Z0 S7;T T9 U7 Z0
@C;C U0 U5;C U3 U5;T T12 U5 Z0;@E;C Z0 S0;C Z0 S3;C Z0 S5;C Z0 S7;@U
@C;C U1 U6;C U2 U6;C U3 U6;C U4 U6;T T3 U6 Z0;@E;C Z0 S0;C Z0 S3;C Z0 S4;C Z0 S5;C Z0 S6;@U
@C;C U0 U6;C U1 U6;C U2 U6;C U4 U6;C U5 U6;T T0 U6 Z0;@E;C Z0 S4;C Z0 S6;C Z0 S7;@U
@C;C U0 U7;C U1 U7;C U2 U7;C U4 U7;C U5 U7;C U6 U7;T T11 U7 Z0;@E;C Z0 S0;C Z0 S1;C Z0 S2;@U
@C;C U0 U7;C U3 U7;C U4 U7;C U5 U7;T T14 U7 Z0;@E;C Z0 S0;C Z0 S1;C Z0 S5;C Z0 S6;@U
@C;C U1 U6;C U2 U6;C U3 U6;T T8 U6 Z0;@E;C Z0 S2;C Z0 S5;C Z0 S6;@U
@C;C U0 U3;C U2 U3;T T13 U3 Z0;@E;C Z0 S0;C Z0 S1;C Z0 S3;C Z0 S4;@U
@C;C U0 U6;C U2 U6;C U3 U6;T T1 U6 Z0;@E;C Z0 S0;C Z0 S1;C Z0 S3;C Z0 S4;C Z0 S5;@U
C U2 U6;C U3 U6;T T8 U6 S2;C U3 U6;C U2 U6
T T9 U6 S5
X S1;X S2;X S6;X S7
"""

def _parse(text, regs=None):
    return [t.strip() for t in text.replace("\n", ";").split(";") if t.strip()]

def sbox_gates(U, T, Z, S, bit_order="lsb"):
    """Return gate list mapping |x>_U |0>_T |0>_Z |0>_S -> |x>_U |0>_T |0>_Z |S(x)>_S.
    U,T,Z,S: lists of qubit ids with len 8,15,1,8. bit_order: whether U[0] is the LSB or MSB of the byte
    (both S and U use the same convention; `verify_sbox` checks the chosen one)."""
    assert len(U) == 8 and len(T) == 15 and len(Z) == 1 and len(S) == 8
    regs = {'U': U, 'T': T, 'Z': Z, 'S': S}
    def q(tok): return regs[tok[0]][int(tok[1:])]
    def one(stmt):
        p = stmt.split()
        if p[0] == 'C': return ('CX', q(p[1]), q(p[2]))
        if p[0] == 'T': return ('CCX', q(p[1]), q(p[2]), q(p[3]))
        if p[0] == 'X': return ('X', q(p[1]))
        raise ValueError(stmt)
    A = [one(s) for s in _parse(_BLOCK_A, regs)]
    gates = list(A)
    comp, inblk, stack = [], False, []
    for stmt in _parse(_MAIN, regs):
        if stmt == '@C': inblk, comp = True, []
        elif stmt == '@E': inblk = False; stack.append(list(comp)); gates.extend(comp)
        elif stmt == '@U': gates.extend(reversed(stack.pop()))
        else:
            g = one(stmt)
            if inblk: comp.append(g)
            else: gates.append(g)
    gates.extend(reversed(A))     # final Uncompute of block A
    return gates

def verify_sbox(bit_order="lsb"):
    """Exhaustive check on all 256 inputs. Returns (ok, n_toffoli, n_cnot, n_x, details)."""
    from .revcirc import simulate
    U, T, Z, S = list(range(0, 8)), list(range(8, 23)), [23], list(range(24, 32))
    g = sbox_gates(U, T, Z, S)
    bad = []
    for x in range(256):
        bits = [(x >> i) & 1 for i in range(8)] if bit_order == "lsb" else [(x >> (7 - i)) & 1 for i in range(8)]
        st = sum(b << U[i] for i, b in enumerate(bits))
        out = simulate(g, st)
        y = SBOX[x]
        ybits = [(y >> i) & 1 for i in range(8)] if bit_order == "lsb" else [(y >> (7 - i)) & 1 for i in range(8)]
        exp = sum(b << U[i] for i, b in enumerate(bits)) + sum(b << S[i] for i, b in enumerate(ybits))
        if out != exp: bad.append(x)
    n = {k: sum(1 for t in g if t[0] == k) for k in ('CCX', 'CX', 'X')}
    return (len(bad) == 0, n['CCX'], n['CX'], n['X'], bad[:5])
