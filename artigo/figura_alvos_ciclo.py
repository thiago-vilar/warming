"""Figure 2 of the article: map of the three targets and their annual rainfall cycle, side by side.

Combines the notebook map of the targets (figure F01) with the annual cycle drawn from the notebook
calendar table (T03): monthly 1991–2020 normal as bars, coloured by the rainy or dry season assigned by
the notebook, the annual mean as a dotted line and the cumulative anomaly Q of the reference cycle as a
line on the right axis. Writes artigo/saidas/<modo>/figuras/fig2_alvos_ciclo_{en,pt}.{png,pdf}.

Usage: python artigo/figura_alvos_ciclo.py [--modo completo|piloto]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.image import imread

RAIZ = Path(__file__).resolve().parents[1]
MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
ROT = {'en': dict(m='JFMAMJJASOND', y='normal (mm month$^{-1}$)', q='cumulative Q (mm)', wet='rainy season',
                  dry='dry season', mean='annual mean', qq='cumulative Q', a='(a) Targets'),
       'pt': dict(m='JFMAMJJASOND', y='normal (mm mês$^{-1}$)', q='Q acumulada (mm)', wet='estação chuvosa',
                  dry='estação seca', mean='média anual', qq='Q acumulada', a='(a) Alvos')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modo', default='completo')
    modo = ap.parse_args().modo
    res = RAIZ / 'resultados' / modo
    cal = pd.read_csv(sorted((res / 'tabelas').glob('T*_calendario.csv'))[0])
    mapa = imread(res / 'figuras' / 'F01_mapa_alvos.png')
    destino = Path(__file__).resolve().parent / 'saidas' / modo / 'figuras'
    destino.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 6.5, 'axes.linewidth': 0.6,
                         'axes.spines.top': False})
    for lingua, t in ROT.items():
        f = plt.figure(figsize=(174 / 25.4, 98 / 25.4))
        am = f.add_axes([0.0, 0.0, 0.47, 0.93]); am.imshow(mapa); am.axis('off')
        am.set_title(t['a'], loc='left', fontsize=7, fontweight='bold')
        for k, alvo in enumerate(['NNEB', 'INEB', 'ENEB']):
            g = cal[cal.alvo == alvo].set_index('mês').loc[MESES]
            ax = f.add_axes([0.56, 0.645 - k * 0.29, 0.36, 0.215])
            cores = ['#1f5fa8' if e == 'chuvosa' else '#e0a030' for e in g['estação']]
            ax.bar(np.arange(12), g['normal 1991–2020 (mm)'], color=cores, width=0.8)
            ax.axhline(g['normal 1991–2020 (mm)'].mean(), color='k', lw=0.6, ls=':')
            ax.set_xticks(np.arange(12)); ax.set_xticklabels(list(t['m']) if k == 2 else [''] * 12)
            ax.set_ylabel(t['y'], fontsize=5.8); ax.set_xlim(-0.6, 11.6)
            ax.set_title(f"({'bcd'[k]}) {alvo}", loc='left', fontsize=7, fontweight='bold')
            ax2 = ax.twinx(); ax2.plot(np.arange(12), g['anomalia acumulada Q (mm)'], color='#8a4f9e', lw=1.1)
            ax2.set_ylabel(t['q'], fontsize=5.8); ax2.spines['top'].set_visible(False)
            if k == 0:
                from matplotlib.patches import Patch
                from matplotlib.lines import Line2D
                ax.legend(handles=[Patch(color='#1f5fa8', label=t['wet']), Patch(color='#e0a030', label=t['dry']),
                                   Line2D([], [], color='k', ls=':', lw=0.6, label=t['mean']),
                                   Line2D([], [], color='#8a4f9e', lw=1.1, label=t['qq'])],
                          frameon=False, fontsize=5.6, ncol=2, loc='lower left', bbox_to_anchor=(-0.02, 1.16))
        for ext in ('png', 'pdf'):
            f.savefig(destino / f'fig2_alvos_ciclo_{lingua}.{ext}', dpi=600)
        plt.close(f)
    print('written to', destino.relative_to(RAIZ))


if __name__ == '__main__':
    main()
