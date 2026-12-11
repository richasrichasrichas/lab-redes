"""Benchmark do motor: mediana de N execuções por cenário, em tempo de CPU (menos ruído que o relógio)."""
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from labredes import SCEN, Lab

PASSOS, RODADAS = 100_000, int(sys.argv[1]) if len(sys.argv) > 1 else 5
for k in ('dois', 'muitos', 'casa', 'rede', 'bt', 'movel'):
    ts = []
    for _ in range(RODADAS):
        random.seed(7)
        L = Lab(); L.load(SCEN[k][2])
        t0 = time.process_time()
        for _ in range(PASSOS):
            L.step()
        ts.append(time.process_time() - t0)
    print(f'{k:8s} {PASSOS / statistics.median(ts) / 1000:7.0f} kµs/s  (mediana de {RODADAS}, min {PASSOS / max(ts) / 1000:.0f} max {PASSOS / min(ts) / 1000:.0f})')
