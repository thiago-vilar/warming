"""Stability of the lagged links between training and test, and an auxiliary summary figure.

For each of the 27 combinations of target, case and index, recomputes the Pearson correlation between
the index at the assigned lag L* (notebook table T11) and the rainfall position u, separately in the
training years (hydrological years up to 2010 in NNEB and 2009 in INEB and ENEB) and in the test years
(2011–2025 in NNEB, 2011–2024 in INEB and ENEB). Indices as published by NOAA PSL, standardized by
1981–2010. Descriptive only: the hypothesis test remains that of the notebook.

Writes article/outputs/<mode>/link_stability.csv and an auxiliary summary figure, not used in the
article, figures/fig_summary.{png,pdf}: RPSS over the no-index control (notebook table T57) for the
key combinations.

Usage: python article/link_stability.py [--mode full|pilot]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FILES = {'TSA': 'tsa.data', 'NINO3.4': 'nina34.anom.data', 'AMM': 'amm.data'}
SEASON = {'hydrological year': None, 'rainy season': 'rainy', 'dry season': 'dry'}
METHODS = ['Ridge', 'Random Forest', 'Neural network']
COLOURS = ['#1f5fa8', '#e0a030', '#8a4f9e']
# combinations shown in the figure: (target, case, index)
KEY = [('NNEB', 'dry season', 'NINO3.4'), ('NNEB', 'hydrological year', 'NINO3.4'),
       ('NNEB', 'rainy season', 'TSA'), ('NNEB', 'rainy season', 'NINO3.4'), ('ENEB', 'rainy season', 'TSA')]
TICKS = ['NNEB\ndry\nNINO3.4 L4', 'NNEB\nyear\nNINO3.4 L4', 'NNEB\nrainy\nTSA L2', 'NNEB\nrainy\nNINO3.4 L1',
         'ENEB\nrainy\nTSA L8']


def read_index(path):
    """NOAA PSL monthly table (year followed by 12 values; missing below −90), standardized by 1981–2010."""
    values = {}
    for line in path.read_text().splitlines()[1:]:
        p = line.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:], 1):
                v = float(v)
                values[pd.Timestamp(int(p[0]), m, 1)] = np.nan if v < -90 else v
    s = pd.Series(values).sort_index()
    ref = s['1981':'2010']
    return (s - ref.mean()) / ref.std()


def r_lag(z, d, L):
    return np.corrcoef(z.reindex(d.index - pd.DateOffset(months=L)).values, d['quantile u'].values)[0, 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='full')
    mode = ap.parse_args().mode
    tab = ROOT / 'results' / mode / 'tables'
    out = Path(__file__).resolve().parent / 'outputs' / mode
    (out / 'figures').mkdir(parents=True, exist_ok=True)
    series = pd.read_csv(sorted(tab.glob('T*_monthly_series.csv'))[0])
    series['t'] = pd.to_datetime(series['month']); series = series.set_index('t')
    assoc = pd.read_csv(sorted(tab.glob('T*_association.csv'))[0])
    hyp = pd.read_csv(sorted(tab.glob('T*_hypothesis_methods.csv'))[0])
    Z = {k: read_index(ROOT / 'data' / 'indices' / v) for k, v in FILES.items()}

    rows = []
    for _, a in assoc.iterrows():
        d = series[series.target == a.target]
        if SEASON[a.case]:
            d = d[d['season'] == SEASON[a.case]]
        end_tr = 2010 if a.target == 'NNEB' else 2009
        end_te = 2025 if a.target == 'NNEB' else 2024
        tr = d[(d['hydrological year'] >= 1981) & (d['hydrological year'] <= end_tr)]
        te = d[(d['hydrological year'] >= 2011) & (d['hydrological year'] <= end_te)]
        L = int(a['L* (months)'])
        rows.append({'target': a.target, 'case': a.case, 'index': a['index'], 'L*': L,
                     'r training': r_lag(Z[a['index']], tr, L), 'r test': r_lag(Z[a['index']], te, L),
                     'training months': len(tr), 'test months': len(te),
                     'association detected (q < 0.05)': bool(a['detected (q < 0.05)'])})
    stab = pd.DataFrame(rows)
    stab.to_csv(out / 'link_stability.csv', index=False, encoding='utf-8-sig')

    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 6.5, 'axes.linewidth': 0.6,
                         'axes.spines.top': False, 'axes.spines.right': False})
    f, a1 = plt.subplots(figsize=(150 / 25.4, 52 / 25.4))
    for n, m in enumerate(METHODS):
        for j, (target, case, index) in enumerate(KEY):
            r = hyp[(hyp['method'] == m) & (hyp.target == target) & (hyp.case == case)
                    & (hyp['index'] == index)].iloc[0]
            xx = j + (n - 1) * 0.26
            a1.bar(xx, r['RPSS over the model without index (%)'], 0.24, color=COLOURS[n],
                   label=m if j == 0 else None, alpha=1.0 if r['verdict'] == 'supported' else 0.35)
            a1.plot([xx, xx], [r['CI95 lower'], r['CI95 upper']], color='k', lw=0.6)
    a1.axhline(0, color='k', lw=0.5)
    a1.set_xticks(np.arange(len(KEY))); a1.set_xticklabels(TICKS, fontsize=6)
    a1.set_ylabel('RPSS over the same\nmodel without index (%)')
    a1.legend(frameon=False, fontsize=6, loc='upper right', ncol=3)
    a1.set_ylim(-16, 19)
    f.tight_layout(pad=0.4)
    for ext in ('png', 'pdf'):
        f.savefig(out / 'figures' / f'fig_summary.{ext}', dpi=600)
    plt.close(f)
    print(stab.round(2).to_string(index=False))
    print('written to', out.relative_to(ROOT))


if __name__ == '__main__':
    main()
