r"""Runs the study notebook in this folder and shows in the terminal, every hour, a table with the
status of each section (Acquisition, Sections 1 to 10 and Closing) and the expected day and time
of completion of each one and of the whole run.

Usage (PowerShell, inside the repository folder, without activating the environment):
    .\.venv\Scripts\python.exe rodar_climate.py --modo piloto   # quick check
    .\.venv\Scripts\python.exe rodar_climate.py                 # full run

The runner only runs with the .venv Python of this folder and with the 'climate4' kernel registered
for that same Python (see README); if either does not match, it stops before starting.

At the end of the full run, climate.ipynb receives the outputs (it is the copy of climate_executado.ipynb),
so that the main notebook shows the results in its own body.

The run can be interrupted (Ctrl+C) and resumed with the same command: units already saved in
resultados/<modo>/ that pass the content check are not redone. Fixed seeds: the same folder, the same code and the same
library versions give the same numbers. The data are downloaded by the notebook itself from the
original sources into dados/ in this folder; nothing is read from other folders.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
NOTEBOOK = PASTA / 'climate.ipynb'
INTERVALO_VERIFICACAO = 30          # seconds between readings of the report saved by the notebook
MARCA_1H = 'relatório a cada 1 h'   # reason string with which the notebook writes the hourly report
KERNEL = 'climate4'                # kernel registered for the .venv Python of this folder


def agora():
    return datetime.now().strftime('%d/%m/%Y %H:%M')


def tabela_terminal(texto):
    """Converts the Markdown report saved by the notebook into plain text for the terminal."""
    linhas = []
    for linha in texto.splitlines():
        if linha.startswith('|---'):
            continue
        if linha.startswith('|'):
            celulas = [c.strip() for c in linha.strip('|').split('|')]
            linhas.append(f'  {celulas[0]:<11} {celulas[1]:<12} {celulas[2]:>14}  '
                          f'{celulas[3]:>10}  {celulas[4]:>22}  {celulas[5]:>11}')
        elif linha.startswith('### '):
            linhas.append(linha[4:])
        elif linha.strip():
            linhas.append(linha.replace('`', ''))
    return '\n'.join(linhas)


def conferir_ambiente():
    """Stops if the runner is not on the .venv Python of this folder or if the
    'climate4' kernel does not point to that same Python."""
    venv = (PASTA / '.venv').resolve()
    if Path(sys.prefix).resolve() != venv:
        sys.exit(f'Use the Python of this folder\'s environment:\n  .\\.venv\\Scripts\\python.exe '
                 f'rodar_climate.py\n(current Python: {sys.executable})')
    try:
        from jupyter_client.kernelspec import KernelSpecManager, NoSuchKernel
        spec = KernelSpecManager().get_kernel_spec(KERNEL)
    except NoSuchKernel:
        sys.exit(f"Kernel '{KERNEL}' not registered. Register it with:\n"
                 '  .\\.venv\\Scripts\\python.exe -m ipykernel install --user '
                 f'--name {KERNEL} --display-name "Python (climate4)"')
    exe = Path(spec.argv[0])
    mesmo = os.path.normcase(os.path.abspath(exe)) == os.path.normcase(os.path.abspath(
        sys.executable))                    # without following links: the environment's own path
    if not exe.is_absolute() or not mesmo:
        sys.exit(f"The '{KERNEL}' kernel points to {spec.argv[0]}, not to {sys.executable}. "
                 'Register it again with the README command.')
    print(f'  Python: {sys.executable}\n  Kernel: {KERNEL} -> {exe}', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument('--modo', choices=['completo', 'piloto'], default='completo')
    args = ap.parse_args()
    if not NOTEBOOK.exists():
        sys.exit('climate.ipynb is not in this folder.')
    conferir_ambiente()
    registros = PASTA / 'resultados' / args.modo / 'registros'
    atual = registros / 'relatorio_atual.md'
    log_nb = PASTA / f'nbconvert_{args.modo}.log'
    saida = 'climate_executado.ipynb' if args.modo == 'completo' else 'climate_piloto.ipynb'
    env = dict(os.environ, CLIMATE_MODO=args.modo, PYTHONIOENCODING='utf-8')
    env.setdefault('CLIMATE_EXIGIR_GPU', '1')      # without a CUDA GPU, stops before starting
    if sys.platform == 'win32':
        import ctypes
        # Windows does not sleep while running; low priority for this process and its children
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    cmd = [sys.executable, '-m', 'nbconvert', '--to', 'notebook', '--execute', NOTEBOOK.name,
           '--output', saida, '--ExecutePreprocessor.timeout=-1',
           f'--ExecutePreprocessor.kernel_name={KERNEL}']
    print(f'[{agora()}] Start · mode {args.modo} · folder {PASTA}', flush=True)
    print(f'  Jupyter messages: {log_nb.name}. Full report: '
          f'resultados/{args.modo}/registros/relatorio_parcial.md', flush=True)
    print('  The progress table, with the expected day and time of completion of each section, appears '
          'here every hour (and once first at the end of Acquisition).', flush=True)
    with open(log_nb, 'a', encoding='utf-8') as f:
        proc = subprocess.Popen(cmd, cwd=PASTA, env=env, stdout=f, stderr=subprocess.STDOUT,
                                creationflags=(0x4000 if sys.platform == 'win32' else 0))
    ultimo, primeiro = None, True
    try:
        while proc.poll() is None:
            time.sleep(INTERVALO_VERIFICACAO)
            if not atual.exists():
                continue
            texto = atual.read_text(encoding='utf-8')
            if texto == ultimo:
                continue
            if MARCA_1H in texto or primeiro:
                print('\n' + tabela_terminal(texto), flush=True)
                primeiro = False
            ultimo = texto
    except KeyboardInterrupt:
        print(f'\n[{agora()}] Interrupted. Run the same command to resume.', flush=True)
        proc.terminate()
        proc.wait()
        return
    if atual.exists():
        print('\n' + tabela_terminal(atual.read_text(encoding='utf-8')), flush=True)
    if proc.returncode == 0:
        if args.modo == 'completo':
            # the main notebook now stores in its body the outputs of the full run
            # (tables, figures and summaries); code and text are the same
            shutil.copyfile(PASTA / saida, NOTEBOOK)
        print(f'\n[{agora()}] Run completed: {saida} and resultados/{args.modo}/.'
              + (' climate.ipynb updated with the outputs.' if args.modo == 'completo' else ''),
              flush=True)
    else:
        print(f'\n[{agora()}] The run stopped with an error (code {proc.returncode}). Last lines '
              f'of {log_nb.name}:', flush=True)
        linhas = log_nb.read_text(encoding='utf-8', errors='replace').splitlines()
        print('\n'.join(linhas[-25:]), flush=True)
        print('Fix the cause and run the same command to resume.', flush=True)
    sys.exit(proc.returncode)


if __name__ == '__main__':
    main()
