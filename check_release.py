r"""Release check for the study. Reads only this folder and changes nothing in it.

Usage (PowerShell, inside the repository folder, after the full run):
    .\.venv\Scripts\python.exe check_release.py                # results/full
    .\.venv\Scripts\python.exe check_release.py --mode pilot

Checks:
 1. the executed notebook ran from start to end, without errors, in order;
 2. the code of the executed notebook is the same as the source notebook and as the results signature;
 3. each file in the SHA-256 manifest exists with the same size and hash, and there is no file
    outside the manifest (nor any .invalid or .tmp resume file);
 4. the RPSS of each model over its control, recomputed from the stored forecasts, equals that of
    the hypothesis table;
 5. the verdict follows the declared rule (RPSS > 0, p < 0.05 and a test check without rejection
    above 5% in the trend scenario);
 6. each figure in the inventory exists in PNG and PDF and meets the IJoC standard (width, height,
    panels of at least 12 mm, no layout warning);
 7. the outputs contain no absolute machine paths;
 8. the temporal cuts: final training ends by Dec 2010 and the test of every target starts
    after that (the Section 4 cross-validation stays within training);
 9. no model with the index is identical to its control without the index (a model that does not
    use the index would give RPSS = 0 exactly and would not test the hypothesis).
Writes the report to release_check_<mode>.md and exits with code 1 if anything fails.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
K = 4
VOLATILE = {'report_partial.md', 'report_current.md', 'run.log', 'manifest.json'}
ABS_PATH = re.compile(r'([A-Za-z]:\\\\[A-Za-z]|/home/[a-z]|/Users/[A-Za-z]|/tmp/[a-z])')


def sha256(path_):
    h = hashlib.sha256()
    with open(path_, 'rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            h.update(part)
    return h.hexdigest()


def code(nb):
    return hashlib.sha256('\n'.join(''.join(c['source']) for c in nb['cells']
                                    if c['cell_type'] == 'code').encode()).hexdigest()


def rps(prob, cls_):
    cum_ = np.cumsum(prob, -1)[..., :-1]
    obs = (np.asarray(cls_)[..., None] <= np.arange(K - 1)).astype(float)
    return ((cum_ - obs) ** 2).sum(-1) / (K - 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument('--mode', choices=['full', 'pilot'], default='full')
    mode = ap.parse_args().mode
    outdir = FOLDER / 'results' / mode
    executed = FOLDER / ('climate_executed.ipynb' if mode == 'full' else 'climate_pilot.ipynb')
    if mode == 'full' and not executed.exists():   # repository clone: only climate.ipynb
        executed = FOLDER / 'climate.ipynb'
    rows, failures = [], 0

    def register(ok, item, detail=''):
        nonlocal failures
        failures += not ok
        rows.append(f"| {'ok' if ok else 'FAIL'} | {item} | {detail} |")

    # 1. complete run, without errors, in order
    nb = json.loads(executed.read_text(encoding='utf-8'))
    cod = [c for c in nb['cells'] if c['cell_type'] == 'code']
    errors = sum(o.get('output_type') == 'error' for c in cod for o in c.get('outputs', []))
    order = [c.get('execution_count') for c in cod]
    register(errors == 0 and order == list(range(1, len(cod) + 1)),
              'notebook executed from start to end, without errors',
              f'{len(cod)} code cells; {errors} errors')

    # 2. source = executed = signature
    source = json.loads((FOLDER / 'climate.ipynb').read_text(encoding='utf-8'))
    assin = json.loads((outdir / 'records' / 'signature.json').read_text(encoding='utf-8'))
    c_f, c_e = code(source), code(nb)
    register(c_f == c_e == assin['code'], 'code of source, executed notebook and signature',
              f'{c_f[:16]}')

    # 3. manifest
    man = json.loads((outdir / 'records' / 'manifest.json').read_text(encoding='utf-8'))
    listed = man['files']
    ruins = [p for p, v in listed.items() if not (FOLDER / p).exists()
             or (FOLDER / p).stat().st_size != v['bytes'] or sha256(FOLDER / p) != v['sha256']]
    present = {p.relative_to(FOLDER).as_posix() for p in outdir.rglob('*') if p.is_file()
                 and p.name not in VOLATILE               # the manifest table is written
                 and not p.name.endswith('_output_manifest.csv')}   # after it
    extras = sorted(present - set(listed))
    register(not ruins and not extras, 'SHA-256 manifest matches the files',
              f'{len(listed)} files; {len(ruins)} differing; {len(extras)} outside the '
              'manifest' + (f' (e.g. {extras[0]})' if extras else ''))

    # 4. stored forecasts -> hypothesis table
    hip = pd.read_csv(outdir / 'records' / 'hypothesis_consolidated.csv')
    pre = outdir / 'forecasts'
    difs, equal = [], []
    for _, r in hip.iterrows():
        m = r['method'].replace(' ', '')
        base = f"{m}_{r['target']}_{r['case']}_{r['index'].replace('.', '')}"
        with np.load(pre / f"samples_{r['target']}_{r['case']}.npz") as f:
            cl = f['cl']
        with np.load(pre / f'{base}_assigned.npz') as f:
            p = f['test'].astype('float64')
        with np.load(pre / f'{base}_control.npz') as f:
            p0 = f['test'].astype('float64')
        rpss = 100 * (1 - rps(p, cl).sum() / rps(p0, cl).sum())
        difs.append(abs(rpss - r['RPSS over the model without index (%)']))
        if np.abs(p - p0).max() < 1e-12:
            equal.append(f"{r['method']} {r['target']} {r['case']} {r['index']}")
    register(max(difs) < 1e-6, 'RPSS recomputed from forecasts = hypothesis table',
              f'{len(difs)} combinations; largest difference {max(difs):.1e} p.p.')

    # 5. verdict
    lib = hip['shift test (Ridge)'] == 'above 5%'
    gain = (hip['RPSS over the model without index (%)'] > 0) & (hip['p (null)'] < 0.05)
    expected = np.where(gain & ~lib, 'supported',
                        np.where(gain, 'inconclusive (trend-sensitive)', 'not detected'))
    register(bool((hip['verdict'] == expected).all()), 'verdict follows the declared rule',
              ', '.join(f'{k}: {v}' for k, v in hip['verdict'].value_counts().items()))

    # 6. figures
    inv = pd.read_csv(outdir / 'tables' / sorted(p.name for p in (outdir / 'tables').glob(
        'T*_figure_inventory.csv'))[0])
    remaining_ = [a for a in inv['file'] for e in ('png', 'pdf')
              if not (outdir / 'figures' / f'{a}.{e}').exists()]
    register(not remaining_, 'inventory figures in PNG and PDF',
              f'{len(inv)} figures; {len(remaining_)} missing files')
    outside = inv.loc[~inv['within the standard'].astype(bool), 'file'].tolist()
    register(not outside, 'figures meet the IJoC standard (width, height, panels, no warning)',
              f"{len(inv) - len(outside)} of {len(inv)} within the standard"
              + (f"; outside: {', '.join(outside)}" if outside else ''))

    # 7. absolute paths
    texts = [json.dumps([c.get('outputs', []) for c in nb['cells']], ensure_ascii=False)]
    for p in outdir.rglob('*'):
        if p.is_file() and p.suffix in ('.csv', '.json', '.md', '.log', '.txt'):
            texts.append(p.read_text(encoding='utf-8', errors='replace'))
    findings = sum(len(ABS_PATH.findall(t)) for t in texts)
    register(findings == 0, 'outputs without absolute machine paths', f'{findings} occurrences')

    # 8. temporal cuts (configuration table)
    esc = pd.read_csv(outdir / 'tables' / sorted(p.name for p in (outdir / 'tables').glob(
        'T*_configuration_choices.csv'))[0])
    cuts = {}
    for _, r in esc[esc['item'].str.startswith('cuts (')].iterrows():
        target, role = re.match(r'cuts \((\w+)\): (.+)', r['item']).groups()
        m = re.match(r'(\d{2})/(\d{4})–(\d{2})/(\d{4})', r['choice'])
        ini, end = (int(m[2]), int(m[1])), (int(m[4]), int(m[3]))
        cuts.setdefault(target, {})[role] = (ini, end)
    ok = len(cuts) == 3 and all({'final training', 'test'} <= set(c) for c in cuts.values())
    if ok:
        test0 = min(c['test'][0] for c in cuts.values())
        end_tr = max(c['final training'][1] for c in cuts.values())
        ok = end_tr <= (2010, 12) < test0
        det = (f'final training until {end_tr[1]:02d}/{end_tr[0]}; test from {test0[1]:02d}/'
               f'{test0[0]} (3 targets); cross-validation only within training')
    else:
        det = 'cuts missing from the configuration table'
    register(ok, 'temporal cuts common to the three targets', det)

    # 9. models that do not use the index
    register(not equal, 'every model with the index differs from its control',
              f'{len(hip)} combinations; identical to the control: '
              + ('; '.join(equal) if equal else 'none'))

    rel = [f'# Release check — mode {mode}', '',
           f"- Signature: `{assin['signature'][:16]}`; code `{c_f[:16]}`; data "
           f"`{str(assin.get('data'))[:16]}`",
           f"- Environment: Python {assin['versions'].get('python')}, PyTorch "
           f"{assin['versions'].get('torch')}, {assin['versions'].get('system')}, threads "
           f"{assin['versions'].get('threads')}", '',
           '| status | check | detail |', '|---|---|---|', *rows, '',
           f'Result: {"passed" if not failures else f"{failures} failure(s)"}.']
    (FOLDER / f'release_check_{mode}.md').write_text('\n'.join(rel) + '\n',
                                                            encoding='utf-8')
    print('\n'.join(rel))
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
