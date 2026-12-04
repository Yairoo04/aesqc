"""Lookahead (wavefront) key schedule for high-p AES oracle.
Section 3.4, Lemma lookahead of mainV4.tex.

The lookahead schedule overlaps the key-schedule SubWords of round r with
the state SubBytes of round r using a dedicated key lane of 4 S-box slots.
For p >= 20, the state lane uses min(p, 16) = 16 slots and the key lane
uses 4 additional slots; total pool = 20 S-box slots = 320 qubits.

Depth model (analytic, Toffoli-7T):
  - sbox_depth: depth of one S-box = 8 * tof_depth = 64 (Toffoli-7T, depth=8)
  - state_subbytes_depth(p_state): ceil(16/p_state) * sbox_depth
  - key_subword_depth(nk, nr): total SubWord calls * sbox_depth / (4 slots in key lane)
  - serial_depth: sum of all round depths
  - lookahead_depth: depth where SubWords overlap SubBytes
"""
import math

def sbox_depth_toffoli7t():
    return 8  # Toffoli depth 8 per S-box (Langenberg model)

def state_subbytes_depth(p_state, sbox_d=8):
    """Depth of SubBytes with p_state parallel S-box slots."""
    return math.ceil(16 / p_state) * sbox_d

def key_subword_calls(k):
    """Number of SubWord calls in full key schedule."""
    nk = {128: 4, 192: 6, 256: 8}[k]
    nr = {128: 10, 192: 12, 256: 14}[k]
    nwords = 4 * (nr + 1)
    count = 0
    for i in range(nk, nwords):
        if i % nk == 0:
            count += 1
        elif nk > 6 and i % nk == 4:
            count += 1
    return count

def lookahead_depth_model(k, p, sbox_d=8):
    """
    Analytic depth model for lookahead schedule.
    p: total S-box parallelism
    p_state = min(p, 16): state lane slots
    p_key = 4: key lane slots (fixed, one SubWord = 4 S-boxes)
    
    For each round r=1..nr:
      - state_subbytes runs with p_state slots
      - key_subword for round r runs concurrently using key lane
      - ARK executes after both complete
      - MixColumns runs sequentially (depth 16 for 4 columns)
    
    Depth = max over rounds of max(state_chain, key_chain) + ARK + MixCols
    """
    nk = {128: 4, 192: 6, 256: 8}[k]
    nr = {128: 10, 192: 12, 256: 14}[k]
    
    p_state = min(p, 16)
    p_key = 4  # one SubWord = 4 S-boxes in key lane
    
    # Key generation: words generated per round
    # AES-128 nk=4: 4 new words/round, all via SubWord at start of group
    # AES-192 nk=6: 4 words at w%6==0 step + 2 more
    # AES-256 nk=8: 4 at w%8==0, 4 at w%8==4
    
    sub_sbox_d = sbox_d  # one SubWord S-box depth
    
    # Count SubWord S-boxes per round (key lane load per round)
    # Each SubWord call = 4 S-boxes in parallel on key lane (4 slots)
    # So one SubWord = sbox_d depth in key lane
    
    # Determine key S-box calls per round
    key_sb_per_round = {}
    for r in range(nr + 1):
        # words needed for round r: 4r .. 4r+3
        calls = 0
        for w in range(4 * r, 4 * r + 4):
            if w < nk:
                continue  # from master key
            if w % nk == 0:
                calls += 1  # SubWord
            elif nk > 6 and w % nk == 4:
                calls += 1  # SubWord (AES-256 extra)
        key_sb_per_round[r] = calls
    
    # Total depth (lookahead): sum over rounds of max(state_d, key_d) + ark + mixcols
    # ARK depth ≈ 0 (all CNOT, parallelizable) but adds some linear depth
    # MixColumns: 32 CNOTs per column, 4 columns, done in ASAP order: ~32 depth per column
    # In practice MixCols depth is computed by ASAP scheduler; approximate here as 16 depth
    
    ark_depth = 8  # approximate: 128 CNOTs, with key register chain ~8 deep
    mixcols_depth = 16  # approximate ASAP CNOT depth for one MixColumns
    
    # Round 0: ARK only (no SubBytes, no MixCols before round 1 SubBytes)
    # Rounds 1..nr: SubBytes + ShiftRows (free) + MixCols(if r<nr) + ARK
    
    # Lookahead: for round r, state SubBytes and key SubWords for round r run simultaneously
    # The key SubWords needed for ARK of round r must complete before ARK of round r
    
    total_depth = 0
    # Round 0 ARK
    total_depth += ark_depth
    
    # Key subwords for round 0 are from master key — no SubWord needed
    # (W[0]..W[nk-1] come from master key directly)
    
    for r in range(1, nr + 1):
        # State SubBytes depth
        state_d = state_subbytes_depth(p_state, sbox_d)
        
        # Key lane: SubWords needed for round r
        # Each SubWord takes sbox_d depth with 4 parallel slots in key lane
        n_subwords_r = key_sb_per_round[r]
        # SubWords are serialized in key lane (can run sequentially within sbox_d each)
        key_d = n_subwords_r * sbox_d
        
        # Lookahead: they run in parallel
        round_sb_d = max(state_d, key_d)
        
        # MixColumns (not in last round)
        mc_d = mixcols_depth if r < nr else 0
        
        # ARK
        total_depth += round_sb_d + mc_d + ark_depth
    
    return total_depth

def lookahead_metrics(k, p, sbox_d=8):
    """
    Returns dict with analytical resource estimates for lookahead schedule.
    Width: same as co-opt (circular buffer) + key lane qubits (4 extra S-box slots = 64 qubits)
    But key lane is carved from the existing pool for p>=20, so no extra width.
    """
    # Width: same as co-opt p=20 (pool already 320 qubits for 20 S-boxes)
    # For p=20 lookahead: state uses 16 slots, key uses 4 slots from same 20-slot pool
    # So W_la = W_co_p20 (no change in width)
    coopt_W = {128: 1888, 192: 2208, 256: 2528}  # p=20 co-opt width from part2_comparison.csv
    
    D_la = lookahead_depth_model(k, p, sbox_d)
    W_la = coopt_W[k]
    
    # T-depth ratio: T-depth scales with SubWords/SubBytes depth (all Toffoli)
    # Approximate: T_depth = D_la * (T_depth_per_tof / depth_per_tof) = D_la * 4/8 = D_la/2
    DT_la = D_la // 2
    
    # Base (serial) depths for comparison — from part2_comparison.csv p=20
    coopt_DF_serial = {128: 21922, 192: 22244, 256: 29458}
    base_DF = {128: 11810, 192: 14180, 256: 16556}
    
    alpha_la = D_la / base_DF[k]  # relative to baseline
    alpha_ser = coopt_DF_serial[k] / base_DF[k]  # serial co-opt vs baseline
    
    FD2W_la = D_la**2 * W_la
    FD2W_base_p20 = base_DF[k]**2 * {128:3456, 192:3904, 256:4576}[k]
    delta_FD2W = (FD2W_la - FD2W_base_p20) / FD2W_base_p20 * 100.0
    
    return dict(
        k=k, p=p,
        W_la=W_la,
        D_la=D_la,
        DT_la=DT_la,
        alpha_la=round(alpha_la, 3),
        alpha_ser=round(alpha_ser, 3),
        delta_FD2W_la=round(delta_FD2W, 1),
    )

