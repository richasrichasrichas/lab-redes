"""Modo Blue Team: um NPC atacante age numa rede aleatória e o jogador precisa investigar e conter."""
from .attacks import ATTACKS, BY_ID, DIAGNOSES
from .game import LEVEL_NAMES, BlueTeam
from .topology import LEVELS

__all__ = ['ATTACKS', 'BY_ID', 'DIAGNOSES', 'BlueTeam', 'LEVELS', 'LEVEL_NAMES']
