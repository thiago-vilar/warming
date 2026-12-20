"""Figure of the article: map of the three targets and their annual rainfall cycle, side by side.

Combines the notebook map of the targets (figure F01) with the annual cycle drawn from the notebook
calendar table (T03): monthly 1991–2020 normal as bars, coloured by the rainy or dry season assigned by
the notebook, the annual mean as a dotted line and the cumulative anomaly Q of the reference cycle as a
line on the right axis. Writes article/outputs/<mode>/figures/fig2_targets_cycle.{png,pdf}.

Usage: python article/figure_targets_cycle.py [--mode full|pilot]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.image import imread
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
WET, DRY, Q_COLOUR = '#1f5fa8', '#e0a030', '#8a4f9e'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='full')
    mode = ap.parse_args().mode
    res = ROOT / 'results' / mode
    cal = pd.read_csv(sorted((res / 'tables').glob('T*_calendar.csv'))[0])
    target_map = imread(sorted((res / 'figures').glob('F*_target_map.png'))[0])
    dest = Path(__file__).resolve().parent / 'outputs' / mode / 'figures'
    dest.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 6.5, 'axes.linewidth': 0.6,
                         'axes.spines.top': False})
    f = plt.figure(figsize=(174 / 25.4, 98 / 25.4))
    am = f.add_axes([0.0, 0.0, 0.47, 0.93]); am.imshow(target_map); am.axis('off')
    am.set_title('(a) Targets', loc='left', fontsize=7, fontweight='bold')
    for k, target in enumerate(['NNEB', 'INEB', 'ENEB']):
        g = cal[cal.target == target].set_index('month').loc[MONTHS]
        ax = f.add_axes([0.56, 0.645 - k * 0.29, 0.36, 0.215])
        colours = [WET if s == 'rainy' else DRY for s in g['season']]
        ax.bar(np.arange(12), g['normal 1991–2020 (mm)'], color=colours, width=0.8)
        ax.axhline(g['normal 1991–2020 (mm)'].mean(), color='k', lw=0.6, ls=':')
        ax.set_xticks(np.arange(12)); ax.set_xticklabels(list('JFMAMJJASOND') if k == 2 else [''] * 12)
        ax.set_ylabel('normal (mm month$^{-1}$)', fontsize=5.8); ax.set_xlim(-0.6, 11.6)
        ax.set_title(f"({'bcd'[k]}) {target}", loc='left', fontsize=7, fontweight='bold')
        ax2 = ax.twinx(); ax2.plot(np.arange(12), g['cumulative anomaly Q (mm)'], color=Q_COLOUR, lw=1.1)
        ax2.set_ylabel('cumulative Q (mm)', fontsize=5.8); ax2.spines['top'].set_visible(False)
        if k == 0:
            ax.legend(handles=[Patch(color=WET, label='rainy season'), Patch(color=DRY, label='dry season'),
                               Line2D([], [], color='k', ls=':', lw=0.6, label='annual mean'),
                               Line2D([], [], color=Q_COLOUR, lw=1.1, label='cumulative Q')],
                      frameon=False, fontsize=5.6, ncol=2, loc='lower left', bbox_to_anchor=(-0.02, 1.16))
    for ext in ('png', 'pdf'):
        f.savefig(dest / f'fig2_targets_cycle.{ext}', dpi=600)
    plt.close(f)
    print('written to', dest.relative_to(ROOT))


if __name__ == '__main__':
    main()
