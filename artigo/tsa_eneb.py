"""TSA and ENEB rainfall: lag profiles in training and test, running-window correlations and Figure 6.

Diagnostic for the discussion of why TSA, whose training correlation with ENEB rainy-season rainfall
peaked eight months ahead, gave no forecast gain in 2011–2024. It refits nothing: it reads the
monthly regional series written by the notebook (table T06) and the index files the notebook
downloaded into `dados/indices/`, and the state boundaries in `dados/ibge/BR_UF_2022.zip`.

- Indices: as published by NOAA PSL, standardized by their 1981–2010 mean and standard deviation.
- Response: the ENEB rainfall position u (1981–2010 reference) saved by the notebook.
- Training: hydrological years 1981–2009; test: 2011–2024 (ENEB hydrological year, March–February).
- Running windows: 15 hydrological years, one-year steps; the year shown is the central one.

Writes to `artigo/saidas/<modo>/`: tsa_eneb_perfil.csv (r by case and lag, training and test),
tsa_eneb_movel.csv (running r for TSA at L1, L2 and L8 and NINO3.4 at L1, rainy season),
tsa_eneb_anual.csv (rainy-season mean u and TSA at L1 and L8 by hydrological year),
tsa_eneb_parcial.csv (correlations among predictors and u in the training rainy season) and
figuras/fig6_tsa_eneb_{en,pt}.{png,pdf}.

Usage: python artigo/tsa_eneb.py [--modo completo|piloto]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

RAIZ = Path(__file__).resolve().parents[1]
ARQ = {'TSA': 'tsa.data', 'NINO3.4': 'nina34.anom.data', 'AMM': 'amm.data'}
NE = {'MA', 'PI', 'CE', 'RN', 'PB', 'PE', 'AL', 'SE', 'BA'}


def ler_indice(caminho):
    """Reads a NOAA PSL monthly table (year followed by 12 values; missing values below −90)."""
    valores = {}
    for linha in caminho.read_text().splitlines()[1:]:
        p = linha.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:], 1):
                v = float(v)
                valores[pd.Timestamp(int(p[0]), m, 1)] = np.nan if v < -90 else v
    return pd.Series(valores).sort_index()


def padronizar(s):
    ref = s['1981':'2010']
    return (s - ref.mean()) / ref.std()


def correlacao(serie, Z, caso, indice, L, ano0, ano1):
    d = serie[(serie['ano hidrológico'] >= ano0) & (serie['ano hidrológico'] <= ano1)]
    if caso != 'ano':
        d = d[d['estação'] == caso]
    x = Z[indice].reindex(d.index - pd.DateOffset(months=L)).values
    return np.corrcoef(x, d['quantil u'].values)[0, 1], len(d)


TEXTO = {
    'en': dict(a='TSA box and the ENEB', box='TSA index box\n(0–20°S, 30°W–10°E)', eneb='ENEB\n(35–39°W)',
               gg='Gulf of\nGuinea', b='ENEB, Mar–Jul rainfall', bx='lag L (months)',
               by='r (TSA at t−L, rainfall quantile u)', tr='training 1981–2009', te='test 2011–2024',
               c='r in 15-year windows', cx='central year of window', l1='TSA, L1', l8='TSA, L8',
               n1='NINO3.4, L1', sh='windows with\ntest years'),
    'pt': dict(a='Caixa TSA e o ENEB', box='caixa do índice TSA\n(0–20°S, 30°W–10°E)', eneb='ENEB\n(35–39°W)',
               gg='Golfo da\nGuiné', b='ENEB, chuva de mar–jul', bx='defasagem L (meses)',
               by='r (TSA em t−L, quantil u da chuva)', tr='treino 1981–2009', te='teste 2011–2024',
               c='r em janelas de 15 anos', cx='ano central da janela', l1='TSA, L1', l8='TSA, L8',
               n1='NINO3.4, L1', sh='janelas com\nanos do teste'),
}


def figura(perfil, movel, ufs, lingua, destino):
    t = TEXTO[lingua]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.linewidth': 0.6,
                         'axes.spines.top': False, 'axes.spines.right': False})
    f = plt.figure(figsize=(174 / 25.4, 62 / 25.4))
    a = f.add_axes([0.065, 0.14, 0.26, 0.76])
    b = f.add_axes([0.41, 0.17, 0.245, 0.71])
    c = f.add_axes([0.73, 0.17, 0.25, 0.71])
    ufs.plot(ax=a, color=['#c9c9c9' if s in NE else '#eeeeee' for s in ufs['SIGLA_UF']],
             edgecolor='#7a7a7a', linewidth=0.25)
    a.add_patch(Rectangle((-30, -20), 40, 20, fc='#e0a03033', ec='#b5791a', lw=0.9, hatch='////'))
    a.text(-10, -10, t['box'], ha='center', va='center', fontsize=6.3, color='#5c3d0a',
           bbox=dict(fc='white', ec='none', alpha=0.8, pad=1))
    a.add_patch(Rectangle((-39, -16), 4, 11, fc='#1f5fa8', ec='none', alpha=0.85))
    a.annotate(t['eneb'], xy=(-35, -12), xytext=(-25, -25), fontsize=6.3, color='#1f5fa8',
               arrowprops=dict(arrowstyle='->', color='#1f5fa8', lw=0.7))
    a.text(4, 3.5, t['gg'], fontsize=5.8, color='#555', ha='center')
    a.set_xlim(-52, 14); a.set_ylim(-30, 8); a.set_aspect('equal')
    a.set_xticks([-45, -30, -15, 0]); a.set_xticklabels(['45°W', '30°W', '15°W', '0°'])
    a.set_yticks([-20, -10, 0]); a.set_yticklabels(['20°S', '10°S', '0°'])
    a.set_xlabel(''); a.set_ylabel('')
    a.axhline(0, color='#999', lw=0.4, ls=':')
    a.set_title('(a) ' + t['a'], loc='left', fontsize=6.9, fontweight='bold')
    w = perfil[perfil.caso == 'chuvosa']
    b.plot(w.L, w.r_treino, '-o', color='#1f5fa8', ms=3, lw=1.1, label=t['tr'])
    b.plot(w.L, w.r_teste, '-s', color='#e0a030', ms=3, lw=1.1, label=t['te'])
    for L in (1, 2, 8):
        b.axvline(L, color='#999', lw=0.4, ls=':')
    b.axhline(0, color='k', lw=0.4); b.set_xlim(-0.3, 12.3); b.set_xticks(range(0, 13, 2)); b.set_ylim(-0.05, 0.5)
    b.set_xlabel(t['bx']); b.set_ylabel(t['by']); b.legend(frameon=False, fontsize=6, loc='upper left')
    b.set_title('(b) ' + t['b'], loc='left', fontsize=6.9, fontweight='bold')
    c.axvspan(2004, 2017.5, color='#dddddd', alpha=0.6, lw=0)
    c.text(2010.7, -0.52, t['sh'], fontsize=5.6, ha='center', color='#555')
    c.plot(movel.centro, movel.L1, color='#1f5fa8', lw=1.2, label=t['l1'])
    c.plot(movel.centro, movel.L8, color='#e0a030', lw=1.2, ls='--', label=t['l8'])
    c.plot(movel.centro, movel.NINO_L1, color='#8a4f9e', lw=1.0, ls=':', label=t['n1'])
    c.axhline(0, color='k', lw=0.4); c.set_ylim(-0.6, 0.65); c.set_xlabel(t['cx']); c.set_ylabel('r')
    c.legend(frameon=False, fontsize=6, loc='upper right')
    c.set_title('(c) ' + t['c'], loc='left', fontsize=6.9, fontweight='bold')
    for ext in ('png', 'pdf'):
        f.savefig(destino / f'fig6_tsa_eneb_{lingua}.{ext}', dpi=600)
    plt.close(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modo', default='completo')
    modo = ap.parse_args().modo
    saida = Path(__file__).resolve().parent / 'saidas' / modo
    (saida / 'figuras').mkdir(parents=True, exist_ok=True)
    tabelas = RAIZ / 'resultados' / modo / 'tabelas'
    serie = pd.read_csv(sorted(tabelas.glob('T*_serie_mensal.csv'))[0])
    serie['t'] = pd.to_datetime(serie['mês'])
    serie = serie[serie.alvo == 'ENEB'].set_index('t')
    Z = {k: padronizar(ler_indice(RAIZ / 'dados' / 'indices' / v)) for k, v in ARQ.items()}

    perfil = []
    for caso in ('chuvosa', 'ano', 'seca'):
        for L in range(13):
            r1, n1 = correlacao(serie, Z, caso, 'TSA', L, 1981, 2009)
            r2, n2 = correlacao(serie, Z, caso, 'TSA', L, 2011, 2024)
            perfil.append((caso, L, r1, r2, n1, n2))
    perfil = pd.DataFrame(perfil, columns=['caso', 'L', 'r_treino', 'r_teste', 'n1', 'n2'])
    perfil.to_csv(saida / 'tsa_eneb_perfil.csv', index=False)

    movel = [[a + 7] + [correlacao(serie, Z, 'chuvosa', 'TSA', L, a, a + 14)[0] for L in (1, 2, 8)]
             + [correlacao(serie, Z, 'chuvosa', 'NINO3.4', 1, a, a + 14)[0]] for a in range(1981, 2011)]
    movel = pd.DataFrame(movel, columns=['centro', 'L1', 'L2', 'L8', 'NINO_L1'])
    movel.to_csv(saida / 'tsa_eneb_movel.csv', index=False)

    chuv = serie[serie['estação'] == 'chuvosa'].copy()
    for L in (1, 8):
        chuv[f'TSA_L{L}'] = Z['TSA'].reindex(chuv.index - pd.DateOffset(months=L)).values
    chuv.groupby('ano hidrológico')[['quantil u', 'TSA_L1', 'TSA_L8']].mean().to_csv(saida / 'tsa_eneb_anual.csv')

    treino = chuv[chuv['ano hidrológico'] <= 2009]
    pred = pd.DataFrame({nome: Z[i].reindex(treino.index - pd.DateOffset(months=L)).values
                         for nome, (i, L) in {'TSA_L8': ('TSA', 8), 'TSA_L1': ('TSA', 1),
                                              'NINO34_L1': ('NINO3.4', 1)}.items()})
    pred['u'] = treino['quantil u'].values
    pred.corr().to_csv(saida / 'tsa_eneb_parcial.csv')

    medias = {'treino 1981–2010': Z['TSA']['1981':'2010'].mean(), 'teste 2011–2025': Z['TSA']['2011':'2025'].mean()}
    print('TSA mean (SD units):', {k: round(v, 2) for k, v in medias.items()})

    import geopandas as gpd
    ufs = gpd.read_file(f"zip://{RAIZ / 'dados' / 'ibge' / 'BR_UF_2022.zip'}")
    for lingua in ('en', 'pt'):
        figura(perfil, movel, ufs, lingua, saida / 'figuras')
    print('written to', saida.relative_to(RAIZ))


if __name__ == '__main__':
    main()
