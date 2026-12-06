#!/usr/bin/env python3
"""Чертёж двух профилей под диодную ленту (верхняя Г-образная подсветка).

Лист 1 - профили №1 и №2 стоят вертикально, видно куда идёт рез 45°, крупные размеры.
Лист 2 - где сверлить отверстие Ø3: общий вид + крупно + вид сбоку.

Запуск:  python3 make_profiles.py     (нужен reportlab; шрифты берём из ../orgsteklo)

Договорённости (вид сверху, профили поставлены "на попа"):
  * верх листа  - конец с резом 45°, низ листа - прямой торец
  * длина 680 / 546 - по ДЛИННОЙ (наружной) кромке
  * короткая (внутренняя) кромка = длинная - ширина профиля
  * профиль №1 (фасад): длинная кромка справа, №2 (вглубь): длинная слева - они зеркальные
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "orgsteklo"))
from reportlab.lib.units import mm            # noqa: E402
from reportlab.pdfbase import pdfmetrics      # noqa: E402
from reportlab.pdfgen import canvas           # noqa: E402

from make_drawing import View, fmt, text, THIN, THICK   # noqa: E402  (регистрирует DV / DVB)

PR = dict(
    W=15.0,              # * ширина профиля - "что-то 15"
    T=6.0,               # * высота профиля - "что-то 6"
    A=680.0,             # профиль №1 по длинной кромке
    B=546.0,             # профиль №2 по длинной кромке
    hole_d=3.0,          # отверстие в профиле №2
    hole_from_end=10.0,  # от прямого торца до центра отверстия
)
NAME = "profili_680_546"
GREY = 0.92
DASHDOT = [8, 1.5, 1.5, 1.5]


# --------------------------------------------------------------------------- примитивы
def ln(c, x1, y1, x2, y2, w=THIN, dash=None):
    c.setLineWidth(w)
    c.setDash(dash or [])
    c.setStrokeColorRGB(0, 0, 0)
    c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm)
    c.setDash([])


def arrow(c, x, y, ang, size=3.4):
    """Стрелка, остриё в (x, y), смотрит под углом ang (градусы, против часовой)."""
    a = math.radians(ang)
    w = size / 3.2
    bx, by = x - size * math.cos(a), y - size * math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    p = c.beginPath()
    p.moveTo(x * mm, y * mm)
    p.lineTo((bx + nx * w) * mm, (by + ny * w) * mm)
    p.lineTo((bx - nx * w) * mm, (by - ny * w) * mm)
    p.close()
    c.setFillColorRGB(0, 0, 0)
    c.drawPath(p, stroke=0, fill=1)


def sw(s, font, fs):
    return pdfmetrics.stringWidth(s, font, fs * 2.835) / mm


def big_label(c, cx, cy, label, fs=8.0, sub=None, subfs=3.0):
    """Крупная жирная надпись по центру (cx, cy) на белой подложке, под ней мелкая подпись."""
    h_main = 0.73 * fs
    total = h_main + ((1.4 + 0.73 * subfs) if sub else 0)
    w = max(sw(label, "DVB", fs), sw(sub, "DV", subfs) if sub else 0)
    c.setFillColorRGB(1, 1, 1)
    c.rect((cx - w / 2 - 1.5) * mm, (cy - total / 2 - 1.2) * mm, (w + 3) * mm, (total + 2.4) * mm,
           stroke=0, fill=1)
    text(c, cx, cy + total / 2 - h_main, label, fs, "DVB", "c")
    if sub:
        text(c, cx, cy - total / 2, sub, subfs, "DV", "c")


def vdim(c, xd, y1, y2, xe1, xe2, label, sub=None, fs=8.0):
    """Вертикальный размер: линия на x=xd, выносные от точек xe1/xe2 (None - без выносной)."""
    for xe, y in ((xe1, y1), (xe2, y2)):
        if xe is None:
            continue
        sg = 1 if xd > xe else -1
        ln(c, xe + sg * 1.0, y, xd + sg * 2.0, y)
    ln(c, xd, y1, xd, y2)
    arrow(c, xd, min(y1, y2), 270)
    arrow(c, xd, max(y1, y2), 90)
    big_label(c, xd, (y1 + y2) / 2, label, fs, sub)


def hdim(c, yd, x1, x2, ye1, ye2, label, fs=5.0):
    """Горизонтальный размер: линия на y=yd, надпись над линией."""
    for ye, x in ((ye1, x1), (ye2, x2)):
        sg = 1 if yd > ye else -1
        ln(c, x, ye + sg * 1.0, x, yd + sg * 2.0)
    ln(c, x1, yd, x2, yd)
    arrow(c, min(x1, x2), yd, 180)
    arrow(c, max(x1, x2), yd, 0)
    text(c, (x1 + x2) / 2, yd + 1.5, label, fs, "DVB", "c")


def fpoly(v, pts, stroke=True, w=THICK):
    c = v.c
    c.setLineWidth(w)
    c.setFillColorRGB(GREY, GREY, GREY)
    c.setStrokeColorRGB(0, 0, 0)
    path = c.beginPath()
    path.moveTo(*v.pt(*pts[0]))
    for q in pts[1:]:
        path.lineTo(*v.pt(*q))
    path.close()
    c.drawPath(path, stroke=1 if stroke else 0, fill=1)
    c.setFillColorRGB(0, 0, 0)


def zigzag(v, xa, xb, y, n=10, amp=1.1):
    """Линия обрыва (ломаная) между моделью (xa,y) и (xb,y)."""
    c = v.c
    x0, py = v.pt(xa, y)
    x1, _ = v.pt(xb, y)
    c.setLineWidth(THIN)
    p = c.beginPath()
    p.moveTo(x0, py)
    for i in range(1, n + 1):
        px = x0 + (x1 - x0) * i / n
        p.lineTo(px, py + (amp * mm if i % 2 else -amp * mm))
    c.drawPath(p, stroke=1, fill=0)


def edge_callout(c, x_edge, y, side, l1, l2, fs2=8.0):
    """Стрелка к кромке и подпись: мелко сверху (l1), крупно жирно снизу (l2)."""
    if side == "r":
        xt = x_edge + 10
        ln(c, xt - 1, y, x_edge + 0.8, y)
        arrow(c, x_edge + 0.8, y, 180)
        text(c, xt, y + 1.8, l1, 3.4, "DV")
        text(c, xt, y - 7.0, l2, fs2, "DVB")
    else:
        xt = x_edge - 10
        ln(c, xt + 1, y, x_edge - 0.8, y)
        arrow(c, x_edge - 0.8, y, 0)
        text(c, xt, y + 1.8, l1, 3.4, "DV", "r")
        text(c, xt, y - 7.0, l2, fs2, "DVB", "r")


def header(c, title, sub):
    c.setStrokeColorRGB(0, 0, 0)
    c.setLineWidth(1.4)
    c.rect(20 * mm, 5 * mm, 395 * mm, 287 * mm)
    text(c, 28, 283, title, 6.5, "DVB")
    text(c, 28, 276.5, sub, 3.4)


def stamp(c, sheet):
    sx, sy, sw_, sh = 295, 5, 120, 25
    c.setLineWidth(1.4)
    c.rect(sx * mm, sy * mm, sw_ * mm, sh * mm)
    c.setLineWidth(0.5)
    c.line(sx * mm, (sy + 16) * mm, (sx + sw_) * mm, (sy + 16) * mm)
    c.line(sx * mm, (sy + 8) * mm, (sx + sw_) * mm, (sy + 8) * mm)
    text(c, sx + sw_ / 2, sy + 18.5, "Профили подсветки - ЧЕРНОВИК", 4.6, "DVB", "c")
    text(c, sx + 3, sy + 10.5, "Верхняя Г-образная подсветка", 3.4)
    text(c, sx + 3, sy + 2.5, "Профиль под диодную ленту", 3.2)
    text(c, sx + sw_ - 3, sy + 2.5, "Лист %d из 2" % sheet, 3.4, "DVB", "r")


def notes(c, lines, y=18.0):
    for i, n in enumerate(lines):
        text(c, 28, y - i * 3.7, n, 3.0)


# --------------------------------------------------------------------------- лист 1
def cut_zoom(c, ox, yb, s, kind, L, W, sect, long_txt, short_txt, title):
    """Крупно конец профиля с резом. kind=1: длинная кромка справа, kind=2: слева."""
    v = View(c, ox, yb - (L - sect) * s, s)
    if kind == 1:
        body = [(0, L - sect), (W, L - sect), (W, L), (0, L - W)]
        tip, a0 = (W, L), 225
    else:
        body = [(0, L - sect), (W, L - sect), (W, L - W), (0, L)]
        tip, a0 = (0, L), 270
    fpoly(v, body, stroke=False)
    if kind == 1:
        v.line((0, L - sect), (0, L - W))
        v.line((W, L - sect), (W, L))
        v.line((0, L - W), (W, L), 3.0)
    else:
        v.line((0, L - sect), (0, L))
        v.line((W, L - sect), (W, L - W))
        v.line((0, L), (W, L - W), 3.0)
    zigzag(v, 0, W, L - sect)
    # угол 45°
    v.arc(tip, 5, a0, 45, w=1.0)
    mid = math.radians(a0 + 22.5)
    lx, ly = v.pt(tip[0] + 9 * math.cos(mid), tip[1] + 9 * math.sin(mid))
    text(c, lx / mm, ly / mm - 2.0, "45°", 6.0, "DVB", "c")
    # подписи кромок
    xl, xr = ox, ox + W * s
    ycall = yb + 45
    if kind == 1:
        edge_callout(c, xr, ycall, "r", "ДЛИННАЯ", long_txt)
        edge_callout(c, xl, ycall, "l", "короткая", short_txt, 6.5)
    else:
        edge_callout(c, xl, ycall, "l", "ДЛИННАЯ", long_txt)
        edge_callout(c, xr, ycall, "r", "короткая", short_txt, 6.5)
    # линия реза
    cx = ox + W * s / 2
    ytop = yb + sect * s
    text(c, cx, ytop + 9.5, "ЛИНИЯ РЕЗА", 3.8, "DVB", "c")
    ln(c, cx, ytop + 8.0, cx, yb + (sect - W / 2) * s + 1.2)
    arrow(c, cx, yb + (sect - W / 2) * s + 1.2, 270)
    # ширина
    hdim(c, yb - 9, xl, xr, yb, yb, fmt(W) + "*", 5.5)
    text(c, cx, ytop + 17.5, title, 4.2, "DVB", "c")


def page1(c, p):
    W, A, B = p["W"], p["A"], p["B"]
    s = 1.0 / 3.0
    y0 = 38.0
    header(c, "ЛИСТ 1.  РАЗМЕРЫ ПРОФИЛЕЙ И РЕЗ 45°",
           "Вид сверху. Профили поставлены вертикально: низ - прямой торец, верх - рез 45°.")

    # ---- профиль №1: длинная кромка справа, рез сверху
    x1 = 62.0
    v1 = View(c, x1, y0, s)
    fpoly(v1, [(0, 0), (W, 0), (W, A), (0, A - W)])
    xr1 = x1 + W * s
    vdim(c, xr1 + 16, y0, y0 + A * s, xr1, xr1, fmt(A), "длинная", 9.0)
    vdim(c, x1 - 16, y0, y0 + (A - W) * s, x1, x1, "[%s]" % fmt(A - W), "короткая", 6.5)
    text(c, x1 + W * s / 2, y0 - 9, "ПРОФИЛЬ № 1", 5.5, "DVB", "c")
    text(c, x1 + W * s / 2, y0 - 14.5, "по фасаду, 1 шт.", 3.6, "DV", "c")
    cx, cy = x1 + W * s / 2, y0 + (A - W / 2) * s
    c.setLineWidth(THIN)
    c.setDash([3, 1.2])
    c.circle(cx * mm, cy * mm, 6.5 * mm, stroke=1, fill=0)
    c.setDash([])
    text(c, cx + 6, cy + 5, "А", 5, "DVB")

    # ---- профиль №2: длинная кромка слева, рез сверху
    x2 = 130.0
    v2 = View(c, x2, y0, s)
    fpoly(v2, [(0, 0), (W, 0), (W, B - W), (0, B)])
    xr2 = x2 + W * s
    vdim(c, x2 - 16, y0, y0 + B * s, x2, x2, fmt(B), "длинная", 9.0)
    vdim(c, xr2 + 16, y0, y0 + (B - W) * s, xr2, xr2, "[%s]" % fmt(B - W), "короткая", 6.5)
    text(c, x2 + W * s / 2, y0 - 9, "ПРОФИЛЬ № 2", 5.5, "DVB", "c")
    text(c, x2 + W * s / 2, y0 - 14.5, "вглубь, 1 шт. (отверстие - лист 2)", 3.6, "DV", "c")
    cx, cy = x2 + W * s / 2, y0 + (B - W / 2) * s
    c.setLineWidth(THIN)
    c.setDash([3, 1.2])
    c.circle(cx * mm, cy * mm, 6.5 * mm, stroke=1, fill=0)
    c.setDash([])
    text(c, cx + 6, cy + 5, "Б", 5, "DVB")
    # отверстие - маленькая точка (подробно на листе 2)
    hx, hy = x2 + W * s / 2, y0 + p["hole_from_end"] * s
    c.setLineWidth(THICK)
    c.circle(hx * mm, hy * mm, 0.6 * mm, stroke=1, fill=0)
    text(c, hx - 4, hy - 1, "Ø%s" % fmt(p["hole_d"]), 3.4, "DVB", "r")

    # ---- рез крупно
    cut_zoom(c, 190, 145, 4.0, 1, A, W, 24, fmt(A), "[%s]" % fmt(A - W),
             "А - ПРОФИЛЬ №1, верх (4:1)")
    cut_zoom(c, 312, 145, 4.0, 2, B, W, 24, fmt(B), "[%s]" % fmt(B - W),
             "Б - ПРОФИЛЬ №2, верх (4:1)")

    # ---- схема "как стоят в изделии"
    SX, SY, wb = 205.0, 50.0, 8.0
    text(c, SX + 40, SY + 74, "КАК ПРОФИЛИ СТОЯТ В ИЗДЕЛИИ", 4.0, "DVB", "c")
    text(c, SX + 40, SY + 69.5, "вид сверху, схема без масштаба", 3.2, "DV", "c")
    sv = View(c, SX, SY, 1.0)
    fpoly(sv, [(0, 0), (80, 0), (80 - wb, wb), (0, wb)], w=1.2)
    fpoly(sv, [(80, 0), (80, 60), (80 - wb, 60), (80 - wb, wb)], w=1.2)
    sv.line((80, 0), (80 - wb, wb), 3.0)
    text(c, SX + 36, SY + 2.0, "1", 5.5, "DVB", "c")
    text(c, SX + 76, SY + 28.5, "2", 5.5, "DVB", "c")
    text(c, SX + 40, SY - 6.5, "ФАСАД (перед изделия)", 3.6, "DVB", "c")
    ln(c, SX + 56, SY + 61.5, SX + 88, SY + 61.5, 2.2)
    text(c, SX + 72, SY + 63.5, "ЗАДНЯЯ СТЕНКА", 3.6, "DVB", "c")
    text(c, SX + 36, SY + 11.5, "1 - по фасаду %s" % fmt(A), 3.4, "DV", "c")
    text(c, SX + 68, SY + 30, "2 - вглубь %s" % fmt(B), 3.4, "DV", "r")
    c.setLineWidth(0.8)
    c.circle((SX + 76) * mm, (SY + 55.5) * mm, 0.9 * mm, stroke=1, fill=0)
    text(c, SX + 68, SY + 54.5, "Ø%s" % fmt(p["hole_d"]), 3.4, "DVB", "r")
    ln(c, SX + 84, SY + 12, SX + 77, SY + 4.5)
    arrow(c, SX + 77, SY + 4.5, 225, 2.6)
    text(c, SX + 85, SY + 11.5, "стык: рез 45°", 3.6, "DVB")

    notes(c, [
        "1. Профиль под диодную ленту, сечение %s × %s мм*. Профиль №1 - 1 шт., профиль №2 - 1 шт." % (
            fmt(W), fmt(p["T"])),
        "2. Длины %s и %s - по ДЛИННОЙ (наружной) кромке. Короткая кромка короче на %s мм: [%s] и [%s]." % (
            fmt(A), fmt(B), fmt(W), fmt(A - W), fmt(B - W)),
        "3. Один конец каждого профиля - рез 45°, другой - прямой торец. Профили зеркальные (вид сверху).",
        "4. * - размер примерный, подтвердить до реза.   [ ] - справочный размер.",
    ])
    stamp(c, 1)


# --------------------------------------------------------------------------- лист 2
def page2(c, p):
    W, T, B = p["W"], p["T"], p["B"]
    hd, he = p["hole_d"], p["hole_from_end"]
    header(c, "ЛИСТ 2.  ОТВЕРСТИЕ Ø%s В ПРОФИЛЕ № 2" % fmt(hd),
           "Вид сверху. Слева - профиль целиком, в центре - отверстие крупно, справа - вид сбоку.")

    # ---- общий вид профиля №2
    s = 1.0 / 3.0
    x2, y0 = 50.0, 60.0
    v = View(c, x2, y0, s)
    fpoly(v, [(0, 0), (W, 0), (W, B - W), (0, B)])
    vdim(c, x2 - 16, y0, y0 + B * s, x2, x2, fmt(B), "длинная", 9.0)
    cxo = x2 + W * s / 2
    text(c, cxo, y0 + B * s + 6.5, "верх: рез 45° (см. лист 1)", 3.4, "DV", "c")
    text(c, cxo, y0 - 6.5, "прямой торец (у задней стенки)", 3.2, "DV", "c")
    text(c, cxo, y0 - 14, "ПРОФИЛЬ № 2", 5.5, "DVB", "c")
    hy = y0 + he * s
    c.setLineWidth(THIN)
    c.setDash([3, 1.2])
    c.circle(cxo * mm, hy * mm, 6.5 * mm, stroke=1, fill=0)
    c.setDash([])
    c.setLineWidth(THICK)
    c.circle(cxo * mm, hy * mm, 0.6 * mm, stroke=1, fill=0)
    ln(c, cxo + 7, hy, 116, hy)
    arrow(c, 116, hy, 0)
    text(c, 82, hy + 2.2, "отверстие крупно", 3.6, "DVB", "c")

    # ---- крупно, 6:1
    s6 = 6.0
    ZX, ZY, sect = 125.0, 74.0, 28.0
    z = View(c, ZX, ZY, s6)
    fpoly(z, [(0, 0), (W, 0), (W, sect), (0, sect)], stroke=False)
    z.line((0, 0), (W, 0))
    z.line((0, 0), (0, sect))
    z.line((W, 0), (W, sect))
    zigzag(z, 0, W, sect)
    hxm, hym = W / 2, he
    hcx, hcy = ZX + hxm * s6, ZY + hym * s6
    r = hd / 2 * s6
    c.setLineWidth(THICK + 0.6)
    c.setFillColorRGB(1, 1, 1)
    c.circle(hcx * mm, hcy * mm, r * mm, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    ln(c, hcx - 15, hcy, hcx + 15, hcy, THIN, DASHDOT)
    ln(c, hcx, hcy - 15, hcx, hcy + 15, THIN, DASHDOT)
    # "10": от прямого торца до центра отверстия
    xd = ZX + W * s6 + 14
    ln(c, hcx + 15, hcy, xd + 2, hcy, THIN, DASHDOT)
    vdim(c, xd, ZY, hcy, ZX + W * s6, None, fmt(he), "от торца", 11.0)
    # 7,5: от кромки до центра (под торцом)
    yd = ZY - 11
    hdim(c, yd, ZX, hcx, ZY, ZY, fmt(W / 2) + "*", 5.5)
    hdim(c, yd, hcx, ZX + W * s6, ZY, ZY, fmt(W / 2) + "*", 5.5)
    ln(c, hcx, ZY - 1, hcx, yd + 2)
    # выноска Ø3
    ang = math.radians(135)
    x0, y0l = hcx + r * math.cos(ang), hcy + r * math.sin(ang)
    x1, y1 = x0 - 12, y0l + 12
    ln(c, x0, y0l, x1, y1)
    arrow(c, x0, y0l, 135 + 180, 3.0)
    ln(c, x1, y1, 102, y1)
    text(c, 123, y1 + 1.6, "Ø%s" % fmt(hd), 10.0, "DVB", "r")
    text(c, 123, y1 - 5.4, "сквозное", 3.8, "DVB", "r")
    text(c, ZX + W * s6 / 2, ZY + sect * s6 + 7, "ОТВЕРСТИЕ КРУПНО (6:1)", 4.2, "DVB", "c")
    text(c, ZX + W * s6 / 2, ZY + sect * s6 + 2.2, "вид сверху, у прямого торца", 3.2, "DV", "c")

    # ---- вид сбоку 6:1
    SXo = 268.0
    sv = View(c, SXo, ZY, s6)
    fpoly(sv, [(0, 0), (T, 0), (T, sect), (0, sect)], stroke=False)
    sv.line((0, 0), (T, 0))
    sv.line((0, 0), (0, sect))
    sv.line((T, 0), (T, sect))
    zigzag(sv, 0, T, sect, n=6)
    for dy in (-hd / 2, hd / 2):
        ln(c, SXo, hcy + dy * s6, SXo + T * s6, hcy + dy * s6, THIN, [3, 1.5])
    ln(c, SXo - 6, hcy, SXo + T * s6 + 6, hcy, THIN, DASHDOT)
    hdim(c, ZY - 11, SXo, SXo + T * s6, ZY, ZY, fmt(T) + "*", 5.5)
    text(c, SXo + T * s6 / 2, ZY + sect * s6 + 7, "ВИД СБОКУ", 4.2, "DVB", "c")
    text(c, SXo + T * s6 / 2, ZY + sect * s6 + 2.2, "отверстие насквозь", 3.2, "DV", "c")

    # ---- как сверлить
    bx, by = 322.0, 232.0
    text(c, bx, by, "КАК СВЕРЛИТЬ", 5.0, "DVB")
    steps = [
        ("1.", "Берём профиль №2", "(длинная кромка %s)." % fmt(B)),
        ("2.", "От ПРЯМОГО торца", "отмеряем %s мм." % fmt(he)),
        ("3.", "Точку ставим по ЦЕНТРУ", "ширины (%s* мм от кромки)." % fmt(W / 2)),
        ("4.", "Сверлим Ø%s мм насквозь" % fmt(hd), "(через высоту %s* мм)." % fmt(T)),
    ]
    yy = by - 9
    for n, l1, l2 in steps:
        text(c, bx, yy, n, 4.2, "DVB")
        text(c, bx + 7, yy, l1, 3.8, "DVB")
        text(c, bx + 7, yy - 4.6, l2, 3.8, "DV")
        yy -= 13

    notes(c, [
        "1. Отверстие Ø%s - только в профиле №2, у прямого торца (у задней стенки), по центру ширины, насквозь." % fmt(hd),
        "2. Размер %s мм - от торца до ЦЕНТРА отверстия.   Положение по ширине (%s*) принято по центру - подтвердить." % (
            fmt(he), fmt(W / 2)),
        "3. * - размер примерный, подтвердить до реза.",
    ])
    stamp(c, 2)


def make_pdf(path, p=PR):
    c = canvas.Canvas(path, pagesize=(420 * mm, 297 * mm))
    c.setTitle("Профили под диодную ленту %s / %s - чертёж (черновик)" % (fmt(p["A"]), fmt(p["B"])))
    page1(c, p)
    c.showPage()
    page2(c, p)
    c.showPage()
    c.save()


if __name__ == "__main__":
    out = os.path.join(HERE, NAME + ".pdf")
    make_pdf(out)
    print("OK:", out)
