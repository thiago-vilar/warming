"""Stability of the lagged links between training and test, and the summary figure of the article.

For each of the 27 combinations of target, case and index, recomputes the Pearson correlation between
the index at the assigned lag L* (notebook table T11) and the rainfall position u, separately in the
training years (hydrological years up to 2010 in NNEB and 2009 in INEB and ENEB) and in the test years
(2011–2025 in NNEB, 2011–2024 in INEB and ENEB). Indices as published by NOAA PSL, standardized by
1981–2010. Descriptive only: the hypothesis test remains that of the notebook.

Writes artigo/saidas/<modo>/estabilidade_ligacoes.csv and the summary figure shown below the abstract,
figuras/fig1_sintese_{en,pt}.{png,pdf}: RPSS over the no-index control (notebook table T57) for the
key combinations.

Usage: python artigo/estabilidade_ligacoes.py [--modo completo|piloto]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
ARQ = {'TSA': 'tsa.data', 'NINO3.4': 'nina34.anom.data', 'AMM': 'amm.data'}
CASO = {'ano hidrológico': None, 'estação chuvosa': 'chuvosa', 'estação seca': 'seca'}


def ler_indice(caminho):
    valores = {}
    for linha in caminho.read_text().splitlines()[1:]:
        p = linha.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:], 1):
                v = float(v)
                valores[pd.Timestamp(int(p[0]), m, 1)] = np.nan if v < -90 else v
    s = pd.Series(valores).sort_index()
    ref = s['1981':'2010']
    return (s - ref.mean()) / ref.std()


def r_lag(z, d, L):
    return np.corrcoef(z.reindex(d.index - pd.DateOffset(months=L)).values, d['quantil u'].values)[0, 1]


# combinations shown in the figure: (target, case, index, lag override or None for L*)
CHAVE = [('NNEB', 'estação seca', 'NINO3.4', None), ('NNEB', 'ano hidrológico', 'NINO3.4', None),
         ('NNEB', 'estação chuvosa', 'TSA', None), ('NNEB', 'estação chuvosa', 'NINO3.4', None),
         ('ENEB', 'estação chuvosa', 'TSA', None)]
ROT = {'en': {'NNEB|estação seca|NINO3.4': 'NNEB\ndry\nNINO3.4 L4', 'NNEB|ano hidrológico|NINO3.4': 'NNEB\nyear\nNINO3.4 L4',
              'NNEB|estação chuvosa|TSA': 'NNEB\nrainy\nTSA L2', 'NNEB|estação chuvosa|NINO3.4': 'NNEB\nrainy\nNINO3.4 L1',
              'ENEB|estação chuvosa|TSA': 'ENEB\nrainy\nTSA L8',
              'a': '(a) Forecast gain from the index (test period)', 'ya': 'RPSS over the same\nmodel without index (%)',
              'b': '(b) Did the link hold in the test period?', 'yb': 'r at L*', 'tr': 'training', 'te': 'test',
              'm': ['Ridge', 'Random Forest', 'Neural network']},
       'pt': {'NNEB|estação seca|NINO3.4': 'NNEB\nseca\nNINO3.4 L4', 'NNEB|ano hidrológico|NINO3.4': 'NNEB\nano\nNINO3.4 L4',
              'NNEB|estação chuvosa|TSA': 'NNEB\nchuvosa\nTSA L2', 'NNEB|estação chuvosa|NINO3.4': 'NNEB\nchuvosa\nNINO3.4 L1',
              'ENEB|estação chuvosa|TSA': 'ENEB\nchuvosa\nTSA L8',
              'a': '(a) Ganho de previsão trazido pelo índice (teste)', 'ya': 'RPSS sobre o mesmo\nmodelo sem índice (%)',
              'b': '(b) A ligação se manteve no teste?', 'yb': 'r em L*', 'tr': 'treino', 'te': 'teste',
              'm': ['Ridge', 'Random Forest', 'Rede neural']}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modo', default='completo')
    modo = ap.parse_args().modo
    tab = RAIZ / 'resultados' / modo / 'tabelas'
    saida = Path(__file__).resolve().parent / 'saidas' / modo
    (saida / 'figuras').mkdir(parents=True, exist_ok=True)
    serie = pd.read_csv(sorted(tab.glob('T*_serie_mensal.csv'))[0])
    serie['t'] = pd.to_datetime(serie['mês']); serie = serie.set_index('t')
    assoc = pd.read_csv(sorted(tab.glob('T*_associacao.csv'))[0])
    hip = pd.read_csv(sorted(tab.glob('T*_hipotese_metodos.csv'))[0])
    Z = {k: ler_indice(RAIZ / 'dados' / 'indices' / v) for k, v in ARQ.items()}

    linhas = []
    for _, a in assoc.iterrows():
        d = serie[serie.alvo == a.alvo]
        if CASO[a.caso]: d = d[d['estação'] == CASO[a.caso]]
        fim_tr = 2010 if a.alvo == 'NNEB' else 2009
        fim_te = 2025 if a.alvo == 'NNEB' else 2024
        tr = d[(d['ano hidrológico'] >= 1981) & (d['ano hidrológico'] <= fim_tr)]
        te = d[(d['ano hidrológico'] >= 2011) & (d['ano hidrológico'] <= fim_te)]
        L = int(a['L* (meses)'])
        linhas.append({'alvo': a.alvo, 'caso': a.caso, 'índice': a['índice'], 'L*': L,
                       'r treino': r_lag(Z[a['índice']], tr, L), 'r teste': r_lag(Z[a['índice']], te, L),
                       'meses treino': len(tr), 'meses teste': len(te),
                       'associação detectada (q < 0,05)': bool(a['detectado (q < 0,05)'])})
    est = pd.DataFrame(linhas)
    est.to_csv(saida / 'estabilidade_ligacoes.csv', index=False, encoding='utf-8-sig')

    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 6.5, 'axes.linewidth': 0.6,
                         'axes.spines.top': False, 'axes.spines.right': False})
    cores = ['#1f5fa8', '#e0a030', '#8a4f9e']
    metodos = ['Ridge', 'Random Forest', 'Rede neural']
    for lingua, t in ROT.items():
        f, a1 = plt.subplots(figsize=(150 / 25.4, 52 / 25.4))
        x = np.arange(len(CHAVE))
        for n, m in enumerate(metodos):
            for j, (alvo, caso, ind, _) in enumerate(CHAVE):
                r = hip[(hip['método'] == m) & (hip.alvo == alvo) & (hip.caso == caso) & (hip['índice'] == ind)].iloc[0]
                xx = j + (n - 1) * 0.26
                a1.bar(xx, r['RPSS sobre o modelo sem índice (%)'], 0.24, color=cores[n], label=t['m'][n] if j == 0 else None,
                       alpha=1.0 if r['veredito'] == 'sustentada' else 0.35)
                a1.plot([xx, xx], [r['IC95 inferior'], r['IC95 superior']], color='k', lw=0.6)
        a1.axhline(0, color='k', lw=0.5)
        a1.set_xticks(x); a1.set_xticklabels([t['|'.join(c[:3])] for c in CHAVE], fontsize=6)
        a1.set_ylabel(t['ya'])
        a1.legend(frameon=False, fontsize=6, loc='upper right', ncol=3)
        a1.set_ylim(-16, 19)
        f.tight_layout(pad=0.4)
        for ext in ('png', 'pdf'):
            f.savefig(saida / 'figuras' / f'fig1_sintese_{lingua}.{ext}', dpi=600)
        plt.close(f)
    print(est.round(2).to_string(index=False))
    print('written to', saida.relative_to(RAIZ))


if __name__ == '__main__':
    main()
