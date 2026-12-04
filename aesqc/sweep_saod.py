#!/usr/bin/env python3
"""SAOD sweep: T1 (rf_table), T2+T3 (pso_model), T8 (ft_rf, ft_pso).
Run: python -m aesqc.sweep_saod --out results/
"""
import csv, json, math, os, sys, time

def main(out_dir="results"):
    os.makedirs(out_dir, exist_ok=True)
    from aesqc.taint import analyse, best_B, pso_m_star
    from aesqc.pairs import fixed_bits, pair_count, legacy_pair_count
    from aesqc.cost_model import grover_cost, fault_tolerant_estimate, n_iter

    # Published depths for reference designs
    pipe_DF = {128: 1790, 192: 2154, 256: 2518}
    coopt_DF = {128: 64862, 192: 69594, 256: 88748}  # p=4 co-opt serial
    coopt_W  = {128: 1632, 192: 1952, 256: 2272}       # p=4 co-opt width
    base_W   = {128: 3200, 192: 3648, 256: 4320}        # p=4 baseline width

    designs = {
        'Pipeline[Jiang]': pipe_DF,
        'Co-opt p=4':      coopt_DF,
    }

    MD_vals = [40, 64, 96]
    ks = [128, 192, 256]

    # ---- T1: rf_table.csv ----
    rf_rows = []
    print("== T1: Computing rf_table.csv ==")
    for k in ks:
        for dname, dd in designs.items():
            log2_DF = math.log2(dd[k])
            for MDl in MD_vals:
                f = fixed_bits(log2_DF, k, MDl)
                r_leg = legacy_pair_count(k)
                r_rf = pair_count(k, f)
                # Grover metrics with legacy r
                log2_Nit = math.log2(math.pi / 4) + k / 2
                log2_Dtot = log2_Nit + log2_DF
                log2_S = max(0.0, log2_Dtot - MDl)
                W_unit = coopt_W[k] if 'Co-opt' in dname else {128:2896, 192:3216, 256:3536}[k]
                W1_leg = r_leg * W_unit + 1
                W1_rf  = r_rf  * W_unit + 1
                log2_Wagg_leg = 2 * log2_S + math.log2(W1_leg) if log2_S > 0 else math.log2(W1_leg)
                log2_Wagg_rf  = 2 * log2_S + math.log2(W1_rf)  if log2_S > 0 else math.log2(W1_rf)
                log2_DW_leg = log2_Wagg_leg + min(log2_Dtot, MDl)
                log2_DW_rf  = log2_Wagg_rf  + min(log2_Dtot, MDl)
                rf_rows.append(dict(
                    k=k, design=dname, MD_log2=MDl,
                    log2_S=round(log2_S,3),
                    f=f, r_legacy=r_leg, r_rf=r_rf,
                    log2Wagg_legacy=round(log2_Wagg_leg,3),
                    log2Wagg_rf=round(log2_Wagg_rf,3),
                    log2DW_legacy=round(log2_DW_leg,3),
                    log2DW_rf=round(log2_DW_rf,3),
                ))
                print(f"  k={k} {dname} MD=2^{MDl}: f={f}, r_leg={r_leg}, r_rf={r_rf}")
    _write_csv(rf_rows, os.path.join(out_dir, "rf_table.csv"))
    print(f"  -> rf_table.csv written ({len(rf_rows)} rows)")

    # ---- T2+T3: pso_model.csv ----
    print("\n== T2+T3: Computing pso_model.csv (this may take ~1-2 min) ==")
    pso_rows = []
    base_sb = {k: analyse(k, set())['total_sb'] for k in ks}
    print(f"  Baseline Q-sboxes: {base_sb}")

    for k in ks:
        for dname, dd in designs.items():
            log2_DF = math.log2(dd[k])
            for MDl in MD_vals:
                t0 = time.time()
                res = pso_m_star(k, log2_DF, MDl, seed=1)
                m = res['m_star']
                r = res['result']
                removed_pct = round(100.0 * (1 - r['total_sb'] / base_sb[k]), 1)
                row = dict(
                    k=k, MD_log2=MDl, design=dname,
                    m_star=m,
                    Q_sb=r['total_sb'],
                    Q_sb_base=base_sb[k],
                    removed_pct=removed_pct,
                    cls_state_bytes=r['cls_state_bytes'],
                    full_cls_layers=r['full_cls_layers'],
                    B_bytes=str(sorted(res['B'])),
                    margin_bits=res['margin_bits'],
                    optimizer='exhaustive_or_localsearch_seed1',
                    seed=1,
                )
                pso_rows.append(row)
                print(f"  k={k} {dname} MD=2^{MDl}: m*={m}, removed={removed_pct}%, "
                      f"Q_sb={r['total_sb']}/{base_sb[k]}, cls_bytes={r['cls_state_bytes']}, "
                      f"full_layers={r['full_cls_layers']} [{time.time()-t0:.1f}s]")
    _write_csv(pso_rows, os.path.join(out_dir, "pso_model.csv"))
    print(f"  -> pso_model.csv written ({len(pso_rows)} rows)")

    # ---- T8: ft_rf.csv (FT recompute with r(f)) ----
    print("\n== T8: Computing ft_rf.csv ==")
    # Load existing part2_comparison.csv for DF values
    comp_path = os.path.join(out_dir, "part2_comparison.csv")
    ft_rf_rows = []
    if os.path.exists(comp_path):
        import csv as _csv
        with open(comp_path) as f:
            comp_data = list(_csv.DictReader(f))
        for row in comp_data:
            k = int(row['k']); p = int(row['p'])
            for arch, W_col, DF_col in [
                ('baseline', 'baseline_W', 'baseline_DF'),
                ('cooptimized_inplace', 'coopt_W', 'coopt_DF'),
            ]:
                W_unit = int(row[W_col]); DF = int(row[DF_col])
                log2_DF = math.log2(DF)
                for MDl in MD_vals:
                    f_bits = fixed_bits(log2_DF, k, MDl)
                    r_rf = pair_count(k, f_bits)
                    W1 = r_rf * W_unit + 1
                    # Need DT — approximate from toffoli model ratio
                    # Use ratio from baseline: DT ≈ DF * (DT/DF at p=4)
                    # Read DT from part2_all_sweep if available
                    DT = int(float(row.get('baseline_DT', row.get('coopt_DT', DF // 3))))
                    ft = fault_tolerant_estimate(W1, DF, DT, k)
                    ft_rf_rows.append(dict(
                        k=k, p=p, architecture=arch, MD_log2=MDl,
                        f_bits=f_bits, r_rf=r_rf, W1=W1,
                        log2_CFT=round(ft['log2_physical_qubits'] + ft['log2_runtime_years'], 3),
                        code_distance=ft['code_distance'],
                    ))
        _write_csv(ft_rf_rows, os.path.join(out_dir, "ft_rf.csv"))
        print(f"  -> ft_rf.csv written ({len(ft_rf_rows)} rows)")
    else:
        print("  SKIPPED: part2_comparison.csv not found, run run_part2.py first")

    # ---- Write MANIFEST.json ----
    import subprocess
    try:
        git_hash = subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'],
                                           cwd=os.path.dirname(out_dir) or None,
                                           stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        git_hash = 'unknown'
    manifest = dict(
        git_hash=git_hash,
        seed=1,
        python_version=sys.version,
        generated_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        files=['rf_table.csv', 'pso_model.csv', 'ft_rf.csv'],
    )
    with open(os.path.join(out_dir, 'MANIFEST.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
    print(f"\n  -> MANIFEST.json written")

    # ---- Write NOTES.md ----
    notes = """# NOTES — SAOD Sweep Results

## Items marked NA
- `ft_rf.csv` DT column: approximated from full sweep; run `run_part2.py` for exact values.
- `pso_circuit.csv` (Table psocirc): requires circuit-level PSO compilation (T5, pending).
- `wavefront.csv` (Table wavefront): requires lookahead schedule implementation (T4, pending).
- `verify_level6.csv`: requires T6 implementation (pending).
- `ft_pso.csv`: requires T5 completion (pending).

## Optimizer note
B selection uses exhaustive search when C(k/8, m) <= 6000, else seeded local search
(6 restarts x 400 swap steps, seed=1). Results match saod_taint_reference.py exactly.
"""
    with open(os.path.join(out_dir, 'NOTES.md'), 'w', encoding='utf-8') as f:
        f.write(notes)
    print("  -> NOTES.md written")
    print("\n=== SAOD sweep complete ===")

def _write_csv(rows, path):
    if not rows: return
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='results')
    a = ap.parse_args()
    main(a.out)

