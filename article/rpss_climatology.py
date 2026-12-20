"""RPSS of each model over the reference climatology N, with 95% CI, from the forecasts
stored by the published run.

Does not refit models or redo tests: only reads `results/<mode>/forecasts/`. The 95% CI follows
the notebook procedure (Section 9): 2000 joint resamples of circular blocks of 3 test hydrological
years (Politis and Romano, 1992), with numerator and denominator recomputed in each replicate
and a seed derived from root 42 and the task name (SHA-256, with the label in the wording of the
first version of the code, as in the notebook). For comparison, the table also gives the RPSS over
the no-index control, which must match the hypothesis table.

Produces `article/outputs/<mode>/rpss_climatology.csv`, with one row per method, target, case and
index. The hypothesis test (p- and q-values) remains that of the notebook, over the control.

Usage: python article/rpss_climatology.py [--mode full|pilot]
"""
import argparse
import hashlib
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

K, R_EVAL, BLOCK_YEARS, ROOT_SEED = 4, 2000, 3, 42
TARGETS = ['NNEB', 'INEB', 'ENEB']
CASES = {'year': 'hydrological year', 'rainy': 'rainy season', 'dry': 'dry season'}
METHODS = {'Ridge': 'Ridge', 'Random Forest': 'RandomForest', 'Neural network': 'Neuralnetwork'}
INDICES = {'NINO3.4': 'NINO34', 'TSA': 'TSA', 'AMM': 'AMM'}
# seed labels in the wording of the first version of the code (see legacy_label in the notebook)
LEGACY = {'Neural network': 'Rede neural', 'control': 'controle', 'year': 'ano', 'rainy': 'chuvosa',
          'dry': 'seca'}


def seed(name):
    label = ':'.join(LEGACY.get(p, p) for p in name.split(':'))
    return int(hashlib.sha256(f'{ROOT_SEED}:{label}'.encode()).hexdigest()[:8], 16)


def rps(p, cls):
    """Epstein RPS per month, normalized to [0, 1]."""
    obs = np.zeros_like(p)
    obs[np.arange(len(cls)), cls] = 1.0
    return ((np.cumsum(p, 1) - np.cumsum(obs, 1)) ** 2).sum(1) / (K - 1)


def year_blocks(n, name):
    rng = np.random.default_rng(seed(name))
    n_blocks = int(np.ceil(n / BLOCK_YEARS))
    starts = rng.integers(0, n, size=(R_EVAL, n_blocks))
    return ((starts[:, :, None] + np.arange(BLOCK_YEARS)) % n).reshape(R_EVAL, -1)[:, :n]


def rpss_ci(r_mod, r_ref, years, name):
    """100 × (1 − Σ RPS of the model / Σ RPS of the reference), with 95% CI from blocks of years."""
    unique = np.unique(years)
    num = np.array([r_mod[years == a].sum() for a in unique])
    den = np.array([r_ref[years == a].sum() for a in unique])
    idx = year_blocks(len(unique), name)
    est = 100 * (1 - num.sum() / den.sum())
    rep = 100 * (1 - num[idx].sum(1) / den[idx].sum(1))
    return est, np.percentile(rep, 2.5), np.percentile(rep, 97.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='full')
    mode = ap.parse_args().mode
    root = Path(__file__).resolve().parents[1]
    folder = root / 'results' / mode / 'forecasts'
    out = Path(__file__).resolve().parent / 'outputs' / mode
    out.mkdir(parents=True, exist_ok=True)
    load = lambda name: np.load(folder / f'{name}.npz')['test'].astype(float)
    rows = []
    for (method, mcode), target, case, (index, icode) in itertools.product(
            METHODS.items(), TARGETS, CASES, INDICES.items()):
        smp = np.load(folder / f'samples_{target}_{case}.npz')
        cl, years = smp['cl'].astype(int), smp['h']
        r_mod = rps(load(f'{mcode}_{target}_{case}_{icode}_assigned'), cl)
        r_ctl = rps(load(f'{mcode}_{target}_{case}_{icode}_control'), cl)
        r_n = rps(load(f'Climatology_{target}_{case}_-_N'), cl)
        n_est, n_lo, n_hi = rpss_ci(r_mod, r_n, years, f'rpss_N:{method}:{target}:{case}:{index}')
        c_est, c_lo, c_hi = rpss_ci(r_ctl, r_n, years, f'rpss_N:control:{method}:{target}:{case}:{index}')
        rows.append({'method': method, 'target': target, 'case': CASES[case], 'index': index,
                     'test years': len(np.unique(years)), 'test months': len(cl),
                     'RPSS over N (%)': n_est, 'CI95 lower': n_lo, 'CI95 upper': n_hi,
                     'CI95 above zero': bool(n_lo > 0),
                     'RPSS of the control over N (%)': c_est,
                     'RPSS over the control (%)': 100 * (1 - r_mod.sum() / r_ctl.sum())})
    tab = pd.DataFrame(rows)
    tab.to_csv(out / 'rpss_climatology.csv', index=False, encoding='utf-8-sig')
    print(f'{len(tab)} combinations written to', (out / 'rpss_climatology.csv').relative_to(root))


if __name__ == '__main__':
    main()
