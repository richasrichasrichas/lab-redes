"""Classe Lab: junta os módulos de característica."""
from .airspace import AirspaceMixin
from .association import AssociationMixin
from .bluetooth import BluetoothMixin
from .constants import *
from .diagnostics import DiagnosticsMixin
from .engine import EngineMixin
from .events import EventsMixin
from .heatmap import HeatmapMixin
from .levels import LevelsMixin
from .mac import MacMixin
from .microwave import MicrowaveMixin
from .mobility import MobilityMixin
from .model import PlantMixin, blank_plan
from .pdu import PduMixin
from .propagation import PropagationMixin
from .security import SecurityMixin
from .timetravel import TimeTravelMixin
from .traffic import TrafficMixin


class Lab(PlantMixin, LevelsMixin, PropagationMixin, SecurityMixin, HeatmapMixin, AssociationMixin, AirspaceMixin,
          MacMixin, EventsMixin, MobilityMixin, PduMixin, DiagnosticsMixin, TimeTravelMixin, BluetoothMixin, MicrowaveMixin, TrafficMixin, EngineMixin):
    def __init__(self):
        self.M = blank_plan()
        self._dm = {}
        self.S = None
        self.ASSOC, self.DEAUTH = {}, {}
        self.BTPAIR, self.BTAFH = {}, {}
        self.RIDS, self.IDX, self.LP, self.LI, self.SAME, self.SPEC = [], {}, [], [], [], []
        self.CLIENTS, self.APS = [], []
        self.GRIDS, self.MASKS = {}, {}
        self._ob = None
        self._lvm = {niv['id']: niv for niv in self.M['levels']}
        self.DIAG = []
        self.dirty = self.heat_dirty = True
        self.diag_dirty = self.log_dirty = self.pdu_dirty = True
        self.flashes = []
        # controle de tempo
        self.running, self.speed, self.move_screen = True, 500, True
        self.busy_ids = set()  # aparelhos que o usuário está arrastando / desenhando rota
        self.acc, self.slow_flag = 0.0, False
        self.SNAPS, self.snap_idx, self.HEAD = [], None, None
        self.last_snap_ev, self.last_snap_real = -1, 0.0
        self.on_message = None  # callback(texto) opcional
        self.blind = False  # modo Blue Team: esconde as respostas prontas (diagnóstico, rótulo de AP falso)
