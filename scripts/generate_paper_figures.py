"""
Publication figure generator for Q1 Journal submission (Minimalist IEEE/ACM Style).
Removes all floating presentation-style callout boxes and arrows:
  - Clean, pure, uncluttered plots matching standard Q1 publications
  - Numbers and detailed interpretations are deferred to Table 4 and the caption/text
  - Thin, elegant lines (lw=0.9 - 1.0) and delicate markers matching Curve 1 & 2
  - Palette: Soft Blue (#2b7bba), Soft Orange (#e68a1d), Muted Red (#c0392b)
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Typography & Layout configuration matching IEEE / Springer Q1
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.serif'] = ['Times New Roman', 'DejaVu Serif', 'STIXGeneral']
plt.rcParams['mathtext.fontset'] = 'stix'
plt.rcParams['axes.linewidth'] = 0.65
plt.rcParams['axes.labelsize'] = 9.0
plt.rcParams['axes.titlesize'] = 9.0
plt.rcParams['xtick.labelsize'] = 8.0
plt.rcParams['ytick.labelsize'] = 8.0
plt.rcParams['xtick.major.width'] = 0.6
plt.rcParams['ytick.major.width'] = 0.6
plt.rcParams['xtick.major.size'] = 3.0
plt.rcParams['ytick.major.size'] = 3.0
plt.rcParams['legend.fontsize'] = 6.8
plt.rcParams['figure.dpi'] = 300

ROOT_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(ROOT_DIR, "figures_out")
DATA_DIR   = os.path.join(ROOT_DIR, "results")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# User-requested palette:
# Xanh nhat (Soft Blue), Vang cam nhe (Soft Amber/Orange), Do (Muted Red)
C_RED    = '#c0392b'  # Muted elegant red (AES-128)
C_BLUE   = '#2b7bba'  # Soft light blue (AES-192 / Curve 1)
C_ORANGE = '#e68a1d'  # Soft yellow-orange (AES-256 / Curve 2)
LINE_W   = 0.95
LINE_W_THIN = 0.85
MK_SIZE  = 3.6

# -------------------------------------------------------------
# 1. FIG BREAKEVEN: Analytical (alpha, beta) trade-off plane
# -------------------------------------------------------------
def generate_fig_breakeven():
    fig, ax = plt.subplots(figsize=(3.45, 2.70), layout='constrained')
    
    alpha = np.linspace(0.8, 2.25, 400)
    beta_dw = 1.0 / alpha
    beta_md = 1.0 / (alpha ** 2)
    
    # Boundary curves with thin, delicate lines
    ax.plot(alpha, beta_dw, color=C_BLUE, linewidth=LINE_W, label=r'$\alpha\beta = 1$ ($\mathcal{D}_F W$)')
    ax.plot(alpha, beta_md, color=C_RED, linewidth=LINE_W, linestyle='--', dashes=(4, 2.5), 
            label=r'$\alpha^2\beta = 1$ ($\mathcal{D}_F^2 W$)')
    
    # Inversion window: soft pale peach/amber fill
    ax.fill_between(alpha, beta_md, beta_dw, where=(beta_dw >= beta_md),
                    color='#fef7ed', alpha=0.95, edgecolor='none', 
                    label=r'Inversion window')
    
    # Data points from part1_breakeven.csv
    # AES-128: alpha=1.828, beta=0.555
    ax.scatter(1.8279, 0.5552, color=C_RED, marker='s', s=20, 
               edgecolors='black', linewidth=0.5, zorder=6, label='AES-128 (A)')
    # AES-192: alpha=1.825, beta=0.520
    ax.scatter(1.8254, 0.5199, color=C_BLUE, marker='^', s=24, 
               edgecolors='black', linewidth=0.5, zorder=6, label='AES-192 (A)')
    # AES-256: alpha=1.824, beta=0.491
    ax.scatter(1.8237, 0.4910, color=C_ORANGE, marker='D', s=18, 
               edgecolors='black', linewidth=0.5, zorder=6, label='AES-256 (A)')
    
    # Scenario B data points (open circles, tiny)
    ax.scatter([1.8279/2.0, 1.8254/2.0, 1.8237/2.0], 
               [0.5552, 0.5199, 0.4910], 
               facecolors='white', edgecolors='#444444', marker='o', s=18, linewidth=0.7, zorder=6, 
               label='Scenario B (hyp.)')
    
    ax.set_xlim(0.8, 2.25)
    ax.set_ylim(0.22, 1.20)
    ax.set_xlabel(r'Depth ratio $\alpha = D_{\mathrm{new}} / D_{\mathrm{base}}$')
    ax.set_ylabel(r'Width ratio $\beta = W_{\mathrm{new}} / W_{\mathrm{base}}$')
    ax.grid(True, linestyle=':', alpha=0.35, linewidth=0.45, color='#aaaaaa')
    
    # Clean legend in top right (completely free of curves)
    ax.legend(loc='upper right', frameon=True, framealpha=0.95, edgecolor='#e0e0e0', 
              fontsize=6.5, labelspacing=0.22, handlelength=1.5)
    
    out_path = os.path.join(OUTPUT_DIR, "fig_breakeven.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Generated: {out_path}")

# -------------------------------------------------------------
# 2. FIG PARETO WIDTH: Logical Width vs S-box Parallelism
# -------------------------------------------------------------
def generate_fig_pareto_width():
    df = pd.read_csv(os.path.join(DATA_DIR, "part2_comparison.csv"))
    
    fig, ax = plt.subplots(figsize=(3.45, 2.65), layout='constrained')
    
    df128 = df[df['k'] == 128]
    df192 = df[df['k'] == 192]
    df256 = df[df['k'] == 256]
    
    # Baseline: thin dashed lines, hollow markers
    ax.plot(df128['p'], df128['baseline_W'], linestyle='--', dashes=(3.5, 2.5), marker='s', markersize=MK_SIZE, 
            markerfacecolor='white', markeredgewidth=0.7, color=C_RED, linewidth=LINE_W_THIN, label='AES-128 (Base)')
    ax.plot(df192['p'], df192['baseline_W'], linestyle='--', dashes=(3.5, 2.5), marker='^', markersize=MK_SIZE + 0.5, 
            markerfacecolor='white', markeredgewidth=0.7, color=C_BLUE, linewidth=LINE_W_THIN, label='AES-192 (Base)')
    ax.plot(df256['p'], df256['baseline_W'], linestyle='--', dashes=(3.5, 2.5), marker='D', markersize=MK_SIZE - 0.3, 
            markerfacecolor='white', markeredgewidth=0.7, color=C_ORANGE, linewidth=LINE_W_THIN, label='AES-256 (Base)')
    
    # Co-optimized: thin solid lines, small filled markers
    ax.plot(df128['p'], df128['coopt_W'], linestyle='-', marker='s', markersize=MK_SIZE, 
            color=C_RED, linewidth=LINE_W, label='AES-128 (Co-opt)')
    ax.plot(df192['p'], df192['coopt_W'], linestyle='-', marker='^', markersize=MK_SIZE + 0.5, 
            color=C_BLUE, linewidth=LINE_W, label='AES-192 (Co-opt)')
    ax.plot(df256['p'], df256['coopt_W'], linestyle='-', marker='D', markersize=MK_SIZE - 0.3, 
            color=C_ORANGE, linewidth=LINE_W, label='AES-256 (Co-opt)')
    
    ax.set_xlabel(r'S-box parallelism $p$')
    ax.set_ylabel(r'Logical width $W_{\mathrm{unit}}$ (qubits)')
    ax.set_xticks([1, 2, 4, 5, 10, 20])
    ax.set_ylim(1300, 5200)
    ax.grid(True, linestyle=':', alpha=0.35, linewidth=0.45, color='#aaaaaa')
    
    # Clean minimalist legend at top left
    ax.legend(loc='upper left', ncol=2, frameon=True, framealpha=0.95, edgecolor='#e0e0e0', 
              fontsize=6.5, columnspacing=0.6, labelspacing=0.22, handlelength=1.4)
    
    out_path = os.path.join(OUTPUT_DIR, "fig_pareto_width.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Generated: {out_path}")

# -------------------------------------------------------------
# 3. FIG METRIC INVERSION: Savings Delta vs Parallelism p
# -------------------------------------------------------------
def generate_fig_metric_inversion_p():
    df = pd.read_csv(r"aesqc\results\part2_comparison.csv")
    
    fig, ax = plt.subplots(figsize=(3.45, 2.65), layout='constrained')
    
    df128 = df[df['k'] == 128]
    df192 = df[df['k'] == 192]
    df256 = df[df['k'] == 256]
    
    # Zero parity line (thin)
    ax.axhline(0, color='#333333', linewidth=0.6, linestyle='-', zorder=1)
    
    # Soft background shading for regions
    ax.axhspan(0, 55, color='#f2f9f4', alpha=0.85, zorder=0)
    ax.axhspan(-98, 0, color='#fdf4f4', alpha=0.85, zorder=0)
    
    p_vals = np.array(df128['p'])
    p_off_left  = p_vals * 0.97
    p_off_right = p_vals * 1.03
    
    # FDW Savings: dotted thin lines
    ax.plot(p_off_left, df128['FDW_savings_pct'], linestyle=':', dashes=(1.5, 2.0), marker='s', markersize=3.0, 
            color=C_RED, alpha=0.65, linewidth=0.8, label='AES-128 (FDW)')
    ax.plot(p_vals, df192['FDW_savings_pct'], linestyle=':', dashes=(1.5, 2.0), marker='^', markersize=3.4, 
            color=C_BLUE, alpha=0.65, linewidth=0.8, label='AES-192 (FDW)')
    ax.plot(p_off_right, df256['FDW_savings_pct'], linestyle=':', dashes=(1.5, 2.0), marker='D', markersize=2.8, 
            color=C_ORANGE, alpha=0.65, linewidth=0.8, label='AES-256 (FDW)')
    
    # DF^2 W Savings: thin solid lines
    ax.plot(p_off_left, df128['FD2W_savings_pct'], linestyle='-', marker='s', markersize=3.4, 
            color=C_RED, linewidth=LINE_W, label=r'AES-128 ($\mathcal{D}_F^2 W$)')
    ax.plot(p_vals, df192['FD2W_savings_pct'], linestyle='-', marker='^', markersize=3.8, 
            color=C_BLUE, linewidth=LINE_W, label=r'AES-192 ($\mathcal{D}_F^2 W$)')
    ax.plot(p_off_right, df256['FD2W_savings_pct'], linestyle='-', marker='D', markersize=3.2, 
            color=C_ORANGE, linewidth=LINE_W, label=r'AES-256 ($\mathcal{D}_F^2 W$)')
    
    ax.set_xlabel(r'S-box parallelism $p$')
    ax.set_ylabel(r'Cost savings $\Delta$ relative to baseline (%)')
    ax.set_xticks([1, 2, 4, 5, 10, 20])
    ax.set_ylim(-98, 55)
    ax.grid(True, linestyle=':', alpha=0.35, linewidth=0.45, color='#aaaaaa')
    
    # Clean legend at lower left
    ax.legend(loc='lower left', ncol=2, frameon=True, framealpha=0.95, edgecolor='#e0e0e0', 
              fontsize=6.2, columnspacing=0.5, labelspacing=0.2, handlelength=1.4)
    
    out_path = os.path.join(OUTPUT_DIR, "fig_fd2w_inversion.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Generated: {out_path}")

# -------------------------------------------------------------
# 4. FIG FT PHYSICAL: Physical Qubits vs Parallelism p
# -------------------------------------------------------------
def generate_fig_ft_physical():
    df = pd.read_csv(r"aesqc\results\part2_ft.csv")
    df_t7 = df[df['gate_model'] == 'toffoli-7T']
    
    fig, ax = plt.subplots(figsize=(3.45, 2.65), layout='constrained')
    
    configs = [
        (128, C_RED, 's', 0.98),
        (192, C_BLUE, '^', 1.00),
        (256, C_ORANGE, 'D', 1.02)
    ]
    
    for k, color, shape, x_scale in configs:
        sub_base = df_t7[(df_t7['k'] == k) & (df_t7['architecture'] == 'baseline')]
        sub_co = df_t7[(df_t7['k'] == k) & (df_t7['architecture'] == 'cooptimized_inplace')]
        
        p_base = np.array(sub_base['p']) * x_scale
        p_co   = np.array(sub_co['p']) * x_scale
        
        ax.plot(p_base, sub_base['physical_qubits'] / 1e6, linestyle='--', dashes=(3.5, 2.5), marker=shape, 
                markersize=MK_SIZE, markerfacecolor='white', markeredgewidth=0.7, color=color, linewidth=LINE_W_THIN, label=f'AES-{k} (Base)')
        ax.plot(p_co, sub_co['physical_qubits'] / 1e6, linestyle='-', marker=shape, 
                markersize=MK_SIZE, color=color, linewidth=LINE_W, label=f'AES-{k} (Co-opt)')
    
    ax.set_xlabel(r'S-box parallelism $p$')
    ax.set_ylabel(r'Physical qubits $Q_{\mathrm{phys}}$ ($\times 10^6$)')
    ax.set_xticks([1, 2, 4, 5, 10, 20])
    ax.set_ylim(0, 215)
    ax.grid(True, linestyle=':', alpha=0.35, linewidth=0.45, color='#aaaaaa')
    
    # Clean legend at top left
    ax.legend(loc='upper left', ncol=2, frameon=True, framealpha=0.95, edgecolor='#e0e0e0', 
              fontsize=6.5, columnspacing=0.5, labelspacing=0.22, handlelength=1.4)
    
    out_path = os.path.join(OUTPUT_DIR, "fig_ft_physical.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Generated: {out_path}")

# -------------------------------------------------------------
# 5. FIG CO-OPT COMBINED: 2-Panel Figure (Width + Inversion)
# -------------------------------------------------------------
def generate_fig_coopt_combined():
    df = pd.read_csv(r"aesqc\results\part2_comparison.csv")
    df128 = df[df['k'] == 128]
    df192 = df[df['k'] == 192]
    df256 = df[df['k'] == 256]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.65), layout='constrained')
    
    # Panel (a): Logical Width
    ax1.plot(df128['p'], df128['baseline_W'], linestyle='--', dashes=(3.5, 2.5), marker='s', markersize=3.2, 
             markerfacecolor='white', markeredgewidth=0.7, color=C_RED, linewidth=LINE_W_THIN, label='AES-128 (Base)')
    ax1.plot(df192['p'], df192['baseline_W'], linestyle='--', dashes=(3.5, 2.5), marker='^', markersize=3.6, 
             markerfacecolor='white', markeredgewidth=0.7, color=C_BLUE, linewidth=LINE_W_THIN, label='AES-192 (Base)')
    ax1.plot(df256['p'], df256['baseline_W'], linestyle='--', dashes=(3.5, 2.5), marker='D', markersize=3.0, 
             markerfacecolor='white', markeredgewidth=0.7, color=C_ORANGE, linewidth=LINE_W_THIN, label='AES-256 (Base)')
    
    ax1.plot(df128['p'], df128['coopt_W'], linestyle='-', marker='s', markersize=3.2, 
             color=C_RED, linewidth=LINE_W, label='AES-128 (Co-opt)')
    ax1.plot(df192['p'], df192['coopt_W'], linestyle='-', marker='^', markersize=3.6, 
             color=C_BLUE, linewidth=LINE_W, label='AES-192 (Co-opt)')
    ax1.plot(df256['p'], df256['coopt_W'], linestyle='-', marker='D', markersize=3.0, 
             color=C_ORANGE, linewidth=LINE_W, label='AES-256 (Co-opt)')
    
    ax1.set_xlabel(r'S-box parallelism $p$')
    ax1.set_ylabel(r'Logical width $W_{\mathrm{unit}}$ (qubits)')
    ax1.set_xticks([1, 2, 4, 5, 10, 20])
    ax1.set_ylim(1300, 5200)
    ax1.grid(True, linestyle=':', alpha=0.35, linewidth=0.45, color='#aaaaaa')
    ax1.set_title('(a) Logical Width Scaling', fontsize=8.5, pad=3)
    
    ax1.legend(loc='upper left', ncol=2, frameon=True, framealpha=0.95, edgecolor='#e0e0e0', 
               fontsize=6.2, columnspacing=0.5, labelspacing=0.2, handlelength=1.4)
    
    # Panel (b): Metric Inversion
    ax2.axhline(0, color='#333333', linewidth=0.6, linestyle='-', zorder=1)
    ax2.axhspan(0, 55, color='#f2f9f4', alpha=0.85, zorder=0)
    ax2.axhspan(-98, 0, color='#fdf4f4', alpha=0.85, zorder=0)
    
    p_vals = np.array(df128['p'])
    p_off_left  = p_vals * 0.97
    p_off_right = p_vals * 1.03
    
    ax2.plot(p_off_left, df128['FDW_savings_pct'], linestyle=':', dashes=(1.5, 2.0), marker='s', markersize=2.8, 
             color=C_RED, alpha=0.65, linewidth=0.8, label='AES-128 (FDW)')
    ax2.plot(p_vals, df192['FDW_savings_pct'], linestyle=':', dashes=(1.5, 2.0), marker='^', markersize=3.2, 
             color=C_BLUE, alpha=0.65, linewidth=0.8, label='AES-192 (FDW)')
    ax2.plot(p_off_right, df256['FDW_savings_pct'], linestyle=':', dashes=(1.5, 2.0), marker='D', markersize=2.6, 
             color=C_ORANGE, alpha=0.65, linewidth=0.8, label='AES-256 (FDW)')
    
    ax2.plot(p_off_left, df128['FD2W_savings_pct'], linestyle='-', marker='s', markersize=3.2, 
             color=C_RED, linewidth=LINE_W, label=r'AES-128 ($\mathcal{D}_F^2 W$)')
    ax2.plot(p_vals, df192['FD2W_savings_pct'], linestyle='-', marker='^', markersize=3.6, 
             color=C_BLUE, linewidth=LINE_W, label=r'AES-192 ($\mathcal{D}_F^2 W$)')
    ax2.plot(p_off_right, df256['FD2W_savings_pct'], linestyle='-', marker='D', markersize=3.0, 
             color=C_ORANGE, linewidth=LINE_W, label=r'AES-256 ($\mathcal{D}_F^2 W$)')
    
    ax2.set_xlabel(r'S-box parallelism $p$')
    ax2.set_ylabel(r'Cost savings $\Delta$ (%)')
    ax2.set_xticks([1, 2, 4, 5, 10, 20])
    ax2.set_ylim(-98, 55)
    ax2.grid(True, linestyle=':', alpha=0.35, linewidth=0.45, color='#aaaaaa')
    ax2.set_title(r'(b) Space--Time Metric Inversion under $\mathcal{D}_F^2 W$', fontsize=8.5, pad=3)
    
    ax2.legend(loc='lower left', ncol=2, frameon=True, framealpha=0.95, edgecolor='#e0e0e0', 
               fontsize=6.0, columnspacing=0.5, labelspacing=0.2, handlelength=1.4)
    
    out_path = os.path.join(OUTPUT_DIR, "fig_coopt_combined.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"Generated: {out_path}")

if __name__ == '__main__':
    generate_fig_breakeven()
    generate_fig_pareto_width()
    generate_fig_metric_inversion_p()
    generate_fig_ft_physical()
    generate_fig_coopt_combined()
    print("All pure minimalist figures generated successfully!")
