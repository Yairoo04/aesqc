#!/usr/bin/env python3
"""Part II platform: build -> verify -> count -> Grover & FT cost for AES oracle circuits.
Supports both baseline (all words stored) and co-optimized (in-place key expansion & shared ancilla pool).
Gate models supported:
  - Toffoli (7 T, T-depth 4, depth 8)
  - AND gate unitary (4 T, T-depth 1, depth 8)
  - AND gate measurement-assisted uncomputation (adjoint has 0 T, 0 T-depth)
"""
import argparse, csv, json, os, time
from aesqc.aes_circuit import AESOracleUnit, verify
from aesqc.revcirc import GateModel
from aesqc.cost_model import grover_cost, fault_tolerant_estimate, rk_default

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, nargs="+", default=[128, 192, 256])
    ap.add_argument("--p", type=int, nargs="+", default=[1, 2, 4, 5, 10, 20])
    ap.add_argument("--verify", action="store_true", default=True, help="verify every circuit before counting")
    ap.add_argument("--n-random", type=int, default=8)
    ap.add_argument("--rk", type=int, default=None, help="plaintext/ciphertext pairs")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    gate_models = [
        GateModel.toffoli_7t(),
        GateModel.and_gate(measurement_uncompute=False),
        GateModel.and_gate(measurement_uncompute=True)
    ]

    all_rows = []
    ft_rows = []
    comparison_rows = []

    print("=" * 70)
    print("RUNNING PART II: CO-OPTIMIZATION & BASELINE SWEEP")
    print("=" * 70)

    for k in a.k:
        for p in a.p:
            for inplace in (False, True):
                arch_name = "cooptimized_inplace" if inplace else "baseline"
                t0 = time.time()
                if a.verify:
                    ok, msg = verify(k, p, a.n_random, inplace_key=inplace)
                    print(f"[verify] AES-{k} p={p:2d} arch={arch_name:18s}: {ok} {msg}")
                    if not ok:
                        raise SystemExit(f"verification FAILED for AES-{k} p={p} {arch_name}")

                u = AESOracleUnit(k, p, inplace_key=inplace)

                for gm in gate_models:
                    m = u.unit_metrics(gm)
                    unit = dict(W=m['qubits'], DF=m['full_depth'], DT=m['T_depth'])
                    row = dict(
                        k=k, p=p, architecture=arch_name, inplace_key=inplace,
                        sbox_calls=u.sbox_calls, **m, build_s=round(time.time() - t0, 2)
                    )
                    row["FDW"] = m['full_depth'] * m['qubits']
                    row["TDW"] = m['T_depth'] * m['qubits']
                    row["FD2W"] = (m['full_depth'] ** 2) * m['qubits']
                    row["TD2W"] = (m['T_depth'] ** 2) * m['qubits']

                    for md in (40, 64, 96):
                        g = grover_cost(unit, k, md, a.rk)
                        row[f"log2_DW_M2^{md}"] = round(g['log2_DW'], 3)
                        row[f"parallelised_M2^{md}"] = g['parallelised']
                    row["log2_Dtot"] = round(g['log2_Dtot'], 3)
                    row["rk"] = g['rk']
                    all_rows.append(row)

                    # Fault-tolerant surface code estimation
                    W1 = g['W1']
                    ft = fault_tolerant_estimate(W1, m['full_depth'], m['T_depth'], k)
                    ft_row = dict(
                        k=k, p=p, architecture=arch_name, gate_model=gm.name,
                        W1=W1, full_depth=m['full_depth'], T_depth=m['T_depth'],
                        code_distance=ft['code_distance'],
                        log2_physical_qubits=ft['log2_physical_qubits'],
                        physical_qubits=ft['physical_qubits'],
                        log2_runtime_years=ft['log2_runtime_years'],
                        time_years=ft['time_years']
                    )
                    ft_rows.append(ft_row)

    # Write all rows
    path_all = os.path.join(a.out, "part2_all_sweep.csv")
    with open(path_all, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    # Separate baseline and co-optimized CSVs for easy access
    baseline_rows = [r for r in all_rows if not r['inplace_key'] and r['gate_model'] == "toffoli-7T"]
    coop_rows = [r for r in all_rows if r['inplace_key'] and r['gate_model'] == "toffoli-7T"]

    with open(os.path.join(a.out, "part2_baseline.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(baseline_rows[0].keys()))
        w.writeheader()
        w.writerows(baseline_rows)

    with open(os.path.join(a.out, "part2_cooptimized.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(coop_rows[0].keys()))
        w.writeheader()
        w.writerows(coop_rows)

    with open(os.path.join(a.out, "part2_ft.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ft_rows[0].keys()))
        w.writeheader()
        w.writerows(ft_rows)

    # Compute comparison summary
    for k in a.k:
        for p in a.p:
            b = next(r for r in baseline_rows if r['k'] == k and r['p'] == p)
            c = next(r for r in coop_rows if r['k'] == k and r['p'] == p)
            width_savings = (b['qubits'] - c['qubits']) / b['qubits'] * 100.0
            fdw_savings = (b['FDW'] - c['FDW']) / b['FDW'] * 100.0
            fd2w_savings = (b['FD2W'] - c['FD2W']) / b['FD2W'] * 100.0
            comparison_rows.append(dict(
                k=k, p=p,
                baseline_W=b['qubits'], coopt_W=c['qubits'], width_reduction_pct=round(width_savings, 2),
                baseline_DF=b['full_depth'], coopt_DF=c['full_depth'],
                baseline_FDW=b['FDW'], coopt_FDW=c['FDW'], FDW_savings_pct=round(fdw_savings, 2),
                baseline_FD2W=b['FD2W'], coopt_FD2W=c['FD2W'], FD2W_savings_pct=round(fd2w_savings, 2),
            ))

    with open(os.path.join(a.out, "part2_comparison.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison_rows[0].keys()))
        w.writeheader()
        w.writerows(comparison_rows)

    print("\n" + "=" * 70)
    print("CO-OPTIMIZATION COMPARISON SUMMARY (Toffoli Model, p=20 max parallelism):")
    print("=" * 70)
    for row in [r for r in comparison_rows if r['p'] == 20]:
        print(f"AES-{row['k']} p=20: Width {row['baseline_W']} -> {row['coopt_W']} (-{row['width_reduction_pct']}%), "
              f"FDW savings: {row['FDW_savings_pct']}%, FD2W savings: {row['FD2W_savings_pct']}%")

    print(f"\nGenerated files written to {a.out}/:")
    print("  - part2_cooptimized.csv")
    print("  - part2_baseline.csv")
    print("  - part2_comparison.csv")
    print("  - part2_ft.csv")
    print("  - part2_all_sweep.csv")

if __name__ == "__main__":
    main()
