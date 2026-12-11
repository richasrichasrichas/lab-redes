"""Roda cada tests_*.py da raiz como um teste do pytest (um processo por script, com configuração temporária)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = sorted(p.name for p in RAIZ.glob('tests_*.py'))


@pytest.mark.parametrize('script', SCRIPTS)
def test_script(script, tmp_path):
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONIOENCODING='utf-8', XDG_CONFIG_HOME=str(tmp_path / 'cfg'))
    r = subprocess.run([sys.executable, str(RAIZ / script)], cwd=RAIZ, env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, f'{script} falhou\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}'
