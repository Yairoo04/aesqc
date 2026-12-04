#!/usr/bin/env python3
"""Master SAOD runner — generates all T1-T6 CSVs and prints paper-ready numbers.
Usage: cd aesqc && python run_saod.py
"""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '.')

from aesqc.sweep_saod import main as run_saod
from aesqc.sweep_wavefront import main as run_wavefront
from aesqc.verify_level6 import run_all as run_level6

OUT = "results"

print("=" * 70)
print("SAOD SWEEP (T1: rf_table, T2+T3: pso_model, T8: ft_rf)")
print("=" * 70)
run_saod(OUT)

print("\n" + "=" * 70)
print("WAVEFRONT SWEEP (T4: lookahead model)")
print("=" * 70)
run_wavefront(OUT)

print("\n" + "=" * 70)
print("VERIFICATION LEVEL 6 (T6: PSO subspace test)")
print("=" * 70)
run_level6(OUT)

print("\n" + "=" * 70)
print("ALL DONE — check results/ for CSV files")
print("=" * 70)

