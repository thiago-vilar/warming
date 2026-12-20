"""Relations among the three indices, used in the discussion of AMM and NINO3.4.

From the index files downloaded by the notebook (data/indices/), as published by NOAA PSL and
standardized by 1981–2010, writes to article/outputs/<mode>/:
- indices_correlation.csv: correlation among NINO3.4, TSA and AMM in 1981–2010 (same month);
- indices_lag_nino_amm.csv: correlation between NINO3.4 at month t − L and AMM at month t, L = 0–12;
- indices_monthly_sd.csv: standard deviation of each index by calendar month in 1981–2010 (original units);
- indices_periods.csv: mean and standard deviation of each standardized index in 2011–2025.
Persistence (3- and 6-month autocorrelation) and trends are in notebook table T07.

Usage: python article/index_relations.py [--mode full|pilot]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FILES = {'NINO3.4': 'nina34.anom.data', 'TSA': 'tsa.data', 'AMM': 'amm.data'}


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='full')
    out = Path(__file__).resolve().parent / 'outputs' / ap.parse_args().mode
    out.mkdir(parents=True, exist_ok=True)
    raw = pd.DataFrame({k: read_index(ROOT / 'data' / 'indices' / v) for k, v in FILES.items()})
    ref = raw['1981':'2010']
    z = (raw - ref.mean()) / ref.std()
    z['1981':'2010'].corr().to_csv(out / 'indices_correlation.csv')
    zr = z['1981':'2010']
    pd.DataFrame({'L': range(13), 'r(NINO3.4 at t−L, AMM at t)': [
        zr['NINO3.4'].shift(L).corr(zr['AMM']) for L in range(13)]}).to_csv(out / 'indices_lag_nino_amm.csv', index=False)
    ref.groupby(ref.index.month).std().rename_axis('month').to_csv(out / 'indices_monthly_sd.csv')
    t = z['2011':'2025']
    pd.DataFrame({'mean 2011–2025 (SD of 1981–2010)': t.mean(), 'standard deviation 2011–2025': t.std()}).to_csv(
        out / 'indices_periods.csv')
    print(z['1981':'2010'].corr().round(2)); print(pd.read_csv(out / 'indices_periods.csv').round(2))
    print('written to', out.relative_to(ROOT))


if __name__ == '__main__':
    main()
