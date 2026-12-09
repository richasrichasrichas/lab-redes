"""Lista de eventos e avisos flutuantes."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class EventsMixin:
    """Registro de eventos."""

    def log_ev(self, **e):
        S = self.S
        S.log.insert(0, e)
        if len(S.log) > 600:
            S.log = [x for i, x in enumerate(S.log) if i < 400 or x['kind'] in KEEP][:800]
        self.log_dirty = True

    def flash(self, x, y, text, col):
        self.flashes.append(dict(x=x, y=y, text=text, col=col, born=time.monotonic()))
        if len(self.flashes) > 40:
            self.flashes.pop(0)

