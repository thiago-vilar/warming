"""Full pipeline of the study, end to end, in the repository folder:

 1. checks that PyTorch finds the GPU (CUDA); without a GPU, it stops here;
 2. registers the 'warming' kernel for the .venv Python;
 3. pilot (quick code check, a few minutes);
 4. pilot check;
 5. full study (networks and Random Forest on the GPU; every hour the terminal shows the expected
    completion of each section); at the end, climate.ipynb stores the outputs;
 6. release check (10 checks, including the figures and the temporal cuts);
 7. the article scripts in article/ (article/README.md), which only read the results.

With --skip-pilot, steps 3 and 4 are skipped.

Stops at the first step with an error. While running, it asks Windows not to sleep
(SetThreadExecutionState) and runs at low priority, leaving 2 cores free, without changing
any permanent setting.

Usage: run_all.bat (double click) or, in PowerShell, inside the folder:
    .\\.venv\\Scripts\\python.exe run_all.py [--skip-pilot]
"""
import argparse
import ctypes
import subprocess
import sys
from datetime import datetime
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
PY = str(FOLDER / '.venv' / 'Scripts' / 'python.exe')
STAGES = [
    ('Checking the GPU (PyTorch with CUDA)',
     [PY, '-c', "import torch, sys; ok = torch.cuda.is_available(); "
                "print('GPU:', torch.cuda.get_device_name(0) if ok else 'none', '| PyTorch', "
                "torch.__version__); sys.exit(0 if ok else 1)"]),
    ('Registering the warming kernel', [PY, '-m', 'ipykernel', 'install', '--user', '--name',
                                       'warming', '--display-name', 'Python (warming)']),
    ('Pilot (quick code check)', [PY, 'run_climate.py', '--mode', 'pilot']),
    ('Pilot check', [PY, 'check_release.py', '--mode', 'pilot']),
    ('Full study (networks and Random Forest on the GPU)', [PY, 'run_climate.py']),
    ('Release check', [PY, 'check_release.py']),
] + [(f'Article script {name}', [PY, str(Path('article') / name)])
     for name in ('rpss_climatology.py', 'tsa_eneb.py', 'graphical_abstract.py', 'link_stability.py',
                  'figure_targets_cycle.py', 'index_relations.py')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--skip-pilot', action='store_true',
                    help='go straight to the full study (the pilot was already checked)')
    stages = [s for s in STAGES if not (ap.parse_args().skip_pilot and s[0].startswith('Pilot'))]
    if sys.platform == 'win32':
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # do not sleep
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    log = FOLDER / 'run_all.log'
    for k, (name, cmd) in enumerate(stages, 1):
        row_ = f'[{datetime.now():%d/%m %H:%M}] [{k}/{len(stages)}] {name}'
        print('\n' + row_, flush=True)
        with open(log, 'a', encoding='utf-8') as f:
            f.write(row_ + '\n')
        r = subprocess.run(cmd, cwd=FOLDER)
        if r.returncode != 0:
            msg = f'[{datetime.now():%d/%m %H:%M}] stopped with an error at step {k} (code {r.returncode})'
            print('\n' + msg, flush=True)
            with open(log, 'a', encoding='utf-8') as f:
                f.write(msg + '\n')
            return r.returncode
    end = (f'[{datetime.now():%d/%m %H:%M}] all done; report: '
           'release_check_full.md')
    print('\n' + end, flush=True)
    with open(log, 'a', encoding='utf-8') as f:
        f.write(end + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
