"""Liga e desliga o processo leitor de cada leilão (um por leilão, servindo todas as telas).
Roda na mesma máquina da API: serve para o PC e para um servidor só. O número do processo fica num
arquivo, então a API pode reiniciar sem perder o leitor de vista."""

import os
import signal
import subprocess
import sys
from pathlib import Path

from django.conf import settings

PASTA = Path(settings.BASE_DIR) / '.leitores'


def _arquivo(leilao_id: int) -> Path:
    return PASTA / f'{leilao_id}.pid'


def _vivo(pid: int) -> bool:
    if sys.platform == 'win32':
        r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def situacao(leilao_id: int) -> dict:
    arq = _arquivo(leilao_id)
    pid = int(arq.read_text()) if arq.exists() else 0
    ligado = bool(pid) and _vivo(pid)
    log = PASTA / f'{leilao_id}.log'
    ultima = ''
    if log.exists():
        linhas = log.read_text(encoding='utf-8', errors='replace').strip().splitlines()
        ultima = linhas[-1][:200] if linhas else ''
    return {'leilao_id': leilao_id, 'ligado': ligado, 'ultima_linha': ultima}


def ligar(leilao_id: int, video: str = '', desde: str = '0', quando: float | None = None) -> dict:
    if situacao(leilao_id)['ligado']:
        return situacao(leilao_id)
    PASTA.mkdir(exist_ok=True)
    cmd = [sys.executable, '-m', 'leitor', '--leilao', str(leilao_id), '--desde', desde or '0']
    if video:
        cmd += ['--video', video]
    if quando:
        cmd += ['--quando', str(quando)]
    log = open(PASTA / f'{leilao_id}.log', 'w', encoding='utf-8')  # noqa: SIM115 (fica com o processo)
    extra = (
        {'creationflags': subprocess.CREATE_NO_WINDOW}
        if sys.platform == 'win32'
        else {'start_new_session': True}
    )
    p = subprocess.Popen(
        cmd,
        cwd=settings.BASE_DIR,
        stdout=log,
        stderr=subprocess.STDOUT,
        env=os.environ | {'PYTHONIOENCODING': 'utf-8'},
        **extra,
    )
    _arquivo(leilao_id).write_text(str(p.pid))
    return {'leilao_id': leilao_id, 'ligado': True, 'ultima_linha': 'ligando…'}


def desligar(leilao_id: int) -> dict:
    arq = _arquivo(leilao_id)
    if arq.exists():
        pid = int(arq.read_text())
        if _vivo(pid):
            if sys.platform == 'win32':
                subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True)
            else:
                os.kill(pid, signal.SIGTERM)
        arq.unlink(missing_ok=True)
    return situacao(leilao_id)
