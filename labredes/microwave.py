"""Micro-ondas: interferência pulsada de 60 Hz que não escuta o canal."""
import copy
import math
import random
import time

from .constants import *
from .util import *
from .model import *
from .propagation import seg_x, dist_seg, ov, same_ch, ch_name


class MicrowaveMixin:
    """Magnétron ligado em metade de cada ciclo."""

    def noise_step(self, d):
        t = self.S.t
        s = self.st(d.id)
        if d.on and not s.txing and (t // MW_HALF) % 2 == 0:
            self.start_tx(d.id, 'NOISE', t1=(t // MW_HALF + 1) * MW_HALF)
