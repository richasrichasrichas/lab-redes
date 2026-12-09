"""Caminho de arquivos empacotados (funciona rodando do código e dentro do executável)."""
import os
import sys


def resource_path(*parts):
    base = getattr(sys, '_MEIPASS', os.path.join(os.path.dirname(__file__), '..'))
    return os.path.normpath(os.path.join(base, *parts))
