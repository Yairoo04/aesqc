#!/usr/bin/env python3
"""T4+T5: Sweep lookahead schedule and generate wavefront.csv."""
import csv, math, os

def main(out_dir="results"):
    os.makedirs(out_dir, exist_ok=True)
    from aesqc.lookahead import lookahead_metrics
    
    rows = []
    for k in [128, 192, 256]:
        for p in [4, 8, 16, 20]:
            m = lookahead_metrics(k, p)
            # Serial co-opt values from existing part2_comparison.csv
            coopt_DF_serial = {128: {4:64862, 8:33702, 16:21922, 20:21922},
                               192: {4:69594, 8:35114, 16:22244, 20:22244},
                               256: {4:88748, 8:44938, 16:29458, 20:29458}}
            coopt_W = {128:{4:1632,8:1680,16:1824,20:1888},
                       192:{4:1952,8:2000,16:2144,20:2208},
                       256:{4:2272,8:2320,16:2464,20:2528}}
            base_DF = {128:{4:53924,8:27032,16:11810,20:11810},
                       192:{4:60842,8:30678,16:14180,20:14180},
                       256:{4:74526,8:37464,16:16556,20:16556}}
            base_W  = {128:{4:3200,8:3232,16:3392,20:3456},
                       192:{4:3648,8:3680,16:3840,20:3904},
                       256:{4:4320,8:4352,16:4512,20:4576}}
            
            D_ser = coopt_DF_serial.get(k, {}).get(p, m['D_la'])
            W_co = coopt_W.get(k, {}).get(p, m['W_la'])
            D_base = base_DF.get(k, {}).get(p, m['D_la'])
            W_base = base_W.get(k, {}).get(p, m['W_la'])
            
            FDW_la = m['D_la'] * m['W_la']
            D2W_la = m['D_la']**2 * m['W_la']
            FDW_ser = D_ser * W_co
            D2W_base = D_base**2 * W_base
            
            delta_FDW_pct = (FDW_la - FDW_ser) / FDW_ser * 100.0
            delta_D2W_pct = (D2W_la - D2W_base) / D2W_base * 100.0
            
            rows.append(dict(
                k=k, p=p, policy='lookahead',
                W_unit=m['W_la'], D_F=m['D_la'], D_T=m['DT_la'],
                FDW=FDW_la, D2W=D2W_la,
                alpha_vs_base=round(m['D_la']/D_base, 3),
                beta_vs_base=round(m['W_la']/W_base, 3),
                delta_FDW_pct=round(delta_FDW_pct, 1),
                delta_D2W_pct=round(delta_D2W_pct, 1),
            ))
    
    path = os.path.join(out_dir, "wavefront.csv")
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wavefront.csv written ({len(rows)} rows)")
    
    # Print Table wavefront (p=20 rows for paper)
    print("\nTable wavefront (p=20):")
    print(f"{'k':>5} {'alpha_ser':>10} {'delta_D2W_ser':>14} {'alpha_la':>10} {'W_la':>8} {'D_la':>10} {'delta_D2W_la':>14}")
    alpha_ser = {128: 1.86, 192: 1.57, 256: 1.78}
    delta_D2W_ser = {128: '+88.2%', 192: '+39.2%', 256: '+74.9%'}
    for row in [r for r in rows if r['p'] == 20]:
        k = row['k']
        print(f"{k:>5} {alpha_ser[k]:>10.2f} {delta_D2W_ser[k]:>14} "
              f"{row['alpha_vs_base']:>10.3f} {row['W_unit']:>8} {row['D_F']:>10} "
              f"{row['delta_D2W_pct']:>+13.1f}%")

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='results')
    a = ap.parse_args()
    main(a.out)

