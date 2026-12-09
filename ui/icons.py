"""Ícones dos aparelhos, ferramentas e materiais (desenhados, sem imagens)."""
import math

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon, QPainter, QPixmap, QColor

from labredes.constants import MATS
from labredes.levels import OBST
from .canvas2d import Canvas2D
from .theme import C, qc

PI = math.pi


def icon(c, kind, x, y, s, col, ink, card):
    c.save()
    c.translate(x, y)
    c.lineWidth = max(1.4, s * .13)
    c.strokeStyle, c.fillStyle, c.lineJoin, c.lineCap = ink, card, 'round', 'round'
    tint = col or '#0a5cff'

    def fs():
        c.fill()
        c.stroke()

    def rr(a, b, w, h, r):
        c.beginPath()
        c.roundRect(a, b, w, h, r)

    if kind == 'laptop':
        rr(-s * .75, -s * .7, s * 1.5, s * 1.0, s * .12); fs()
        c.fillStyle, c.globalAlpha = tint, .35
        c.fillRect(-s * .58, -s * .54, s * 1.16, s * .68)
        c.globalAlpha = 1
        c.beginPath(); c.moveTo(-s, s * .52); c.lineTo(s, s * .52); c.lineTo(s * .8, s * .3); c.lineTo(-s * .8, s * .3); c.closePath()
        c.fillStyle = card; fs()
    elif kind == 'phone':
        rr(-s * .45, -s * .85, s * .9, s * 1.7, s * .18); fs()
        c.fillStyle, c.globalAlpha = tint, .35
        c.fillRect(-s * .3, -s * .62, s * .6, s * 1.1)
        c.globalAlpha = 1
    elif kind == 'pc':
        rr(-s * .8, -s * .75, s * 1.6, s * 1.1, s * .1); fs()
        c.beginPath(); c.moveTo(0, s * .35); c.lineTo(0, s * .7); c.moveTo(-s * .45, s * .75); c.lineTo(s * .45, s * .75); c.stroke()
    elif kind == 'server':
        rr(-s * .6, -s * .9, s * 1.2, s * 1.8, s * .1); fs()
        c.beginPath()
        for k in (-.4, 0, .4):
            c.moveTo(-s * .35, s * k); c.lineTo(s * .35, s * k)
        c.stroke()
    elif kind == 'ap':
        c.beginPath(); c.ellipse(0, s * .25, s * .95, s * .45, 0, 0, 2 * PI); fs()
        c.strokeStyle = tint
        c.beginPath(); c.arc(0, s * .1, s * .55, -PI * .8, -PI * .2); c.stroke()
        c.beginPath(); c.arc(0, s * .1, s * .95, -PI * .75, -PI * .25); c.stroke()
        c.fillStyle = tint
        c.beginPath(); c.arc(0, s * .25, s * .14, 0, 7); c.fill()
    elif kind == 'wrouter':
        c.beginPath(); c.moveTo(-s * .5, -s * .1); c.lineTo(-s * .7, -s * .9); c.moveTo(s * .5, -s * .1); c.lineTo(s * .7, -s * .9); c.stroke()
        rr(-s, -s * .15, s * 2, s * .8, s * .15); fs()
        c.fillStyle = tint
        for k in (-.5, -.15, .2):
            c.beginPath(); c.arc(s * k, s * .25, s * .1, 0, 7); c.fill()
    elif kind == 'router':
        c.beginPath(); c.ellipse(0, 0, s, s * .65, 0, 0, 2 * PI); fs()
        c.beginPath(); c.moveTo(-s * .55, 0); c.lineTo(s * .55, 0); c.moveTo(0, -s * .38); c.lineTo(0, s * .38); c.stroke()
        c.beginPath(); c.moveTo(s * .35, -s * .15); c.lineTo(s * .55, 0); c.lineTo(s * .35, s * .15)
        c.moveTo(-s * .35, -s * .15); c.lineTo(-s * .55, 0); c.lineTo(-s * .35, s * .15); c.stroke()
    elif kind == 'switch':
        rr(-s, -s * .45, s * 2, s * .9, s * .12); fs()
        c.fillStyle = C.green
        for k in range(5):
            c.fillRect(-s * .8 + k * s * .36, -s * .1, s * .2, s * .2)
    elif kind == 'cloud':
        c.beginPath()
        c.arc(-s * .45, s * .1, s * .45, PI * .5, PI * 1.5)
        c.arc(-s * .05, -s * .3, s * .5, PI, PI * 1.9)
        c.arc(s * .5, s * .05, s * .45, -PI * .5, PI * .5)
        c.closePath(); fs()
    elif kind == 'bt':
        c.beginPath(); c.arc(0, -s * .05, s * .75, PI, 2 * PI); c.stroke()
        c.fillStyle = tint
        rr(-s * .95, -s * .15, s * .38, s * .75, s * .12); fs()
        rr(s * .57, -s * .15, s * .38, s * .75, s * .12); fs()
    elif kind == 'walker':
        c.beginPath(); c.arc(0, -s * .62, s * .26, 0, 7); fs()
        c.beginPath()
        c.moveTo(0, -s * .35); c.lineTo(0, s * .3); c.moveTo(0, s * .3); c.lineTo(-s * .35, s * .9); c.moveTo(0, s * .3); c.lineTo(s * .35, s * .9)
        c.moveTo(-s * .45, -s * .05); c.lineTo(0, -s * .2); c.lineTo(s * .35, -s * .1); c.stroke()
        c.fillStyle = tint
        c.fillRect(s * .3, -s * .3, s * .22, s * .36)
    elif kind == 'microwave':
        rr(-s, -s * .6, s * 2, s * 1.2, s * .12); fs()
        c.fillStyle, c.globalAlpha = tint, .4
        c.fillRect(-s * .8, -s * .4, s * 1.1, s * .8)
        c.globalAlpha = 1
        c.beginPath(); c.arc(s * .6, -s * .15, s * .12, 0, 7); c.stroke()
        c.beginPath(); c.arc(s * .6, s * .2, s * .12, 0, 7); c.stroke()
    elif kind in OBST:
        c.strokeStyle, c.fillStyle, c.lineWidth = OBST[kind]['col'], OBST[kind]['col'], s * .22
        if kind == 'ceiling':
            c.globalAlpha = .55
            c.fillRect(-s * .95, -s * .5, s * 1.9, s * .35)
            c.globalAlpha = 1
            c.beginPath(); c.moveTo(-s * .95, -s * .15); c.lineTo(s * .95, -s * .15); c.stroke()
            c.setLineDash([s * .15, s * .2])
            c.beginPath(); c.moveTo(-s * .6, s * .25); c.lineTo(-s * .6, s * .8); c.moveTo(0, s * .25); c.lineTo(0, s * .8); c.moveTo(s * .6, s * .25); c.lineTo(s * .6, s * .8); c.stroke()
            c.setLineDash([])
        elif kind == 'duct':
            c.beginPath(); c.roundRect(-s * .95, -s * .35, s * 1.9, s * .7, s * .12); c.stroke()
            c.beginPath(); c.moveTo(-s * .4, -s * .35); c.lineTo(-s * .4, s * .35); c.moveTo(s * .4, -s * .35); c.lineTo(s * .4, s * .35); c.stroke()
        elif kind == 'pipe':
            c.lineWidth = s * .3
            c.beginPath(); c.moveTo(-s * .95, 0); c.lineTo(s * .35, 0); c.lineTo(s * .35, s * .8); c.stroke()
        else:
            c.fillRect(-s * .95, -s * .45, s * 1.9, s * .35); c.fillRect(-s * .12, -s * .1, s * .24, s * .8)
    elif kind in MATS:
        c.strokeStyle, c.lineWidth = MATS[kind]['col'], s * .45
        c.beginPath(); c.moveTo(-s * .9, s * .6); c.lineTo(s * .9, -s * .6); c.stroke()
    elif kind == 'select':
        c.fillStyle = ink
        c.beginPath(); c.moveTo(-s * .5, -s * .9); c.lineTo(s * .55, s * .15); c.lineTo(0, s * .15); c.lineTo(s * .25, s * .8)
        c.lineTo(0, s * .9); c.lineTo(-s * .2, s * .3); c.lineTo(-s * .5, s * .55); c.closePath(); c.fill()
    elif kind == 'cable':
        c.strokeStyle, c.lineWidth = C.blue, s * .25
        c.beginPath(); c.moveTo(-s * .8, s * .6); c.bezierCurveTo(-s * .2, s * .6, s * .2, -s * .6, s * .8, -s * .6); c.stroke()
        c.fillStyle = ink
        c.fillRect(-s, s * .4, s * .4, s * .4); c.fillRect(s * .6, -s * .8, s * .4, s * .4)
    elif kind == 'pdu':
        c.fillStyle = '#e05a00'
        rr(-s * .9, -s * .6, s * 1.8, s * 1.2, s * .1); fs()
        c.beginPath(); c.moveTo(-s * .9, -s * .5); c.lineTo(0, s * .15); c.lineTo(s * .9, -s * .5); c.stroke()
    elif kind == 'erase':
        c.strokeStyle, c.lineWidth = C.red, s * .25
        c.beginPath(); c.moveTo(-s * .6, -s * .6); c.lineTo(s * .6, s * .6); c.moveTo(s * .6, -s * .6); c.lineTo(-s * .6, s * .6); c.stroke()
    c.restore()


def make_icon(kind, px=30):
    dpr = 2
    pm = QPixmap(px * dpr, px * dpr)
    pm.setDevicePixelRatio(dpr)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    icon(Canvas2D(p), kind, px / 2, px / 2, px * 0.33, '#0a5cff', C.ink, C.card)
    p.end()
    return QIcon(pm)
