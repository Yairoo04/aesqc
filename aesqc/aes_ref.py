"""Reference AES (encryption only), S-box computed from first principles (GF(2^8) inverse + affine map)."""
def _xt(a): return ((a << 1) ^ 0x11B) & 0xFF if a & 0x80 else a << 1
def _mul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a = _xt(a); b >>= 1
    return r
def _inv(a):
    if a == 0: return 0
    for b in range(1, 256):
        if _mul(a, b) == 1: return b
def _sbox():
    t = []
    for x in range(256):
        b = _inv(x)
        r = 0
        for i in range(8):
            bit = ((b >> i) ^ (b >> ((i + 4) % 8)) ^ (b >> ((i + 5) % 8)) ^ (b >> ((i + 6) % 8)) ^ (b >> ((i + 7) % 8)) ^ (0x63 >> i)) & 1
            r |= bit << i
        t.append(r)
    return t
SBOX = _sbox()
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]

def expand_key(key: bytes):
    nk = len(key) // 4; nr = nk + 6
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = t[1:] + t[:1]; t = [SBOX[b] for b in t]; t[0] ^= RCON[i // nk - 1]
        elif nk > 6 and i % nk == 4:
            t = [SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return w, nr

def encrypt(pt: bytes, key: bytes) -> bytes:
    w, nr = expand_key(key)
    s = [list(pt[4 * c:4 * c + 4]) for c in range(4)]   # s[col][row]
    def ark(r):
        for c in range(4):
            for i in range(4): s[c][i] ^= w[4 * r + c][i]
    ark(0)
    for r in range(1, nr + 1):
        for c in range(4):
            for i in range(4): s[c][i] = SBOX[s[c][i]]
        s2 = [[s[(c + i) % 4][i] for i in range(4)] for c in range(4)]   # ShiftRows
        s[:] = s2
        if r != nr:
            for c in range(4):
                a = s[c]
                s[c] = [_mul(a[0], 2) ^ _mul(a[1], 3) ^ a[2] ^ a[3], a[0] ^ _mul(a[1], 2) ^ _mul(a[2], 3) ^ a[3],
                        a[0] ^ a[1] ^ _mul(a[2], 2) ^ _mul(a[3], 3), _mul(a[0], 3) ^ a[1] ^ a[2] ^ _mul(a[3], 2)]
        ark(r)
    return bytes(sum(s, []))
