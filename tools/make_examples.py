"""Gera as plantas de exemplo em examples/: um escritório de 40 × 24 m em DXF (mm) e em PDF (A3, escala 1:100).

    python tools/make_examples.py
"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples')


def office_dxf(path):
    import ezdxf
    from ezdxf import units
    doc = ezdxf.new('R2010')
    doc.units = units.MM
    for n in ('A-WALL', 'A-DOOR', 'A-FURN'):
        doc.layers.add(n)
    msp = doc.modelspace()
    T = 200                                                       # espessura da parede: cada uma é desenhada com dois traços
    wall = {'layer': 'A-WALL'}
    msp.add_lwpolyline([(0, 0), (40000, 0), (40000, 24000), (0, 24000)], close=True, dxfattribs=wall)
    msp.add_lwpolyline([(T, T), (40000 - T, T), (40000 - T, 24000 - T), (T, 24000 - T)], close=True, dxfattribs=wall)
    for x in (13000, 26000):                                      # divisórias com vão de porta de 3 m
        for dx in (0, T):
            msp.add_line((x + dx, T), (x + dx, 9000), dxfattribs=wall)
            msp.add_line((x + dx, 12000), (x + dx, 24000 - T), dxfattribs=wall)
        msp.add_arc((x, 9000), 900, 270, 360, dxfattribs={'layer': 'A-DOOR'})
    for dy in (0, T):
        msp.add_line((T, 12000 + dy), (40000 - T, 12000 + dy), dxfattribs=wall)
    mesa = doc.blocks.new('MESA')
    mesa.add_lwpolyline([(0, 0), (1600, 0), (1600, 800), (0, 800)], close=True)
    for i in range(4):
        msp.add_blockref('MESA', (2000 + i * 2800, 3000), dxfattribs={'layer': 'A-FURN'})
    doc.saveas(path)


def office_pdf(path):
    from PyQt6.QtCore import QMarginsF
    from PyQt6.QtGui import QColor, QGuiApplication, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen
    QGuiApplication.instance() or QGuiApplication([])
    w = QPdfWriter(path)
    w.setPageSize(QPageSize(QPageSize.PageSizeId.A3))
    w.setPageMargins(QMarginsF(0, 0, 0, 0))
    w.setPageOrientation(QPageLayout.Orientation.Landscape)
    w.setResolution(300)
    p = QPainter(w)
    m = 10 / 25.4 * 300                                           # 1:100 → 1 m vira 10 mm no papel
    x0, y0 = 2 * m, 2 * m
    p.setPen(QPen(QColor('black'), 14))
    p.drawRect(int(x0), int(y0), int(40 * m), int(24 * m))
    for x in (13, 26):
        p.drawLine(int(x0 + x * m), int(y0), int(x0 + x * m), int(y0 + 9 * m))
        p.drawLine(int(x0 + x * m), int(y0 + 12 * m), int(x0 + x * m), int(y0 + 24 * m))
    p.drawLine(int(x0), int(y0 + 12 * m), int(x0 + 40 * m), int(y0 + 12 * m))
    p.end()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    office_dxf(os.path.join(OUT, 'escritorio.dxf'))
    office_pdf(os.path.join(OUT, 'escritorio.pdf'))
    print('exemplos gerados em', OUT)
