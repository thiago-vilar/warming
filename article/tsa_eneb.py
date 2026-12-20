"""TSA and ENEB rainfall: lag profiles in training and test, running-window correlations and figure.

Diagnostic for the discussion of why TSA, whose training correlation with ENEB rainy-season rainfall
peaked eight months ahead, gave no forecast gain in 2011–2024. It refits nothing: it reads the
monthly regional series written by the notebook (table T06) and the index files the notebook
downloaded into `data/indices/`, and the state boundaries in `data/ibge/BR_UF_2022.zip`.

- Indices: as published by NOAA PSL, standardized by their 1981–2010 mean and standard deviation.
- Response: the ENEB rainfall position u (1981–2010 reference) saved by the notebook.
- Training: hydrological years 1981–2009; test: 2011–2024 (ENEB hydrological year, March–February).
- Running windows: 15 hydrological years, one-year steps; the year shown is the central one.

Writes to `article/outputs/<mode>/`: tsa_eneb_profile.csv (r by case and lag, training and test),
tsa_eneb_running.csv (running r for TSA at L1, L2 and L8 and NINO3.4 at L1, rainy season),
tsa_eneb_annual.csv (rainy-season mean u and TSA at L1 and L8 by hydrological year),
tsa_eneb_partial.csv (correlations among predictors and u in the training rainy season) and
figures/fig6_tsa_eneb.{png,pdf}.

Usage: python article/tsa_eneb.py [--mode full|pilot]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
FILES = {'TSA': 'tsa.data', 'NINO3.4': 'nina34.anom.data', 'AMM': 'amm.data'}
NE = {'MA', 'PI', 'CE', 'RN', 'PB', 'PE', 'AL', 'SE', 'BA'}


def read_index(path):
    """Reads a NOAA PSL monthly table (year followed by 12 values; missing values below −90)."""
    values = {}
    for line in path.read_text().splitlines()[1:]:
        p = line.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:], 1):
                v = float(v)
                values[pd.Timestamp(int(p[0]), m, 1)] = np.nan if v < -90 else v
    return pd.Series(values).sort_index()


def standardize(s):
    ref = s['1981':'2010']
    return (s - ref.mean()) / ref.std()


def correlation(series, Z, case, index, L, year0, year1):
    d = series[(series['hydrological year'] >= year0) & (series['hydrological year'] <= year1)]
    if case != 'year':
        d = d[d['season'] == case]
    x = Z[index].reindex(d.index - pd.DateOffset(months=L)).values
    return np.corrcoef(x, d['quantile u'].values)[0, 1], len(d)


def figure(profile, running, states, dest):
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.linewidth': 0.6,
                         'axes.spines.top': False, 'axes.spines.right': False})
    f = plt.figure(figsize=(174 / 25.4, 62 / 25.4))
    a = f.add_axes([0.065, 0.14, 0.26, 0.76])
    b = f.add_axes([0.41, 0.17, 0.245, 0.71])
    c = f.add_axes([0.73, 0.17, 0.25, 0.71])
    states.plot(ax=a, color=['#c9c9c9' if s in NE else '#eeeeee' for s in states['SIGLA_UF']],
                edgecolor='#7a7a7a', linewidth=0.25)
    a.add_patch(Rectangle((-30, -20), 40, 20, fc='#e0a03033', ec='#b5791a', lw=0.9, hatch='////'))
    a.text(-10, -10, 'TSA index box\n(0–20°S, 30°W–10°E)', ha='center', va='center', fontsize=6.3,
           color='#5c3d0a', bbox=dict(fc='white', ec='none', alpha=0.8, pad=1))
    a.add_patch(Rectangle((-39, -16), 4, 11, fc='#1f5fa8', ec='none', alpha=0.85))
    a.annotate('ENEB\n(35–39°W)', xy=(-35, -12), xytext=(-25, -25), fontsize=6.3, color='#1f5fa8',
               arrowprops=dict(arrowstyle='->', color='#1f5fa8', lw=0.7))
    a.text(4, 3.5, 'Gulf of\nGuinea', fontsize=5.8, color='#555', ha='center')
    a.set_xlim(-52, 14); a.set_ylim(-30, 8); a.set_aspect('equal')
    a.set_xticks([-45, -30, -15, 0]); a.set_xticklabels(['45°W', '30°W', '15°W', '0°'])
    a.set_yticks([-20, -10, 0]); a.set_yticklabels(['20°S', '10°S', '0°'])
    a.set_xlabel(''); a.set_ylabel('')
    a.axhline(0, color='#999', lw=0.4, ls=':')
    a.set_title('(a) TSA box and the ENEB', loc='left', fontsize=6.9, fontweight='bold')
    w = profile[profile.case == 'rainy']
    b.plot(w.L, w.r_training, '-o', color='#1f5fa8', ms=3, lw=1.1, label='training 1981–2009')
    b.plot(w.L, w.r_test, '-s', color='#e0a030', ms=3, lw=1.1, label='test 2011–2024')
    for L in (1, 2, 8):
        b.axvline(L, color='#999', lw=0.4, ls=':')
    b.axhline(0, color='k', lw=0.4); b.set_xlim(-0.3, 12.3); b.set_xticks(range(0, 13, 2)); b.set_ylim(-0.05, 0.5)
    b.set_xlabel('lag L (months)'); b.set_ylabel('r (TSA at t−L, rainfall quantile u)')
    b.legend(frameon=False, fontsize=6, loc='upper left')
    b.set_title('(b) ENEB, Mar–Jul rainfall', loc='left', fontsize=6.9, fontweight='bold')
    c.axvspan(2004, 2017.5, color='#dddddd', alpha=0.6, lw=0)
    c.text(2010.7, -0.52, 'windows with\ntest years', fontsize=5.6, ha='center', color='#555')
    c.plot(running.centre, running.L1, color='#1f5fa8', lw=1.2, label='TSA, L1')
    c.plot(running.centre, running.L8, color='#e0a030', lw=1.2, ls='--', label='TSA, L8')
    c.plot(running.centre, running.NINO_L1, color='#8a4f9e', lw=1.0, ls=':', label='NINO3.4, L1')
    c.axhline(0, color='k', lw=0.4); c.set_ylim(-0.6, 0.65); c.set_xlabel('central year of window'); c.set_ylabel('r')
    c.legend(frameon=False, fontsize=6, loc='upper right')
    c.set_title('(c) r in 15-year windows', loc='left', fontsize=6.9, fontweight='bold')
    for ext in ('png', 'pdf'):
        f.savefig(dest / f'fig6_tsa_eneb.{ext}', dpi=600)
    plt.close(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='full')
    mode = ap.parse_args().mode
    out = Path(__file__).resolve().parent / 'outputs' / mode
    (out / 'figures').mkdir(parents=True, exist_ok=True)
    tables = ROOT / 'results' / mode / 'tables'
    series = pd.read_csv(sorted(tables.glob('T*_monthly_series.csv'))[0])
    series['t'] = pd.to_datetime(series['month'])
    series = series[series.target == 'ENEB'].set_index('t')
    Z = {k: standardize(read_index(ROOT / 'data' / 'indices' / v)) for k, v in FILES.items()}

    profile = []
    for case in ('rainy', 'year', 'dry'):
        for L in range(13):
            r1, n1 = correlation(series, Z, case, 'TSA', L, 1981, 2009)
            r2, n2 = correlation(series, Z, case, 'TSA', L, 2011, 2024)
            profile.append((case, L, r1, r2, n1, n2))
    profile = pd.DataFrame(profile, columns=['case', 'L', 'r_training', 'r_test', 'n1', 'n2'])
    profile.to_csv(out / 'tsa_eneb_profile.csv', index=False)

    running = [[a + 7] + [correlation(series, Z, 'rainy', 'TSA', L, a, a + 14)[0] for L in (1, 2, 8)]
               + [correlation(series, Z, 'rainy', 'NINO3.4', 1, a, a + 14)[0]] for a in range(1981, 2011)]
    running = pd.DataFrame(running, columns=['centre', 'L1', 'L2', 'L8', 'NINO_L1'])
    running.to_csv(out / 'tsa_eneb_running.csv', index=False)

    rainy = series[series['season'] == 'rainy'].copy()
    for L in (1, 8):
        rainy[f'TSA_L{L}'] = Z['TSA'].reindex(rainy.index - pd.DateOffset(months=L)).values
    rainy.groupby('hydrological year')[['quantile u', 'TSA_L1', 'TSA_L8']].mean().to_csv(out / 'tsa_eneb_annual.csv')

    training = rainy[rainy['hydrological year'] <= 2009]
    pred = pd.DataFrame({name: Z[i].reindex(training.index - pd.DateOffset(months=L)).values
                         for name, (i, L) in {'TSA_L8': ('TSA', 8), 'TSA_L1': ('TSA', 1),
                                              'NINO34_L1': ('NINO3.4', 1)}.items()})
    pred['u'] = training['quantile u'].values
    pred.corr().to_csv(out / 'tsa_eneb_partial.csv')

    means = {'training 1981–2010': Z['TSA']['1981':'2010'].mean(), 'test 2011–2025': Z['TSA']['2011':'2025'].mean()}
    print('TSA mean (SD units):', {k: round(v, 2) for k, v in means.items()})

    import geopandas as gpd
    states = gpd.read_file(f"zip://{ROOT / 'data' / 'ibge' / 'BR_UF_2022.zip'}")
    figure(profile, running, states, out / 'figures')
    print('written to', out.relative_to(ROOT))


if __name__ == '__main__':
    main()
