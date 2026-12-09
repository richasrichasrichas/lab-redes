"""Execução de comandos do sistema sem abrir janela de console e com saída previsível."""
import os
import shutil
import subprocess
import sys
import threading

IS_WIN = sys.platform == 'win32'
NO_WINDOW = 0x08000000 if IS_WIN else 0
which = shutil.which


def _env():
    e = dict(os.environ)
    e.update(LC_ALL='C', LANG='C')  # saída em inglês nas ferramentas Linux
    return e


def _decode(b, encoding=None):
    if encoding:
        return b.decode(encoding, errors='replace')
    if IS_WIN:
        try:
            return b.decode('oem', errors='replace')
        except LookupError:
            pass
    return b.decode('utf-8', errors='replace')


def run(cmd, timeout=10, encoding=None):
    """Devolve (código, texto). Código -1 se o comando não existe ou estourou o tempo."""
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=_env(), creationflags=NO_WINDOW)
        return p.returncode, _decode(p.stdout, encoding)
    except (OSError, subprocess.TimeoutExpired):
        return -1, ''


def stream(cmd, timeout=60, cancel=None):
    """Gera as linhas da saída à medida que saem. Encerra o processo se estourar o tempo ou for cancelado."""
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=_env(), creationflags=NO_WINDOW)
    except OSError:
        return
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    try:
        for raw in iter(p.stdout.readline, b''):
            if cancel is not None and cancel.is_set():
                p.kill()
                break
            yield _decode(raw).rstrip('\r\n')
    finally:
        timer.cancel()
        try:
            p.kill()
        except OSError:
            pass
        p.wait()
