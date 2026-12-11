"""Testes na rede real do computador (placa, Wi-Fi, latência, DNS, rota, velocidade) e análise."""
from .analyze import analyze, channel_load
from .runner import STEPS, run_all
