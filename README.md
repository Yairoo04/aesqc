# aesqc — MAXDEPTH-Aware Cost Modeling & Quantum AES Oracle Verification

Official companion repository for the manuscript:
> **"MAXDEPTH-Aware Cost Modeling and Re-Evaluation of Quantum AES Oracles for Grover Key Recovery"**
> *Trong Thua Huynh, Le Gioi Ho, Cong Sang Duong* (2026)

All core modeling, reversible circuit synthesis, classical simulation, and FIPS-197 verification routines rely **exclusively on the Python (>= 3.9) standard library** with zero external runtime dependencies.

---

## 1. Quick Start

```bash
git clone https://github.com/Yairoo04/aesqc.git
cd aesqc

# 1. Run automated verification suite (FIPS-197, 256-input S-box, full circuits, FT model)
python -m unittest tests.test_all -v

# 2. Reproduce Part I: literature re-evaluation, break-even & inversion window
python run_part1.py

# 3. Reproduce Part II: baseline vs. in-place circular key schedule sweep (p in {1,2,4,5,10,20})
python run_part2.py --verify

# 4. Reproduce Subspace-Aware Oracle Design (SAOD/PSO), lookahead wavefront, & subspace verification
python run_saod.py

# 5. Audit numerical consistency across generated CSVs
python audit_paper_numbers.py
```

*(Optional)* To regenerate publication plots into `figures_out/`:
```bash
pip install numpy pandas matplotlib
python scripts/generate_paper_figures.py
```

---

## 2. Repository Structure

```text
aesqc/
├── aesqc/
│   ├── __init__.py
│   ├── aes_ref.py          # Reference AES-128/192/256 from GF(2^8) (FIPS-197 verified)
│   ├── revcirc.py          # Reversible IR {X, CX, CCX}, ASAP depth/T-depth scheduler, simulator
│   ├── sbox.py             # 55-Toffoli Boyar-Peralta S-box (Langenberg et al.) + exhaustive check
│   ├── aes_circuit.py      # Baseline vs. co-optimized in-place circular AES oracle builder & verifier
│   ├── lookahead.py        # Concurrent 4-S-box key-schedule lookahead (wavefront) at high p
│   ├── cost_model.py       # Three-tier MAXDEPTH cost model, inversion window, & surface-code FT proxy
│   ├── pairs.py            # Parallelization-aware pair count r(f_0)
│   ├── taint.py            # Taint propagation & subspace-aware constant folding (PSO)
│   ├── sweep_saod.py       # Deterministic SAOD/PSO and FT sweep driver
│   ├── sweep_wavefront.py  # Lookahead sweep driver (p = 20)
│   └── verify_level6.py    # Randomized functional verification across 4,096 subspace/key instances
├── data/
│   └── published_inputs.json  # Published benchmark inputs (Jiang et al. 2025, Langenberg et al. 2020)
├── results/                # Reproducible CSV/JSON outputs corresponding to paper tables
├── scripts/
│   └── generate_paper_figures.py  # Plotting script (outputs to figures_out/)
├── tests/
│   └── test_all.py         # Core unit & integration tests
├── run_part1.py            # Part I entry point
├── run_part2.py            # Part II entry point
├── run_saod.py             # SAOD + lookahead + level-6 verification entry point
├── audit_paper_numbers.py  # Cross-check script for paper tables
├── pyproject.toml
├── LICENSE                 # MIT License
└── README.md
```

---

## 3. Six-Stage Verification Protocol

Every synthesized oracle netlist in `aesqc` is verified against the following protocol:
1. **Exhaustive S-box check:** All 256 inputs verified against $\mathrm{GF}(2^8)$ tower-field inversion and affine transformation (55 Toffoli, 4 X, 314 CNOTs after peephole cancellation; MSB-first convention).
2. **Key expansion:** Round keys verified against FIPS-197 Appendices A.1–A.3 for AES-128, AES-192, and AES-256.
3. **End-to-end encryption:** Matches NIST KAT and pseudorandom test vectors.
4. **Ancilla hygiene:** All scratchpad (`32` qubits) and shared S-box pool (`16p` qubits) registers return cleanly to $|0\rangle$.
5. **Adjoint restoration:** Reverse synthesis restores the original key and state registers without garbage.
6. **Subspace equivalence:** Randomized basis-state verification across $64$ subspaces $\times$ $64$ keys ($4\,096$ instances per configuration).

---

## 4. License

This project is licensed under the MIT License - see [LICENSE](LICENSE) for details.
