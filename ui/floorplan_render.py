"""Transforma PDF, DXF e imagens numa imagem de fundo (PNG) e de volta."""
import base64

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen

from floorplan.dxf import DxfError, is_wall_layer

MAX_PX = 2400


class RenderError(Exception):
    """Falha ao ler o arquivo (a mensagem já é para o usuário)."""


def _limit(img, max_px=MAX_PX):
    if max(img.width(), img.height()) > max_px:
        img = img.scaled(max_px, max_px, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return img


# ---------------------------------------------------------------- PDF
def _pdfium():
    try:
        import pypdfium2
        return pypdfium2
    except ImportError as e:
        raise RenderError('Falta a biblioteca “pypdfium2” (pip install pypdfium2) para ler PDF.') from e


def pdf_pages(path):
    """Tamanho de cada página em pontos (1/72 pol): [(largura, altura)]."""
    pdfium = _pdfium()
    try:
        pdf = pdfium.PdfDocument(path)
    except Exception as e:
        raise RenderError(_pdf_msg(e)) from e
    try:
        return [tuple(pdf[i].get_size()) for i in range(len(pdf))]
    finally:
        pdf.close()


def _pdf_msg(e):
    t = str(e).lower()
    if 'password' in t:
        return 'O PDF está protegido por senha. Remova a proteção e tente de novo.'
    if 'format' in t or 'load' in t:
        return 'O arquivo não parece ser um PDF válido.'
    return f'Não consegui ler o PDF: {e}'


def render_pdf(path, page=0, max_px=MAX_PX):
    pdfium = _pdfium()
    try:
        pdf = pdfium.PdfDocument(path)
        try:
            pg = pdf[page]
            w, h = pg.get_size()
            bm = pg.render(scale=min(6.0, max_px / max(w, h)), rev_byteorder=True)
            arr = bm.to_numpy()
            fmt = QImage.Format.Format_RGBA8888 if arr.shape[2] == 4 else QImage.Format.Format_RGB888
            return QImage(arr.tobytes(), arr.shape[1], arr.shape[0], arr.strides[0], fmt).copy()
        finally:
            pdf.close()
    except RenderError:
        raise
    except Exception as e:
        raise RenderError(_pdf_msg(e)) from e


# ---------------------------------------------------------------- imagem
def load_image(path, max_px=MAX_PX):
    img = QImage(path)
    if img.isNull():
        raise RenderError('Não consegui abrir a imagem (use PNG, JPG ou BMP).')
    return _limit(img, max_px)


# ---------------------------------------------------------------- DXF
def render_dxf(plan, extent, hidden=(), max_px=MAX_PX):
    """Desenha as camadas visíveis do DXF dentro de `extent`; fundo transparente, camadas de parede mais escuras."""
    x0, y0, x1, y1 = extent
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        raise DxfError('O desenho tem tamanho zero.')
    s = max_px / max(w, h)
    img = QImage(max(1, round(w * s)), max(1, round(h * s)), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for layer, polys in plan.layers.items():
        if layer in hidden:
            continue
        wall = is_wall_layer(layer)
        p.setPen(QPen(QColor('#111827' if wall else '#6b7280'), 1.8 if wall else 1.1))
        path = QPainterPath()
        for pts, _ in polys:
            path.moveTo((pts[0][0] - x0) * s, (y1 - pts[0][1]) * s)
            for X, Y in pts[1:]:
                path.lineTo((X - x0) * s, (y1 - Y) * s)
        p.drawPath(path)
    p.end()
    return img


# ---------------------------------------------------------------- tratamento
def line_art(img):
    """Papel branco vira transparente e o traço escuro fica: o mapa de calor aparece por baixo do desenho."""
    out = img.convertToFormat(QImage.Format.Format_ARGB32)
    gray = img.convertToFormat(QImage.Format.Format_Grayscale8)
    try:
        import numpy as np
        buf = gray.constBits()
        buf.setsize(gray.sizeInBytes())
        a = np.frombuffer(buf, dtype=np.uint8).reshape(gray.height(), gray.bytesPerLine())[:, :gray.width()]
        alpha = np.clip((255.0 - a) * 1.6, 0, 255).astype(np.uint8)
        al = QImage(alpha.tobytes(), gray.width(), gray.height(), gray.width(), QImage.Format.Format_Grayscale8).copy()
    except ImportError:
        al = gray.copy()
        al.invertPixels()
    out.setAlphaChannel(al)
    return out


def rotated(img, deg):
    if deg % 360 == 0:
        return img
    from PyQt6.QtGui import QTransform
    return img.transformed(QTransform().rotate(deg), Qt.TransformationMode.SmoothTransformation)


# ---------------------------------------------------------------- PNG <-> texto (vai dentro do JSON da planta)
def to_b64(img):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, 'PNG')
    return base64.b64encode(bytes(ba)).decode('ascii')


def from_b64(text):
    img = QImage()
    img.loadFromData(base64.b64decode(text), 'PNG')
    return img
