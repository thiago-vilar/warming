"""Relations among the three indices, used in the discussion of AMM and NINO3.4.

From the index files downloaded by the notebook (dados/indices/), as published by NOAA PSL and
standardized by 1981–2010, writes to artigo/saidas/<modo>/:
- indices_correlacao.csv: correlation among NINO3.4, TSA and AMM in 1981–2010 (same month);
- indices_defasagem_nino_amm.csv: correlation between NINO3.4 at month t − L and AMM at month t, L = 0–12;
- indices_desvio_mensal.csv: standard deviation of each index by calendar month in 1981–2010 (original units);
- indices_periodos.csv: mean and standard deviation of each standardized index in 2011–2025.
Persistence (3- and 6-month autocorrelation) and trends are in notebook table T07.

Usage: python artigo/relacoes_indices.py [--modo completo|piloto]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ARQ = {'NINO3.4': 'nina34.anom.data', 'TSA': 'tsa.data', 'AMM': 'amm.data'}


def ler(caminho):
    valores = {}
    for linha in caminho.read_text().splitlines()[1:]:
        p = linha.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:], 1):
                v = float(v)
                valores[pd.Timestamp(int(p[0]), m, 1)] = np.nan if v < -90 else v
    return pd.Series(valores).sort_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modo', default='completo')
    saida = Path(__file__).resolve().parent / 'saidas' / ap.parse_args().modo
    saida.mkdir(parents=True, exist_ok=True)
    bruto = pd.DataFrame({k: ler(RAIZ / 'dados' / 'indices' / v) for k, v in ARQ.items()})
    ref = bruto['1981':'2010']
    z = (bruto - ref.mean()) / ref.std()
    z['1981':'2010'].corr().to_csv(saida / 'indices_correlacao.csv')
    zr = z['1981':'2010']
    pd.DataFrame({'L': range(13), 'r(NINO3.4 em t−L, AMM em t)': [
        zr['NINO3.4'].shift(L).corr(zr['AMM']) for L in range(13)]}).to_csv(saida / 'indices_defasagem_nino_amm.csv', index=False)
    ref.groupby(ref.index.month).std().rename_axis('mês').to_csv(saida / 'indices_desvio_mensal.csv')
    t = z['2011':'2025']
    pd.DataFrame({'média 2011–2025 (dp de 1981–2010)': t.mean(), 'desvio-padrão 2011–2025': t.std()}).to_csv(saida / 'indices_periodos.csv')
    print(z['1981':'2010'].corr().round(2)); print(pd.read_csv(saida / 'indices_periodos.csv').round(2))
    print('written to', saida.relative_to(RAIZ))


if __name__ == '__main__':
    main()
