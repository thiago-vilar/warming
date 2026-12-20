r"""Runs the study notebook in this folder and shows in the terminal, every hour, a table with the
status of each section (Acquisition, Sections 1 to 10 and Closing) and the expected day and time
of completion of each one and of the whole run.

Usage (PowerShell, inside the repository folder, without activating the environment):
    .\.venv\Scripts\python.exe run_climate.py --mode pilot   # quick check
    .\.venv\Scripts\python.exe run_climate.py                 # full run

The runner only runs with the .venv Python of this folder and with the 'warming' kernel registered
for that same Python (see README); if either does not match, it stops before starting.

At the end of the full run, climate.ipynb receives the outputs (it is the copy of climate_executed.ipynb),
so that the main notebook shows the results in its own body.

The run can be interrupted (Ctrl+C) and resumed with the same command: units already saved in
results/<mode>/ that pass the content check are not redone. Fixed seeds: the same folder, the same code and the same
library versions give the same numbers. The data are downloaded by the notebook itself from the
original sources into data/ in this folder; nothing is read from other folders.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
NOTEBOOK = FOLDER / 'climate.ipynb'
CHECK_INTERVAL = 30          # seconds between readings of the report saved by the notebook
MARK_1H = 'report every 1 h'   # reason string with which the notebook writes the hourly report
KERNEL = 'warming'                # kernel registered for the .venv Python of this folder


def now_():
    return datetime.now().strftime('%d/%m/%Y %H:%M')


def terminal_table(text):
    """Converts the Markdown report saved by the notebook into plain text for the terminal."""
    rows = []
    for row_ in text.splitlines():
        if row_.startswith('|---'):
            continue
        if row_.startswith('|'):
            cells = [c.strip() for c in row_.strip('|').split('|')]
            rows.append(f'  {cells[0]:<11} {cells[1]:<12} {cells[2]:>14}  '
                          f'{cells[3]:>10}  {cells[4]:>22}  {cells[5]:>11}')
        elif row_.startswith('### '):
            rows.append(row_[4:])
        elif row_.strip():
            rows.append(row_.replace('`', ''))
    return '\n'.join(rows)


def check_environment():
    """Stops if the runner is not on the .venv Python of this folder or if the
    'warming' kernel does not point to that same Python."""
    venv = (FOLDER / '.venv').resolve()
    if Path(sys.prefix).resolve() != venv:
        sys.exit(f'Use the Python of this folder\'s environment:\n  .\\.venv\\Scripts\\python.exe '
                 f'run_climate.py\n(current Python: {sys.executable})')
    try:
        from jupyter_client.kernelspec import KernelSpecManager, NoSuchKernel
        spec = KernelSpecManager().get_kernel_spec(KERNEL)
    except NoSuchKernel:
        sys.exit(f"Kernel '{KERNEL}' not registered. Register it with:\n"
                 '  .\\.venv\\Scripts\\python.exe -m ipykernel install --user '
                 f'--name {KERNEL} --display-name "Python (warming)"')
    exe = Path(spec.argv[0])
    same = os.path.normcase(os.path.abspath(exe)) == os.path.normcase(os.path.abspath(
        sys.executable))                    # without following links: the environment's own path
    if not exe.is_absolute() or not same:
        sys.exit(f"The '{KERNEL}' kernel points to {spec.argv[0]}, not to {sys.executable}. "
                 'Register it again with the README command.')
    print(f'  Python: {sys.executable}\n  Kernel: {KERNEL} -> {exe}', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument('--mode', choices=['full', 'pilot'], default='full')
    args = ap.parse_args()
    if not NOTEBOOK.exists():
        sys.exit('climate.ipynb is not in this folder.')
    check_environment()
    records = FOLDER / 'results' / args.mode / 'records'
    current = records / 'report_current.md'
    log_nb = FOLDER / f'nbconvert_{args.mode}.log'
    outdir = 'climate_executed.ipynb' if args.mode == 'full' else 'climate_pilot.ipynb'
    env = dict(os.environ, CLIMATE_MODE=args.mode, PYTHONIOENCODING='utf-8')
    env.setdefault('CLIMATE_REQUIRE_GPU', '1')      # without a CUDA GPU, stops before starting
    if sys.platform == 'win32':
        import ctypes
        # Windows does not sleep while running; low priority for this process and its children
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    cmd = [sys.executable, '-m', 'nbconvert', '--to', 'notebook', '--execute', NOTEBOOK.name,
           '--output', outdir, '--ExecutePreprocessor.timeout=-1',
           f'--ExecutePreprocessor.kernel_name={KERNEL}']
    print(f'[{now_()}] Start · mode {args.mode} · folder {FOLDER}', flush=True)
    print(f'  Jupyter messages: {log_nb.name}. Full report: '
          f'results/{args.mode}/records/report_partial.md', flush=True)
    print('  The progress table, with the expected day and time of completion of each section, appears '
          'here every hour (and once first at the end of Acquisition).', flush=True)
    with open(log_nb, 'a', encoding='utf-8') as f:
        proc = subprocess.Popen(cmd, cwd=FOLDER, env=env, stdout=f, stderr=subprocess.STDOUT,
                                creationflags=(0x4000 if sys.platform == 'win32' else 0))
    last_, first_ = None, True
    try:
        while proc.poll() is None:
            time.sleep(CHECK_INTERVAL)
            if not current.exists():
                continue
            text = current.read_text(encoding='utf-8')
            if text == last_:
                continue
            if MARK_1H in text or first_:
                print('\n' + terminal_table(text), flush=True)
                first_ = False
            last_ = text
    except KeyboardInterrupt:
        print(f'\n[{now_()}] Interrupted. Run the same command to resume.', flush=True)
        proc.terminate()
        proc.wait()
        return
    if current.exists():
        print('\n' + terminal_table(current.read_text(encoding='utf-8')), flush=True)
    if proc.returncode == 0:
        if args.mode == 'full':
            # the main notebook now stores in its body the outputs of the full run
            # (tables, figures and summaries); code and text are the same
            shutil.copyfile(FOLDER / outdir, NOTEBOOK)
        print(f'\n[{now_()}] Run completed: {outdir} and results/{args.mode}/.'
              + (' climate.ipynb updated with the outputs.' if args.mode == 'full' else ''),
              flush=True)
    else:
        print(f'\n[{now_()}] The run stopped with an error (code {proc.returncode}). Last lines '
              f'of {log_nb.name}:', flush=True)
        rows = log_nb.read_text(encoding='utf-8', errors='replace').splitlines()
        print('\n'.join(rows[-25:]), flush=True)
        print('Fix the cause and run the same command to resume.', flush=True)
    sys.exit(proc.returncode)


if __name__ == '__main__':
    main()
