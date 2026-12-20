"""Figure of the graphical abstract: RPSS over the no-index control in two contrasting cases.

Reads the hypothesis table written by the notebook (table T57) and draws, for Ridge, Random Forest
and the neural network, the RPSS with its 95% CI for NINO3.4 at L4 in the NNEB dry season and for
TSA at L8 in the ENEB rainy season. Size 50 × 60 mm, legible at the journal's graphical-abstract scale.

Writes article/outputs/<mode>/figures/graphical_abstract.png.

Usage: python article/graphical_abstract.py [--mode full|pilot]
"""
import argparse
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
METHODS = ['Ridge', 'Random Forest', 'Neural network']
COLOURS = ['#1f5fa8', '#e0a030', '#8a4f9e']
CASES = [('NNEB', 'dry season', 'NINO3.4'), ('ENEB', 'rainy season', 'TSA')]
TICKS = ['NNEB\ndry season\nNINO3.4 (L4)', 'ENEB\nrainy season\nTSA (L8)']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='full')
    mode = ap.parse_args().mode
    tables = ROOT / 'results' / mode / 'tables'
    hyp = pd.read_csv(sorted(tables.glob('T*_hypothesis_methods.csv'))[0])
    dest = Path(__file__).resolve().parent / 'outputs' / mode / 'figures'
    dest.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.linewidth': 0.6})
    f, ax = plt.subplots(figsize=(50 / 25.4, 60 / 25.4))
    for j, (target, case, index) in enumerate(CASES):
        for n, method in enumerate(METHODS):
            r = hyp[(hyp['method'] == method) & (hyp.target == target) & (hyp.case == case)
                    & (hyp['index'] == index)].iloc[0]
            x = j + (n - 1) * 0.25
            ax.bar(x, r['RPSS over the model without index (%)'], 0.22, color=COLOURS[n],
                   label=method if j == 0 else None)
            ax.plot([x, x], [r['CI95 lower'], r['CI95 upper']], color='k', lw=0.7)
    ax.axhline(0, color='k', lw=0.5)
    ax.set_xticks([0, 1]); ax.set_xticklabels(TICKS, fontsize=5.6)
    ax.set_ylabel('RPSS over model without index (%)', fontsize=6)
    ax.legend(frameon=False, fontsize=5.6, loc='upper right'); ax.set_ylim(-13, 17)
    f.tight_layout(pad=0.3)
    f.savefig(dest / 'graphical_abstract.png', dpi=600)
    plt.close(f)
    print('written to', dest.relative_to(ROOT))


if __name__ == '__main__':
    main()
