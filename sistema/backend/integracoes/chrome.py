"""Abre uma página no Chrome deste PC (o do comprador, onde está o Tampermonkey com a ponte do sistema).
Sites que bloqueiam robô (Mercado Livre, OLX) mostram a página normalmente para a pessoa; a ponte lê o que
apareceu e devolve ao sistema. Não clica em nada e não faz consultas extras."""

import os
import shutil
import subprocess
from pathlib import Path


def _exe_chrome() -> str | None:
    achado = shutil.which('chrome') or shutil.which('google-chrome')
    if achado:
        return achado
    for base in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
        pasta = os.environ.get(base)
        if pasta:
            exe = Path(pasta) / 'Google' / 'Chrome' / 'Application' / 'chrome.exe'
            if exe.is_file():
                return str(exe)
    return None


class ChromeDoPc:
    def abrir(self, url: str) -> bool:
        exe = _exe_chrome()
        if not exe:
            return False
        try:
            # abre uma aba no Chrome que já está aberto (mesmo perfil, mesmo Tampermonkey)
            subprocess.Popen([exe, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return False
        return True
