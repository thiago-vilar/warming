"""Full pipeline of the study, end to end, in the repository folder:

 1. checks that PyTorch finds the GPU (CUDA); without a GPU, it stops here;
 2. registers the 'climate4' kernel for the .venv Python;
 3. pilot (quick code check, a few minutes);
 4. pilot check;
 5. full study (networks and Random Forest on the GPU; every hour the terminal shows the expected
    completion of each section); at the end, climate.ipynb stores the outputs;
 6. release check (10 checks, including the figures and the temporal cuts).

The article scripts in artigo/ read the results and are run separately (artigo/README.md).

Stops at the first step with an error. While running, it asks Windows not to sleep
(SetThreadExecutionState) and runs at low priority, leaving 2 cores free, without changing
any permanent setting.

Usage: executar_tudo.bat (double click) or, in PowerShell, inside the folder:
    .\\.venv\\Scripts\\python.exe executar_tudo.py
"""
import ctypes
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
PY = str(PASTA / '.venv' / 'Scripts' / 'python.exe')
ETAPAS = [
    ('Checking the GPU (PyTorch with CUDA)',
     [PY, '-c', "import torch, sys; ok = torch.cuda.is_available(); "
                "print('GPU:', torch.cuda.get_device_name(0) if ok else 'none', '| PyTorch', "
                "torch.__version__); sys.exit(0 if ok else 1)"]),
    ('Registering the climate4 kernel', [PY, '-m', 'ipykernel', 'install', '--user', '--name',
                                       'climate4', '--display-name', 'Python (climate4)']),
    ('Pilot (quick code check)', [PY, 'rodar_climate.py', '--modo', 'piloto']),
    ('Pilot check', [PY, 'conferir_publicacao.py', '--modo', 'piloto']),
    ('Full study (networks and Random Forest on the GPU)', [PY, 'rodar_climate.py']),
    ('Release check', [PY, 'conferir_publicacao.py']),
]


def main():
    if sys.platform == 'win32':
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # do not sleep
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    log = PASTA / 'executar_tudo.log'
    for k, (nome, cmd) in enumerate(ETAPAS, 1):
        linha = f'[{datetime.now():%d/%m %H:%M}] [{k}/{len(ETAPAS)}] {nome}'
        print('\n' + linha, flush=True)
        with open(log, 'a', encoding='utf-8') as f:
            f.write(linha + '\n')
        r = subprocess.run(cmd, cwd=PASTA)
        if r.returncode != 0:
            msg = f'[{datetime.now():%d/%m %H:%M}] stopped with an error at step {k} (code {r.returncode})'
            print('\n' + msg, flush=True)
            with open(log, 'a', encoding='utf-8') as f:
                f.write(msg + '\n')
            return r.returncode
    fim = (f'[{datetime.now():%d/%m %H:%M}] all done; report: '
           'conferencia_publicacao_completo.md')
    print('\n' + fim, flush=True)
    with open(log, 'a', encoding='utf-8') as f:
        f.write(fim + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
