"""Figure of the graphical abstract: RPSS over the no-index control in two contrasting cases.

Reads the hypothesis table written by the notebook (table T57) and draws, for Ridge, Random Forest
and the neural network, the RPSS with its 95% CI for NINO3.4 at L4 in the NNEB dry season and for
TSA at L8 in the ENEB rainy season. Size 50 × 60 mm, legible at the journal's graphical-abstract scale.

Writes artigo/saidas/<modo>/figuras/resumo_grafico_{en,pt}.png.

Usage: python artigo/resumo_grafico.py [--modo completo|piloto]
"""
import argparse
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
METODOS = ['Ridge', 'Random Forest', 'Rede neural']
CORES = ['#1f5fa8', '#e0a030', '#8a4f9e']
CASOS = [('NNEB', 'estação seca', 'NINO3.4'), ('ENEB', 'estação chuvosa', 'TSA')]
TEXTO = {'en': (['Ridge', 'Random Forest', 'Neural network'], 'NNEB\ndry season\nNINO3.4 (L4)',
                'ENEB\nrainy season\nTSA (L8)', 'RPSS over model without index (%)'),
         'pt': (['Ridge', 'Random Forest', 'Rede neural'], 'NNEB\nestação seca\nNINO3.4 (L4)',
                'ENEB\nestação chuvosa\nTSA (L8)', 'RPSS sobre o modelo sem índice (%)')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modo', default='completo')
    modo = ap.parse_args().modo
    tabelas = RAIZ / 'resultados' / modo / 'tabelas'
    hip = pd.read_csv(sorted(tabelas.glob('T*_hipotese_metodos.csv'))[0])
    destino = Path(__file__).resolve().parent / 'saidas' / modo / 'figuras'
    destino.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.linewidth': 0.6})
    for lingua, (rotulos, t1, t2, eixo) in TEXTO.items():
        f, ax = plt.subplots(figsize=(50 / 25.4, 60 / 25.4))
        for j, (alvo, caso, indice) in enumerate(CASOS):
            for n, metodo in enumerate(METODOS):
                r = hip[(hip['método'] == metodo) & (hip.alvo == alvo) & (hip.caso == caso)
                        & (hip['índice'] == indice)].iloc[0]
                x = j + (n - 1) * 0.25
                ax.bar(x, r['RPSS sobre o modelo sem índice (%)'], 0.22, color=CORES[n],
                       label=rotulos[n] if j == 0 else None)
                ax.plot([x, x], [r['IC95 inferior'], r['IC95 superior']], color='k', lw=0.7)
        ax.axhline(0, color='k', lw=0.5)
        ax.set_xticks([0, 1]); ax.set_xticklabels([t1, t2], fontsize=5.6); ax.set_ylabel(eixo, fontsize=6)
        ax.legend(frameon=False, fontsize=5.6, loc='upper right'); ax.set_ylim(-13, 17)
        f.tight_layout(pad=0.3)
        f.savefig(destino / f'resumo_grafico_{lingua}.png', dpi=600)
        plt.close(f)
    print('written to', destino.relative_to(RAIZ))


if __name__ == '__main__':
    main()
