#!/usr/bin/env python3
"""Part I: re-evaluation of published designs under the unified model. Writes results/part1_*.csv"""
import csv, os, sys
from aesqc.cost_model import *

def main():
    inp = load_inputs(); os.makedirs("results", exist_ok=True)
    j = inp['jiang2025_frontiers_physics']
    pipe = {int(k): v for k, v in j['pipeline_fwd_plus_adj_table8'].items()}
    rip = {int(k): double_adjoint(v) for k, v in j['round_in_place_forward_only_table9'].items()}
    lang = {k: langenberg_unit(k, inp) for k in (128, 192, 256)}
    print("== Validation: recomputed Langenberg et al. Grover depth (mantissa x 2^exp) ==")
    for k, (c, p, e) in langenberg_check(inp).items(): print(f"AES-{k}: computed {c:.3f}*2^{e}  published {p}*2^{e}")
    rows = []
    print("\n== Normalised per-unit metrics (forward + adjoint) ==")
    for k in (128, 192, 256):
        for name, u in (("pipeline[Jiang2025]", pipe[k]), ("round-in-place[Jiang2025]", rip[k]), ("legacy-Toffoli-model[Langenberg2020]", lang[k])):
            r = metrics_row(u); r.update(k=k, design=name); rows.append(r)
            print(f"AES-{k} {name:40s} W={r['W']:5d} DF={r['DF']:6d} DT={r['DT']:6d} FDW={r['FDW']:.3e} TDW={r['TDW']:.3e} FD2W={r['FD2W']:.3e} TD2W={r['TD2W']:.3e}")
    with open("results/part1_unit_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["k", "design", "W", "DF", "DT", "FDW", "TDW", "FD2W", "TD2W"]); w.writeheader(); w.writerows(rows)
    print("\n== Break-even ratios round-in-place / pipeline (<1 => round-in-place better) ==")
    br = []
    for k in (128, 192, 256):
        b = breakeven_ratios(rip[k], pipe[k]); b['k'] = k; br.append(b)
        print(f"AES-{k}: alpha={b['alpha']:.3f} beta={b['beta']:.3f} alpha*beta={b['ab']:.3f} alpha^2*beta={b['a2b']:.3f} | T: {b['aTb']:.3f} {b['aT2b']:.3f}")
    with open("results/part1_breakeven.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(br[0].keys())); w.writeheader(); w.writerows(br)
    print("\n== Grover level (log2). rk = ceil(k/128) ==")
    gr = []
    for k in (128, 192, 256):
        for name, u in (("pipeline[Jiang2025]", pipe[k]), ("round-in-place[Jiang2025]", rip[k])):
            for m in (40, 64, 96):
                g = grover_cost(u, k, m); g.update(design=name, maxdepth_log2=m); gr.append(g)
                print(f"AES-{k} {name:28s} MAXDEPTH=2^{m:<3d} Dtot=2^{g['log2_Dtot']:.2f} S=2^{g['log2_S']:.2f} qubits=2^{g['log2_qubits']:.2f} DW=2^{g['log2_DW']:.2f} parallelised={g['parallelised']}")
    with open("results/part1_grover.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(gr[0].keys())); w.writeheader(); w.writerows(gr)
    print("\nCSV written to ./results/")

if __name__ == "__main__": main()
