#!/usr/bin/env python3
"""Эскизный проект овчарни 117 x 15 м (h = 6,5 м). Комплект чертежей А3 в PDF.

Usage: python3 drawings.py OUT.pdf
"""
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Polygon, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["hatch.linewidth"] = 0.4

# ----------------------------------------------------------------- geometry (m)
L, B = 117.0, 15.0
AX_X = [0.0] + [4.5 + 6.0 * i for i in range(19)] + [117.0]   # оси 1..21
AX_Y = {"А": 0.0, "Б": 15.0}
NAX = len(AX_X)
PLINTH = 1.2            # верх блочной кладки
WIN_B, WIN_T = 1.2, 2.4  # оконная лента
EAVE = 3.6              # низ кровли у наружной стены
ROOF_MID = 4.9          # примыкание кровли к фонарю
LANT_EAVE = 6.2         # карниз фонаря
RIDGE = 6.5             # конёк
LANT_Y = (6.0, 9.0)     # стены фонаря
OVH = 0.4               # свес кровли
F_COL = -1.8            # подошва фундамента колонн
F_WALL = -1.2           # подошва ленты под стены
PASS_Y = (6.0, 9.0)     # кормовой проход
FEED = 0.6              # ширина кормушки
DOOR_BAYS = [4, 8, 13, 17]          # пролёты (между осями k и k+1) с дверями
GATE = (5.7, 9.3, 3.0)               # ворота в торцах: y1, y2, высота
END_WINS = [(0.4, 2.8), (3.0, 5.4), (9.6, 12.0), (12.2, 14.6)]
FACH_Y = [2.9, 5.5, 9.5, 12.1]       # стойки фахверка торцов

CODE = "ОВ-117/15-ЭП"
PROJECT = "Овчарня на 1 100 голов 117,0 × 15,0 м"
ORG = "Заказчик: ____________________"
SHEETS = []


def roof_profile():
    return [(-OVH, EAVE - OVH * 1.3 / 6), (0, EAVE), (6, ROOF_MID), (6, LANT_EAVE),
            (7.5, RIDGE), (9, LANT_EAVE), (9, ROOF_MID), (15, EAVE),
            (15 + OVH, EAVE - OVH * 1.3 / 6)]


def section_poly():
    return [(0, 0), (0, EAVE), (6, ROOF_MID), (6, LANT_EAVE), (7.5, RIDGE),
            (9, LANT_EAVE), (9, ROOF_MID), (15, EAVE), (15, 0)]


def poly_area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1]
                   for i in range(len(p)))) / 2


def bay_windows(k):
    """Окна в пролёте k (между осями k, k+1; k от 1): список (x1, x2, марка)."""
    a, b = AX_X[k - 1], AX_X[k]
    c = (a + b) / 2
    if b - a < 5:
        return [(c - 1.2, c + 1.2, "ОК-1")]
    if k in DOOR_BAYS:
        return [(c - 2.75, c - 1.25, "ОК-2"), (c + 1.25, c + 2.75, "ОК-2")]
    return [(c - 2.7, c - 0.3, "ОК-1"), (c + 0.3, c + 2.7, "ОК-1")]


def lantern_windows(k):
    a, b = AX_X[k - 1], AX_X[k]
    c = (a + b) / 2
    offs = [-1.1, 1.1] if b - a < 5 else [-2.0, 0.0, 2.0]
    return [(c + o - 0.9, c + o + 0.9) for o in offs]


def door(k):
    c = (AX_X[k - 1] + AX_X[k]) / 2
    return (c - 0.6, c + 0.6)


# ----------------------------------------------------------------- quantities
def quantities():
    q = {}
    ok1 = sum(1 for k in range(1, NAX) for w in bay_windows(k) if w[2] == "ОК-1") * 2 + 8
    ok2 = sum(1 for k in range(1, NAX) for w in bay_windows(k) if w[2] == "ОК-2") * 2
    ok3 = sum(len(lantern_windows(k)) for k in range(1, NAX)) * 2
    q.update(ok1=ok1, ok2=ok2, ok3=ok3, dv=len(DOOR_BAYS) * 2, vr=2)
    q["area"] = L * B
    q["sec"] = poly_area(section_poly())
    q["vol"] = q["sec"] * L
    slope = (6 ** 2 + 1.3 ** 2) ** .5 + OVH * 1.02
    lslope = (1.5 ** 2 + 0.3 ** 2) ** .5 + 0.3
    q["roof"] = (2 * slope + 2 * lslope) * (L + 0.6)
    walls_long = 2 * L * (EAVE - PLINTH)
    lant = 2 * L * (LANT_EAVE - ROOF_MID)
    gables = 2 * (B * (EAVE - PLINTH) + poly_area(section_poly()) - B * EAVE)
    openings = (q["ok1"] * 2.4 * 1.2 + q["ok2"] * 1.5 * 1.2 + q["ok3"] * 1.8 * 0.9
                + 2 * 3.6 * (GATE[2] - PLINTH))
    q["panel"] = walls_long + lant + gables - openings
    q["block"] = (2 * (L + B) * PLINTH - q["dv"] * 1.2 * 1.2 - 2 * 3.6 * PLINTH) * 0.39
    q["f1"] = NAX * 2
    q["f2"] = len(FACH_Y) * 2
    q["conc_f"] = q["f1"] * (1.5 * 1.5 * 0.4 + 0.6 * 0.6 * 1.4) + q["f2"] * (1.0 * 1.0 * 0.3 + 0.4 * 0.4 * 0.9)
    q["conc_strip"] = 2 * (L + B) * 0.4 * (abs(F_WALL) + 0.0)
    q["floor"] = (PASS_Y[1] - PASS_Y[0]) * L
    q["pens"] = 2 * (AX_X[-2] - AX_X[1]) * (PASS_Y[0] - FEED)
    q["heads"] = 1100
    return q


Q = quantities()


# ----------------------------------------------------------------- paper helpers
class Sheet:
    def __init__(self, pdf, title, num, total):
        self.pdf = pdf
        self.fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, 420)
        self.ax.set_ylim(0, 297)
        self.ax.axis("off")
        self.title, self.num, self.total = title, num, total
        self.frame()

    # primitives in paper mm
    def line(self, pts, lw=0.5, c="k", ls="-", z=2):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle="butt", zorder=z)

    def rect(self, x, y, w, h, lw=0.5, fc="none", hatch=None, ec="k", z=2):
        self.ax.add_patch(Rectangle((x, y), w, h, lw=lw, fc=fc, ec=ec, hatch=hatch, zorder=z))

    def poly(self, pts, lw=0.5, fc="none", hatch=None, ec="k", z=2):
        self.ax.add_patch(Polygon(pts, closed=True, lw=lw, fc=fc, ec=ec, hatch=hatch, zorder=z))

    def text(self, x, y, s, size=2.5, ha="left", va="bottom", rot=0, bold=False, z=5, c="k"):
        self.ax.text(x, y, s, fontsize=size * 2.835, ha=ha, va=va, rotation=rot,
                     fontweight="bold" if bold else "normal", zorder=z, color=c)

    def frame(self):
        self.rect(20, 5, 395, 287, lw=1.6)
        x0, y0 = 230, 5
        self.rect(x0, y0, 185, 55, lw=1.6)
        cols = [0, 7, 17, 27, 42, 57, 65]
        for i in range(1, 6):
            self.line([(x0 + cols[i], y0 + 25), (x0 + cols[i], y0 + 55)], lw=1.0 if i in (1, 2, 3, 4, 5) else 0.4)
        for c in (17, 42, 57):
            self.line([(x0 + c, y0), (x0 + c, y0 + 25)], lw=1.0)
        self.line([(x0 + 65, y0), (x0 + 65, y0 + 55)], lw=1.6)
        for r in range(1, 11):
            yy = y0 + r * 5
            self.line([(x0, yy), (x0 + 65, yy)], lw=1.0 if r == 5 else 0.3)
        hdr = ["Изм.", "Кол.уч", "Лист", "№ док.", "Подп.", "Дата"]
        for i, h in enumerate(hdr):
            self.text(x0 + (cols[i] + cols[i + 1]) / 2, y0 + 26, h, 1.8, ha="center")
        roles = ["Н. контр.", "ГИП", "Проверил", "Разработал", ""]
        for i, r in enumerate(roles):
            self.text(x0 + 1, y0 + 1.2 + i * 5, r, 1.8)
        self.text(x0 + 18, y0 + 16.2, "Эскиз", 1.8)
        # right part
        X = x0 + 65
        self.line([(X, y0 + 40), (x0 + 185, y0 + 40)], lw=1.6)
        self.line([(X, y0 + 15), (x0 + 185, y0 + 15)], lw=1.6)
        self.line([(X + 70, y0 + 15), (X + 70, y0 + 40)], lw=1.6)
        self.line([(X + 70, y0 + 35), (x0 + 185, y0 + 35)], lw=1.0)
        self.line([(X + 70, y0 + 30), (x0 + 185, y0 + 30)], lw=1.0)
        for c in (85, 100):
            self.line([(X + c, y0 + 30), (X + c, y0 + 40)], lw=1.0)
        self.text(X + 60, y0 + 47.5, CODE, 5, ha="center", va="center", bold=True)
        self.text(X + 35, y0 + 27.5, self.title, 2.6, ha="center", va="center")
        self.text(X + 77.5, y0 + 36, "Стадия", 1.8, ha="center")
        self.text(X + 92.5, y0 + 36, "Лист", 1.8, ha="center")
        self.text(X + 110, y0 + 36, "Листов", 1.8, ha="center")
        self.text(X + 77.5, y0 + 31, "ЭП", 2.2, ha="center")
        self.text(X + 92.5, y0 + 31, str(self.num), 2.2, ha="center")
        self.text(X + 110, y0 + 31, str(self.total) if self.num == 1 else "", 2.2, ha="center")
        self.text(X + 95, y0 + 22.5, PROJECT.replace(" 117", "\n117"), 2.2, ha="center", va="center")
        self.text(X + 60, y0 + 7.5, PROJECT, 2.6, ha="center", va="center", bold=True)
        self.text(30, 7.5, "Эскизный проект. Не является рабочей документацией: требуется расчёт конструкций, "
                  "изыскания и подпись лицензированного ГИП.", 1.8, c="#a00")
        # project-name block at y0..15 sits under org line – org line text
        self.text(25, 288, f"{CODE}   лист {self.num}", 1.8)

    def save(self):
        self.pdf.savefig(self.fig)
        plt.close(self.fig)

    # --------------------------------------------- annotation helpers
    def view_title(self, x, y, s, scale=None):
        self.text(x, y, s, 3.5, ha="center", bold=True)
        if scale:
            self.text(x, y - 4.5, f"М 1:{scale}", 2.5, ha="center")
        w = len(s) * 1.85
        self.line([(x - w / 2, y - 0.8), (x + w / 2, y - 0.8)], lw=0.8)

    def hchain(self, xs, y, labels=None, ext_from=None, size=2.0, tick=1.2):
        self.line([(xs[0] - 2, y), (xs[-1] + 2, y)], lw=0.35)
        for x in xs:
            self.line([(x - tick / 2, y - tick / 2), (x + tick / 2, y + tick / 2)], lw=0.9)
            if ext_from is not None:
                self.line([(x, ext_from), (x, y + (1.5 if y > ext_from else -1.5))], lw=0.25)
        for i in range(len(xs) - 1):
            lab = labels[i] if labels else ""
            if lab:
                self.text((xs[i] + xs[i + 1]) / 2, y + 0.5, lab, size, ha="center")

    def vchain(self, ys, x, labels=None, ext_from=None, size=2.0, tick=1.2):
        self.line([(x, ys[0] - 2), (x, ys[-1] + 2)], lw=0.35)
        for y in ys:
            self.line([(x - tick / 2, y - tick / 2), (x + tick / 2, y + tick / 2)], lw=0.9)
            if ext_from is not None:
                self.line([(ext_from, y), (x + (1.5 if x > ext_from else -1.5), y)], lw=0.25)
        for i in range(len(ys) - 1):
            lab = labels[i] if labels else ""
            if lab:
                self.text(x - 0.5, (ys[i] + ys[i + 1]) / 2, lab, size, ha="right", va="center", rot=90)

    def bubble(self, x, y, s, r=3.0):
        self.ax.add_patch(Circle((x, y), r, fc="white", ec="k", lw=0.5, zorder=4))
        self.text(x, y, s, r * 0.85, ha="center", va="center")

    def level(self, x, y, val, right=True, size=2.2):
        d = 2.0
        self.poly([(x, y), (x - d * .6, y + d), (x + d * .6, y + d)], lw=0.4)
        L_ = 14
        x2 = x + L_ if right else x - L_
        self.line([(x - (0 if right else L_), y + d), (x + (L_ if right else 0), y + d)], lw=0.35)
        self.text((x + x2) / 2, y + d + 0.4, val, size, ha="center")

    def table(self, x, y_top, widths, rows, h=6.0, size=2.0, header_h=None, bold_first=True):
        header_h = header_h or h
        y = y_top
        total_w = sum(widths)
        for ri, row in enumerate(rows):
            rh = header_h if ri == 0 else h
            self.line([(x, y), (x + total_w, y)], lw=0.9 if ri <= 1 else 0.3)
            cx = x
            for ci, cell in enumerate(row):
                if cell is not None:
                    num = ci > 0 and re.fullmatch(r"[\d\s,.~×—\-]+", str(cell)) is not None
                    if ri == 0:
                        self.text(cx + widths[ci] / 2, y - rh / 2, str(cell), size, ha="center", va="center",
                                  bold=bold_first)
                    else:
                        self.text(cx + (widths[ci] / 2 if num else 1.2), y - rh / 2, str(cell), size,
                                  ha="center" if num else "left", va="center")
                cx += widths[ci]
            y -= rh
        self.line([(x, y), (x + total_w, y)], lw=0.9)
        cx = x
        for w in [0] + widths:
            cx += w
            self.line([(cx, y_top), (cx, y)], lw=0.9)
        self.line([(x, y_top), (x, y)], lw=0.9)
        return y


class View:
    """Model (m) -> paper (mm)."""

    def __init__(self, x0, y0, denom):
        self.x0, self.y0, self.s = x0, y0, 1000.0 / denom

    def __call__(self, x, y):
        return (self.x0 + x * self.s, self.y0 + y * self.s)

    def pts(self, ps):
        return [self(x, y) for x, y in ps]


def mm(v):
    return f"{int(round(v * 1000))}"


# ----------------------------------------------------------------- sheets
def sheet_title(pdf, n, total):
    sh = Sheet(pdf, "Титульный лист", n, total)
    sh.text(217, 250, "ЭСКИЗНЫЙ ПРОЕКТ", 7, ha="center", bold=True)
    sh.text(217, 225, "ОВЧАРНЯ НА 1 100 ГОЛОВ", 9, ha="center", bold=True)
    sh.text(217, 210, "одноэтажное здание с металлическим каркасом", 4, ha="center")
    sh.text(217, 200, "Размеры в осях 117,0 × 15,0 м · высота 6,5 м · площадь 1 755 м²", 4, ha="center")
    sh.text(217, 180, "Раздел: Архитектурные и конструктивные решения (АР / КР)", 4, ha="center")
    sh.text(217, 165, CODE, 6, ha="center", bold=True)
    # small perspective-ish section icon
    v = View(160, 95, 120)
    sh.poly(v.pts(section_poly()), lw=1.2, fc="#e8eef6")
    sh.poly(v.pts([(0, 0), (15, 0), (15, PLINTH), (0, PLINTH)]), lw=0.8, fc="#bbb", hatch="////")
    sh.text(300, 120, "Высота 6,5 м\nПролёт 15,0 м\nШаг рам 6,0 м", 3.2)
    sh.text(217, 75, ORG, 3.5, ha="center")
    sh.text(217, 66, "2026", 3.5, ha="center")
    sh.save()


def sheet_general(pdf, n, total, sheets):
    sh = Sheet(pdf, "Общие данные", n, total)
    sh.view_title(110, 278, "Ведомость листов")
    rows = [["Лист", "Наименование", "Примеч."]] + [[str(i + 1), s, ""] for i, s in enumerate(sheets)]
    sh.table(25, 272, [15, 140, 20], rows, h=6)

    sh.view_title(110, 190, "Технико-экономические показатели")
    rows = [["Наименование", "Ед.", "Кол-во"],
            ["Размеры здания в осях", "м", "117,0 × 15,0"],
            ["Площадь застройки", "м²", f"{Q['area']:.0f}"],
            ["Общая площадь", "м²", f"{Q['area'] - 2 * 0.2 * L:.0f}"],
            ["Строительный объём", "м³", f"{Q['vol']:.0f}"],
            ["Высота до конька", "м", "6,5"],
            ["Высота до низа кровли у стены", "м", "3,6"],
            ["Площадь загонов", "м²", f"{Q['pens']:.0f}"],
            ["Вместимость (1,0 м²/гол.)", "гол.", f"до {Q['heads']}"],
            ["Количество секций (загонов)", "шт.", "36"],
            ["Степень огнестойкости / класс", "—", "IV / С0"],
            ["Уровень ответственности", "—", "II (нормальный)"]]
    sh.table(25, 184, [105, 20, 50], rows, h=6)

    sh.view_title(310, 278, "Общие указания")
    notes = [
        "1. Проект выполнен на стадии «Эскизный проект» по исходным изображениям заказчика.",
        "   Для строительства необходимо разработать рабочую документацию (стадия Р).",
        "2. За отметку 0.000 принят уровень чистого пола кормового прохода.",
        "3. Каркас — стальные однопролётные рамы пролётом 15,0 м с шагом 6,0 м",
        "   (крайние шаги 4,5 м), со светоаэрационным фонарём шириной 3,0 м.",
        "4. Колонны — двутавр 20К1, ригели — 25Б1, прогоны — швеллер 16П, сталь С255.",
        "   Сечения назначены предварительно и подлежат проверке расчётом.",
        "5. Стены: до отм. +1.200 — бетонные блоки 390 мм на растворе М100;",
        "   выше — стеновые сэндвич-панели 100 мм (мин. вата / ППУ).",
        "6. Кровля — профлист НС35-1000-0,7 оцинк. с полимерным покрытием по прогонам.",
        "7. Фундаменты под колонны — монолитные столбчатые, бетон C16/20 (B20), F150,",
        "   под стены — монолитная лента 400 мм. Глубину заложения уточнить по",
        "   глубине промерзания района строительства и данным инж.-геол. изысканий.",
        "8. Пол: проход — бетон C12/15 150 мм по щебню 150 мм; загоны — глинобитный",
        "   / утрамбованный грунт с уклоном 2 % к лоткам, подстилка — солома.",
        "9. Окна — ПВХ с одинарным стеклопакетом, створки откидные (проветривание).",
        "   Фонарь — фрамуги с ручным/электроприводом для естественной вентиляции.",
        "10. Нагрузки (снеговую, ветровую), сейсмичность площадки принять по",
        "    СП РК EN 1991 и СП РК 2.03-30 для конкретного района строительства.",
        "11. Металлоконструкции окрасить: грунт ГФ-021 + эмаль ПФ-115 в 2 слоя.",
        "12. Размеры даны в мм, отметки — в м.",
    ]
    for i, t in enumerate(notes):
        sh.text(240, 270 - i * 5.6, t, 2.2)
    sh.save()


def draw_plan_small(sh, v, show_rooms=True, bub=2.2, dims=True):
    """План здания в мелком масштабе."""
    s = v.s
    # walls
    t = 0.39
    for (x1, y1, x2, y2) in [(0, 0, L, t), (0, B - t, L, B), (0, 0, t, B), (L - t, 0, L, B)]:
        sh.rect(*v(x1, y1), (x2 - x1) * s, (y2 - y1) * s, lw=0.8, fc="#999")
    # columns
    for x in AX_X:
        for y in (0, B):
            sh.rect(v(x, y)[0] - 0.6, v(x, y)[1] - 0.6, 1.2, 1.2, lw=0.3, fc="k")
    # pens & passage
    sh.rect(*v(AX_X[1], PASS_Y[0]), (AX_X[-2] - AX_X[1]) * s, 3 * s, lw=0.3, fc="#eee")
    for y in (PASS_Y[0] - FEED, PASS_Y[1] + FEED):
        sh.line([v(AX_X[1], y), v(AX_X[-2], y)], lw=0.3)
    for x in AX_X[1:-1]:
        sh.line([v(x, t), v(x, PASS_Y[0])], lw=0.25)
        sh.line([v(x, PASS_Y[1]), v(x, B - t)], lw=0.25)
    # end rooms
    for xa, xb in ((0, AX_X[1]), (AX_X[-2], L)):
        sh.line([v(xb, 0), v(xb, B)], lw=0.5)
        sh.line([v(xa, GATE[0]), v(xb, GATE[0])], lw=0.4)
        sh.line([v(xa, GATE[1]), v(xb, GATE[1])], lw=0.4)
    # gates and doors (white gaps)
    for x in (0, L):
        sh.rect(v(x, GATE[0])[0] - 0.8, v(x, GATE[0])[1], 1.6, (GATE[1] - GATE[0]) * s, lw=0, fc="white", ec="white", z=3)
    for k in DOOR_BAYS:
        a, b = door(k)
        for y in (0, B):
            sh.rect(v(a, y)[0], v(a, y)[1] - 0.8, 1.2 * s, 1.6, lw=0, fc="white", ec="white", z=3)
    # axes
    for i, x in enumerate(AX_X):
        p = v(x, B)
        sh.line([v(x, 0), (p[0], p[1] + 9)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] + 9 + bub, str(i + 1), bub)
    for name, y in AX_Y.items():
        p = v(0, y)
        sh.line([(p[0] - 9, p[1]), v(L, y)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0] - 9 - bub, p[1], name, bub)
    if dims:
        xs = [v(x, 0)[0] for x in AX_X]
        y0 = v(0, 0)[1]
        sh.hchain(xs, y0 - 6, [mm(AX_X[i + 1] - AX_X[i]) for i in range(NAX - 1)], ext_from=y0, size=1.6)
        sh.hchain([xs[0], xs[-1]], y0 - 11, ["117000"], ext_from=None, size=2.0)
        x_ = v(L, 0)[0]
        sh.vchain([v(0, 0)[1], v(0, B)[1]], x_ + 8, ["15000"], ext_from=x_, size=2.0)


def sheet_plan(pdf, n, total):
    sh = Sheet(pdf, "План на отм. 0.000", n, total)
    sh.view_title(180, 282, "План на отм. 0.000", 400)
    v = View(45, 223, 400)
    draw_plan_small(sh, v)
    # fragment 1:100, axes 1–4
    sh.view_title(115, 207, "Фрагмент плана в осях 1–4, А–Б", 100)
    f = View(40, 30, 100)
    X2 = AX_X[3] + 1.0
    s = f.s
    t = 0.39
    # walls
    sh.rect(*f(0, 0), X2 * s, t * s, lw=1.0, fc="#aaa", hatch="////")
    sh.rect(*f(0, B - t), X2 * s, t * s, lw=1.0, fc="#aaa", hatch="////")
    sh.rect(*f(0, 0), t * s, B * s, lw=1.0, fc="#aaa", hatch="////")
    # windows in long walls (thin lines) and doors
    for k in (1, 2, 3):
        for (a, b, _) in bay_windows(k):
            for y in (0, B - t):
                sh.rect(*f(a, y), (b - a) * s, t * s, lw=0.4, fc="white")
                sh.line([f(a, y + t / 2), f(b, y + t / 2)], lw=0.4)
    for (a, b) in END_WINS:
        sh.rect(*f(0, a), t * s, (b - a) * s, lw=0.4, fc="white")
        sh.line([f(t / 2, a), f(t / 2, b)], lw=0.4)
    # gate opening
    sh.rect(*f(0, GATE[0]), t * s, (GATE[1] - GATE[0]) * s, lw=0, fc="white", ec="white", z=3)
    sh.line([f(-0.1, GATE[0]), f(-0.1, GATE[1])], lw=1.2, c="#235")
    sh.text(*f(-0.9, 7.5), "ВР-1", 2.0, ha="center", va="center", rot=90)
    # columns
    for x in AX_X[:4]:
        for y in (0, B):
            p = f(x, y)
            cx = p[0] if x > 0 else p[0] + 1.0
            cy = p[1] + (1.0 if y == 0 else -1.0)
            sh.rect(cx - 1.0, cy - 1.0, 2.0, 2.0, lw=0.4, fc="k", z=4)
    for y in FACH_Y:
        p = f(0, y)
        sh.rect(p[0] + 0.5, p[1] - 0.7, 1.4, 1.4, lw=0.3, fc="k", z=4)
    # partitions in end bay (rooms)
    sh.rect(*f(AX_X[1] - 0.1, t), 0.12 * s, (B - 2 * t) * s, lw=0.6, fc="#aaa")
    for y in (GATE[0], GATE[1]):
        sh.rect(*f(t, y - 0.06), (AX_X[1] - t) * s, 0.12 * s, lw=0.6, fc="#aaa")
    # room doors
    for y in (GATE[0], GATE[1]):
        sh.rect(*f(2.0, y - 0.1), 0.9 * s, 0.2 * s, lw=0, fc="white", ec="white", z=3)
        sh.line([f(2.0, y), f(2.0, y + (0.9 if y == GATE[1] else -0.9))], lw=0.4)
    sh.rect(*f(AX_X[1] - 0.15, 6.9), 0.25 * s, 1.2 * s, lw=0, fc="white", ec="white", z=3)
    # passage / feeders / pens
    sh.rect(*f(AX_X[1], PASS_Y[0]), (X2 - AX_X[1]) * s, 3 * s, lw=0.3, fc="#eee")
    for y0 in (PASS_Y[0] - FEED, PASS_Y[1]):
        sh.rect(*f(AX_X[1], y0), (X2 - AX_X[1]) * s, FEED * s, lw=0.5, fc="#d9c8a0")
    for x in AX_X[2:4]:
        sh.line([f(x, t), f(x, PASS_Y[0] - FEED)], lw=0.6, ls=(0, (4, 1.5)))
        sh.line([f(x, PASS_Y[1] + FEED), f(x, B - t)], lw=0.6, ls=(0, (4, 1.5)))
    # pen gates into passage (one per pen, swing)
    for k in (2, 3):
        c = (AX_X[k - 1] + AX_X[k]) / 2
        for y in (PASS_Y[0] - FEED, PASS_Y[1] + FEED):
            pass
    # labels
    sh.text(*f(2.25, 2.8), "1", 3, ha="center", va="center")
    sh.text(*f(2.25, 12.2), "2", 3, ha="center", va="center")
    sh.text(*f(2.25, 7.5), "3", 3, ha="center", va="center")
    for k, lab in ((2, "4"), (3, "4")):
        c = (AX_X[k - 1] + AX_X[k]) / 2
        sh.text(*f(c, 2.7), lab, 3, ha="center", va="center")
        sh.text(*f(c, 12.3), lab, 3, ha="center", va="center")
    sh.text(*f(10.5, 7.5), "5", 3, ha="center", va="center")
    sh.text(*f(10.5, 5.7), "кормушка", 1.8, ha="center", va="center")
    sh.text(*f(10.5, 9.3), "кормушка", 1.8, ha="center", va="center")
    # side doors in bay 4 are outside fragment; axes bubbles
    for i in range(4):
        x = AX_X[i]
        p = f(x, B)
        sh.line([f(x, -1.0), (p[0], p[1] + 7)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] + 10, str(i + 1), 3)
    for name, y in AX_Y.items():
        p = f(0, y)
        sh.line([(p[0] - 14, p[1]), f(X2, y)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0] - 17, p[1], name, 3)
    xs = [f(x, 0)[0] for x in AX_X[:4]]
    sh.hchain(xs, f(0, 0)[1] - 7, [mm(AX_X[i + 1] - AX_X[i]) for i in range(3)], ext_from=f(0, 0)[1], size=2.2)
    ys = [f(0, y)[1] for y in (0, PASS_Y[0] - FEED, PASS_Y[0], PASS_Y[1], PASS_Y[1] + FEED, B)]
    sh.vchain(ys, f(X2, 0)[0] + 8, [mm(5.4), "600", "3000", "600", mm(5.4)], ext_from=f(X2, 0)[0], size=2.0)
    sh.vchain([ys[0], ys[-1]], f(X2, 0)[0] + 15, ["15000"], size=2.2)
    # break line
    xb = f(X2, 0)[0]
    sh.line([(xb, f(0, -0.5)[1]), (xb, f(0, B + 0.5)[1])], lw=0.4, ls=(0, (6, 2)))

    # explication
    sh.view_title(320, 207, "Экспликация помещений")
    rows = [["№", "Наименование", "Площадь, м²"],
            ["1", "Ветеринарный пункт (2 шт.)", f"{2 * 4.1 * 5.3:.1f}"],
            ["2", "Инвентарная / кормовая (2 шт.)", f"{2 * 4.1 * 5.3:.1f}"],
            ["3", "Тамбур-проезд у ворот (2 шт.)", f"{2 * 4.1 * 3.6:.1f}"],
            ["4", "Загон-секция 6,0×5,4 м (36 шт.)", f"{Q['pens']:.1f}"],
            ["5", "Кормовой проход 3,0 м с кормушками", f"{(AX_X[-2] - AX_X[1]) * 4.2:.1f}"]]
    sh.table(250, 200, [10, 100, 30], rows, h=7)
    sh.text(250, 140, "Условные обозначения:", 2.4, bold=True)
    sh.rect(250, 130, 10, 4, fc="#aaa", hatch="////")
    sh.text(263, 130.5, "кладка из бетонных блоков 390 мм", 2.2)
    sh.rect(250, 122, 10, 4, fc="#d9c8a0")
    sh.text(263, 122.5, "кормушка (кормовой стол) h=500 мм", 2.2)
    sh.line([(250, 116), (260, 116)], lw=0.6, ls=(0, (4, 1.5)))
    sh.text(263, 114.5, "металлическое ограждение секций h=1200 мм", 2.2)
    sh.rect(252, 106, 2, 2, fc="k")
    sh.text(263, 105.5, "колонна каркаса 20К1", 2.2)
    sh.text(250, 92, "Двери в продольных стенах (ДН-1) — в пролётах осей 4–5, 8–9,", 2.2)
    sh.text(250, 87, "13–14, 17–18 по осям А и Б (всего 8 шт.).", 2.2)
    sh.text(250, 80, "Ворота ВР-1 3600×3000 — в торцах по осям 1 и 21.", 2.2)
    sh.text(250, 73, "Секции и подсобные помещения в осях 20–21 — зеркально.", 2.2)
    sh.save()


def elev_long(sh, v, mirror=False):
    """Продольный фасад. mirror=True — фасад 21–1 (вид со стороны оси Б)."""
    s = v.s

    def X(x):
        return L - x if mirror else x

    def p(x, y):
        return v(X(x), y)

    # plinth blocks
    sh.poly(v.pts([(0, 0), (L, 0), (L, PLINTH), (0, PLINTH)]), lw=0.6, fc="#c9c9c9", hatch="---")
    # panel band
    sh.poly(v.pts([(0, PLINTH), (L, PLINTH), (L, EAVE), (0, EAVE)]), lw=0.6, fc="#eef1f5")
    # main roof edge (fascia)
    sh.poly(v.pts([(-OVH, EAVE - 0.08), (L + OVH, EAVE - 0.08), (L + OVH, EAVE + 0.15), (-OVH, EAVE + 0.15)]),
            lw=0.6, fc="#2f4f7f")
    # roof slope seen in elevation (up to lantern)
    sh.poly(v.pts([(-OVH, EAVE + 0.15), (L + OVH, EAVE + 0.15), (L + OVH, ROOF_MID), (-OVH, ROOF_MID)]),
            lw=0.5, fc="#d0d6de")
    # lantern
    sh.poly(v.pts([(0, ROOF_MID), (L, ROOF_MID), (L, LANT_EAVE), (0, LANT_EAVE)]), lw=0.6, fc="#eef1f5")
    sh.poly(v.pts([(-0.3, LANT_EAVE - 0.05), (L + 0.3, LANT_EAVE - 0.05), (L + 0.3, RIDGE), (-0.3, RIDGE)]),
            lw=0.6, fc="#2f4f7f")
    # windows
    for k in range(1, NAX):
        for (a, b, _) in bay_windows(k):
            x1, x2 = sorted((X(a), X(b)))
            sh.rect(*v(x1, WIN_B), (x2 - x1) * s, (WIN_T - WIN_B) * s, lw=0.5, fc="#9fc3e6", ec="#1d3c66")
            sh.line([v((x1 + x2) / 2, WIN_B), v((x1 + x2) / 2, WIN_T)], lw=0.3, c="#1d3c66")
        for (a, b) in lantern_windows(k):
            x1, x2 = sorted((X(a), X(b)))
            sh.rect(*v(x1, 5.1), (x2 - x1) * s, 0.9 * s, lw=0.5, fc="#9fc3e6", ec="#1d3c66")
    for k in DOOR_BAYS:
        a, b = door(k)
        x1, x2 = sorted((X(a), X(b)))
        sh.rect(*v(x1, 0), 1.2 * s, 2.1 * s, lw=0.6, fc="#f4f4f4", z=3)
        sh.line([v((x1 + x2) / 2, 0), v((x1 + x2) / 2, 2.1)], lw=0.3)
    # ground
    sh.line([v(-2, 0), v(L + 2, 0)], lw=1.4)
    # axes
    for i, x in enumerate(AX_X):
        xx = X(x)
        sh.line([v(xx, 0), (v(xx, 0)[0], v(xx, 0)[1] - 6)], lw=0.2, ls=(0, (8, 2, 1, 2)))
    return X


def sheet_facades_long(pdf, n, total):
    sh = Sheet(pdf, "Фасады 1–21, 21–1", n, total)
    for row, (title, mirror) in enumerate((("Фасад 1–21 (по оси А)", False), ("Фасад 21–1 (по оси Б)", True))):
        sh.view_title(200, 282 - row * 112, title, 200)
        for half in (0, 1):
            x_lo = 0 if half == 0 else 58.5
            yb = 236 - row * 112 - half * 50
            v = View(45 - x_lo * 5, yb, 200)
            # clip region
            clip = Rectangle((v(x_lo - 0.5, 0)[0], yb - 15), 58.5 * 5 + 5 + (2 if half else 0), 50, transform=sh.ax.transData)
            n0 = len(sh.ax.patches)
            l0 = len(sh.ax.lines)
            t0 = len(sh.ax.texts)
            X = elev_long(sh, v, mirror)
            ax_ids = list(range(NAX)) if not mirror else list(range(NAX))
            for i, x in enumerate(AX_X):
                xx = X(x)
                if x_lo - 0.01 <= xx <= x_lo + 58.5 + 0.01:
                    sh.bubble(v(xx, 0)[0], v(xx, 0)[1] - 8.5, str(i + 1), 2.5)
            for art in sh.ax.patches[n0:] + sh.ax.lines[l0:] + sh.ax.texts[t0:]:
                art.set_clip_path(clip)
            # break lines
            for xx in ((x_lo + 58.5,) if half == 0 else (x_lo,)):
                pb = v(xx, 0)
                sh.line([(pb[0], pb[1] - 2), (pb[0], v(0, RIDGE)[1] + 2)], lw=0.5, ls=(0, (6, 2)))
            # levels
            xr = v(x_lo + 58.5, 0)[0] + 3 if half == 1 else v(x_lo, 0)[0] - 3
            for val, yy in (("±0.000", 0), ("+1.200", PLINTH), ("+3.600", EAVE), ("+6.500", RIDGE)):
                if half == 1:
                    sh.level(xr + 1, v(0, yy)[1], val, right=True, size=1.8)
                else:
                    sh.level(xr - 1, v(0, yy)[1], val, right=False, size=1.8)
    sh.text(25, 68, "Масштаб фасадов 1:200. Фасад показан двумя частями с разрывом.", 2.0)
    sh.save()


def elev_end(sh, v, title_side="А–Б"):
    s = v.s
    sh.poly(v.pts(section_poly()), lw=0.8, fc="#eef1f5")
    sh.poly(v.pts([(0, 0), (B, 0), (B, PLINTH), (0, PLINTH)]), lw=0.6, fc="#c9c9c9", hatch="---")
    # roof edges
    rp = roof_profile()
    sh.line(v.pts(rp[:4]), lw=2.2, c="#2f4f7f")
    sh.line(v.pts(rp[5:]), lw=2.2, c="#2f4f7f")
    sh.line(v.pts([(5.7, LANT_EAVE - 0.06), (7.5, RIDGE + 0.05), (9.3, LANT_EAVE - 0.06)]), lw=2.4, c="#2f4f7f")
    # lantern windows in gable
    sh.rect(*v(6.3, 5.0), 2.4 * s, 0.9 * s, lw=0.5, fc="#9fc3e6", ec="#1d3c66")
    sh.line([v(7.5, 5.0), v(7.5, 5.9)], lw=0.3, c="#1d3c66")
    for a, b in END_WINS:
        sh.rect(*v(a, WIN_B), (b - a) * s, 1.2 * s, lw=0.5, fc="#9fc3e6", ec="#1d3c66")
        sh.line([v((a + b) / 2, WIN_B), v((a + b) / 2, WIN_T)], lw=0.3, c="#1d3c66")
    g1, g2, gh = GATE
    sh.rect(*v(g1, 0), (g2 - g1) * s, gh * s, lw=0.7, fc="#2e6e6a", z=3)
    sh.line([v(7.5, 0), v(7.5, gh)], lw=0.5, z=4)
    for yy in [0.5 * i for i in range(1, 6)]:
        sh.line([v(g1, yy), v(g2, yy)], lw=0.2, c="#cde", z=4)
    sh.line([v(-1.5, 0), v(B + 1.5, 0)], lw=1.4)
    # downpipes
    for y in (0.15, B - 0.15):
        sh.line([v(y, EAVE - 0.2), v(y, 0.2)], lw=0.8, c="#666")


def sheet_facades_end(pdf, n, total):
    sh = Sheet(pdf, "Фасады А–Б, Б–А. Фрагмент", n, total)
    for i, (title, labs) in enumerate((("Фасад А–Б (по оси 1)", ("А", "Б")), ("Фасад Б–А (по оси 21)", ("Б", "А")))):
        x0 = 45 + i * 190
        v = View(x0, 190, 100)
        sh.view_title(x0 + 75, 275, title, 100)
        elev_end(sh, v)
        for lab, y in zip(labs, (0, B)):
            p = v(y, 0)
            sh.line([p, (p[0], p[1] - 8)], lw=0.2, ls=(0, (8, 2, 1, 2)))
            sh.bubble(p[0], p[1] - 11, lab, 3)
        ys = [v(0, z)[1] for z in (0, PLINTH, WIN_T, EAVE, ROOF_MID, LANT_EAVE, RIDGE)]
        sh.vchain(ys, v(B, 0)[0] + 9, ["1200", "1200", "1200", "1300", "1300", "300"], ext_from=v(B, 0)[0], size=1.8)
        for val, z in (("±0.000", 0), ("+1.200", PLINTH), ("+3.000", GATE[2]), ("+3.600", EAVE),
                       ("+6.500", RIDGE)):
            sh.level(v(0, 0)[0] - 4, v(0, z)[1], val, right=False, size=1.8)
        sh.hchain([v(y, 0)[0] for y in (0, GATE[0], GATE[1], B)], v(0, 0)[1] - 16,
                  ["5700", "3600", "5700"], size=1.8)
    # fragment of facade 1–4
    sh.view_title(120, 140, "Фрагмент фасада 1–21 в осях 1–4", 100)
    v = View(45, 72, 100)
    n0, l0 = len(sh.ax.patches), len(sh.ax.lines)
    elev_long(sh, v)
    clip = Rectangle((v(-0.6, 0)[0], 60), (AX_X[3] + 2.2) * 10, 85, transform=sh.ax.transData)
    for art in sh.ax.patches[n0:] + sh.ax.lines[l0:]:
        art.set_clip_path(clip)
    for i in range(4):
        p = v(AX_X[i], 0)
        sh.bubble(p[0], p[1] - 9, str(i + 1), 3)
    sh.hchain([v(x, 0)[0] for x in AX_X[:4]], v(0, 0)[1] - 15, ["4500", "6000", "6000"], size=1.8)
    sh.text(v(4.5 + 3, 0)[0], v(0, 1.8)[1], "ОК-1", 1.8, ha="center")
    sh.text(v(4.5 + 3, 0)[0], v(0, 5.25)[1], "ОК-3", 1.8, ha="center")
    sh.text(250, 125, "Цветовое решение:", 2.4, bold=True)
    for i, (c, t) in enumerate((("#c9c9c9", "Цоколь — бетонный блок, натуральный серый"),
                                ("#eef1f5", "Сэндвич-панели — RAL 9002 (серо-белый)"),
                                ("#2f4f7f", "Кровля, нащельники, рамы окон — RAL 5011"),
                                ("#2e6e6a", "Ворота — RAL 6004 (сине-зелёный)"))):
        sh.rect(250, 115 - i * 8, 10, 5, fc=c)
        sh.text(263, 116 - i * 8, t, 2.2)
    sh.save()


def sheet_section(pdf, n, total):
    sh = Sheet(pdf, "Разрез 1–1", n, total)
    sh.view_title(200, 282, "Разрез 1–1", 50)
    v = View(55, 125, 50)
    s = v.s
    # ground & foundations
    sh.line([v(-2.5, 0), v(B + 2.5, 0)], lw=0.4)
    for y in (0, B):
        yy = y - 0.6 if y == B else y - 0.9
        # column footing
        sh.poly(v.pts([(y - 0.75, F_COL), (y + 0.75, F_COL), (y + 0.75, F_COL + 0.4), (y + 0.3, F_COL + 0.4),
                       (y + 0.3, -0.05), (y - 0.3, -0.05), (y - 0.3, F_COL + 0.4), (y - 0.75, F_COL + 0.4)]),
                lw=0.7, fc="#ddd", hatch="..")
        sh.poly(v.pts([(y - 0.85, F_COL - 0.1), (y + 0.85, F_COL - 0.1), (y + 0.85, F_COL), (y - 0.85, F_COL)]),
                lw=0.4, fc="#eee")
    # plinth walls
    for y0 in (0, B - 0.39):
        sh.rect(*v(y0, 0), 0.39 * s, PLINTH * s, lw=0.8, fc="#bbb", hatch="////")
        sh.rect(*v(y0 + (0 if y0 == 0 else 0.29), WIN_T), 0.1 * s, (EAVE - WIN_T) * s, lw=0.6, fc="#f3e7b5")
        sh.rect(*v(y0 + (0 if y0 == 0 else 0.29), WIN_B), 0.1 * s, (WIN_T - WIN_B) * s, lw=0.5, fc="#9fc3e6")
    # columns
    for y in (0, B):
        y1 = 0.1 if y == 0 else B - 0.3
        sh.rect(*v(y1, -0.05), 0.2 * s, (EAVE + (0 if True else 0)) * s, lw=0.8, fc="#556")
    # rafters
    rafter = [(0.1, EAVE - 0.05), (6, ROOF_MID - 0.05), (9, ROOF_MID - 0.05), (B - 0.1, EAVE - 0.05)]
    sh.line(v.pts(rafter), lw=3.2, c="#556")
    # lantern posts & roof
    for y in LANT_Y:
        sh.line([v(y, ROOF_MID - 0.05), v(y, LANT_EAVE)], lw=2.0, c="#556")
        sh.rect(*v(y - 0.05, 5.1), 0.1 * s, 0.9 * s, lw=0.4, fc="#9fc3e6")
    sh.line(v.pts([(6, LANT_EAVE), (7.5, RIDGE - 0.05), (9, LANT_EAVE)]), lw=2.2, c="#556")
    # roofing
    rp = roof_profile()
    sh.line(v.pts(rp[:3]), lw=1.2, c="#2f4f7f")
    sh.line(v.pts(rp[6:]), lw=1.2, c="#2f4f7f")
    sh.line(v.pts([(5.7, LANT_EAVE - 0.06), (7.5, RIDGE + 0.05), (9.3, LANT_EAVE - 0.06)]), lw=1.2, c="#2f4f7f")
    sh.line([v(6, ROOF_MID + 0.02), v(6, LANT_EAVE)], lw=0.8, c="#2f4f7f")
    sh.line([v(9, ROOF_MID + 0.02), v(9, LANT_EAVE)], lw=0.8, c="#2f4f7f")
    # purlins
    import math
    for side in (0, 1):
        for i in range(5):
            t = (i + 0.5) / 5
            y = 6 * t if side == 0 else B - 6 * t
            z = EAVE + 1.3 * t
            p = v(y, z)
            sh.rect(p[0] - 1.6, p[1], 3.2, 3.2, lw=0.4, fc="#889")
    # floor
    sh.rect(*v(PASS_Y[0], -0.3), 3 * s, 0.3 * s, lw=0.5, fc="#ccc", hatch="..")
    for y0 in (0.39, PASS_Y[1] + FEED):
        sh.rect(*v(y0, -0.25), (PASS_Y[0] - FEED - 0.39) * s, 0.2 * s, lw=0.3, fc="#e8dcc0", hatch="--")
    # feeders
    for y0 in (PASS_Y[0] - FEED, PASS_Y[1]):
        sh.poly(v.pts([(y0, 0), (y0 + FEED, 0), (y0 + FEED, 0.5), (y0, 0.5)]), lw=0.6, fc="#d9c8a0")
    for y in (PASS_Y[0] - FEED, PASS_Y[1] + FEED):
        sh.line([v(y, 0.5), v(y, 1.2)], lw=0.8)
        sh.line([v(y - 0.05, 1.2), v(y + 0.05, 1.2)], lw=0.8)
    # sheep silhouettes (simple)
    for y in (2.0, 3.6, 11.2, 12.8):
        sh.ax.add_patch(matplotlib.patches.Ellipse(v(y, 0.6), 0.9 * s, 0.5 * s, fc="#f1eee4", ec="#888", lw=0.4, zorder=3))
    # axes
    for lab, y in AX_Y.items():
        p = v(y, F_COL - 0.1)
        sh.line([v(y, RIDGE + 0.3), (p[0], p[1] - 6)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] - 10, lab, 3.5)
    sh.hchain([v(y, 0)[0] for y in (0, PASS_Y[0] - FEED, PASS_Y[0], PASS_Y[1], PASS_Y[1] + FEED, B)],
              v(0, F_COL)[1] - 10, ["5400", "600", "3000", "600", "5400"], size=2.2)
    sh.hchain([v(y, 0)[0] for y in (0, 6, 9, B)], v(0, RIDGE)[1] + 12,
              ["6000", "3000", "6000"], ext_from=v(0, RIDGE)[1] + 3, size=2.2)
    sh.hchain([v(0, 0)[0], v(B, 0)[0]], v(0, F_COL)[1] - 17, ["15000"], size=2.4)
    # levels
    xr = v(B, 0)[0] + 18
    for val, z in (("+6.500", RIDGE), ("+6.200", LANT_EAVE), ("+4.900", ROOF_MID), ("+3.600", EAVE),
                   ("+2.400", WIN_T), ("+1.200", PLINTH), ("±0.000", 0), ("−0.150", -0.15), ("−1.800", F_COL)):
        sh.level(xr, v(0, z)[1], val, right=True, size=2.0)
        sh.line([(v(B, 0)[0] + 1, v(0, z)[1]), (xr, v(0, z)[1])], lw=0.15)
    sh.text(v(3, 4.3)[0], v(3, 4.3)[1] + 6, "i ≈ 22 % (12°)", 2.2, ha="center", rot=12)
    # layer callouts
    notes = [
        ("Кровля:", ["— профлист НС35-1000-0,7", "— прогоны 16П шаг ~1,2 м", "— ригель 25Б1"]),
        ("Стена:", ["— сэндвич-панель 100 мм", "— окно ПВХ ОК-1 (+1.200…+2.400)", "— блок бетонный 390 мм до +1.200"]),
        ("Пол прохода:", ["— бетон C12/15 150 мм", "— щебень фр. 20–40, 150 мм", "— уплотнённый грунт"]),
        ("Пол загона:", ["— глинобетон / утрамб. грунт 200 мм", "— уклон 2 % к лоткам", "— подстилка (солома)"]),
    ]
    for i, (h, ls) in enumerate(notes):
        x = 28 + i * 50
        y = 50
        sh.text(x, y, h, 2.4, bold=True)
        for j, l in enumerate(ls):
            sh.text(x, y - 4.5 - j * 4.2, l, 2.0)
    sh.save()


def sheet_foundations(pdf, n, total):
    sh = Sheet(pdf, "План фундаментов. Сечения", n, total)
    sh.view_title(180, 282, "План фундаментов", 400)
    v = View(45, 222, 400)
    s = v.s
    for (x1, y1, x2, y2) in [(0, -0.05, L, 0.35), (0, B - 0.35, L, B + 0.05), (-0.05, 0, 0.35, B), (L - 0.35, 0, L + 0.05, B)]:
        sh.rect(*v(x1, y1), (x2 - x1) * s, (y2 - y1) * s, lw=0.4, fc="#ccc")
    for x in AX_X:
        for y in (0, B):
            p = v(x, y)
            sh.rect(p[0] - 0.75 * s, p[1] - 0.75 * s, 1.5 * s, 1.5 * s, lw=0.5, fc="white")
    for x in (0, L):
        for y in FACH_Y:
            p = v(x, y)
            sh.rect(p[0] - 0.5 * s, p[1] - 0.5 * s, s, s, lw=0.5, fc="white")
    for i, x in enumerate(AX_X):
        p = v(x, B)
        sh.line([v(x, -1), (p[0], p[1] + 9)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] + 11.2, str(i + 1), 2.2)
    for name, y in AX_Y.items():
        p = v(0, y)
        sh.line([(p[0] - 9, p[1]), v(L, y)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0] - 11.2, p[1], name, 2.2)
    sh.text(*v(AX_X[5], 2.5), "Ф1", 1.8)
    sh.text(*v(1.2, 3.2), "Ф2", 1.8)
    sh.text(*v(AX_X[8] + 0.5, 0.9), "ЛФ-1", 1.8)
    sh.hchain([v(0, 0)[0], v(L, 0)[0]], v(0, 0)[1] - 8, ["117000"], ext_from=v(0, 0)[1], size=2.0)

    # section Ф1 1:50 (столбчатый)
    sh.view_title(75, 190, "Фундамент Ф1 (под колонну)", 50)
    f = View(75, 150, 50)
    fs = f.s
    sh.poly(f.pts([(-0.85, F_COL - 0.1), (0.85, F_COL - 0.1), (0.85, F_COL), (-0.85, F_COL)]), lw=0.4, fc="#eee")
    sh.poly(f.pts([(-0.75, F_COL), (0.75, F_COL), (0.75, F_COL + 0.4), (0.3, F_COL + 0.4), (0.3, -0.05),
                   (-0.3, -0.05), (-0.3, F_COL + 0.4), (-0.75, F_COL + 0.4)]), lw=0.8, fc="#ddd", hatch="..")
    sh.rect(*f(-0.2, -0.05), 0.4 * fs, 0.02 * fs, lw=0.6, fc="k")
    sh.rect(*f(-0.1, -0.03), 0.2 * fs, 0.8 * fs, lw=0.6, fc="#556")
    sh.line([f(-1.3, 0), f(1.3, 0)], lw=0.4)
    sh.text(*f(0.15, 0.3), "К1 (20К1)", 2.0)
    sh.text(*f(0.35, -0.04), "опорная пл. t=20, 4 болта М20", 1.8)
    sh.vchain([f(0, z)[1] for z in (F_COL - 0.1, F_COL, F_COL + 0.4, -0.05)], f(-0.85, 0)[0] - 6,
              ["100", "400", "1350"], ext_from=f(-0.75, 0)[0], size=1.8)
    sh.hchain([f(x, 0)[0] for x in (-0.75, -0.3, 0.3, 0.75)], f(0, F_COL)[1] - 10, ["450", "600", "450"], size=1.8)
    sh.level(f(0.75, 0)[0] + 3, f(0, F_COL)[1], "−1.800", size=1.8)
    sh.level(f(-0.85, 0)[0] - 3, f(0, 0)[1], "±0.000", right=False, size=1.8)
    sh.text(30, 88, "Бетон C16/20 W4 F150, арматура A500C,", 2.0)
    sh.text(30, 83, "подошва: сетка Ø12 шаг 200; подколонник: 8Ø16, хомуты Ø8 ш.200.", 2.0)
    sh.text(30, 78, "Подготовка — бетон C8/10 100 мм.", 2.0)

    # strip section 1:25
    sh.view_title(185, 190, "Сечение ленты ЛФ-1 со стеной", 25)
    g = View(180, 128, 25)
    gs = g.s
    sh.rect(*g(-0.25, F_WALL - 0.1), 0.9 * gs, 0.1 * gs, lw=0.4, fc="#eee")
    sh.rect(*g(-0.2, F_WALL), 0.4 * gs + 0.4 * gs - 0.4 * gs + 0.0, 0, lw=0)
    sh.rect(*g(-0.005, F_WALL), 0.4 * gs, (abs(F_WALL) - 0.05) * gs, lw=0.8, fc="#ddd", hatch="..")
    sh.rect(*g(0.0, -0.05), 0.39 * gs, 0.05 * gs, lw=0.4, fc="#333")
    sh.rect(*g(0.0, 0.0), 0.39 * gs, (PLINTH - 0.0) * gs, lw=0.8, fc="#bbb", hatch="////")
    sh.line([g(-0.6, -0.15), g(0, -0.15)], lw=0.4)
    sh.line([g(0.39, 0), g(1.0, 0)], lw=0.4)
    sh.poly(g.pts([(-0.6, -0.15), (0, -0.15), (0, -0.25), (-0.6, -0.2)]), lw=0.3, fc="#ccc")
    sh.text(*g(-0.6, -0.05), "отмостка 1000", 1.8)
    sh.text(*g(0.42, 0.6), "блок 390", 1.8)
    sh.text(*g(0.42, -0.08), "гидроизоляция 2 сл.", 1.8)
    sh.vchain([g(0, z)[1] for z in (F_WALL, -0.05, PLINTH)], g(-0.3, 0)[0] - 3, ["1150", "1250"],
              ext_from=g(0, 0)[0], size=1.8)
    sh.hchain([g(x, 0)[0] for x in (0, 0.4)], g(0, F_WALL)[1] - 9, ["400"], size=1.8)
    sh.level(g(0.4, 0)[0] + 4, g(0, F_WALL)[1], "−1.200", size=1.8)

    sh.view_title(330, 190, "Спецификация фундаментов")
    rows = [["Марка", "Наименование", "Кол.", "Бетон, м³"],
            ["Ф1", "Столбчатый 1500×1500, h=1800", f"{Q['f1']}", f"{Q['f1'] * (1.5 * 1.5 * 0.4 + 0.6 * 0.6 * 1.4):.1f}"],
            ["Ф2", "Столбчатый 1000×1000 (фахверк)", f"{Q['f2']}", f"{Q['f2'] * (0.3 + 0.16 * 0.9):.1f}"],
            ["ЛФ-1", "Лента 400×1150, п.м", f"{2 * (L + B):.0f}", f"{Q['conc_strip']:.1f}"],
            ["", "Бетонная подготовка C8/10", "—", f"{(Q['f1'] * 1.7 ** 2 + Q['f2'] * 1.2 ** 2 + 2 * (L + B) * 0.6) * 0.1:.1f}"]]
    sh.table(255, 184, [16, 70, 16, 22], rows, h=7)
    sh.text(255, 140, "Глубину заложения уточнить по данным изысканий", 2.0, c="#a00")
    sh.text(255, 135, "и нормативной глубине промерзания (СП РК 5.01-102).", 2.0, c="#a00")
    sh.save()


def sheet_frame(pdf, n, total):
    sh = Sheet(pdf, "Схема каркаса. План кровли", n, total)
    sh.view_title(180, 282, "План кровли", 400)
    v = View(45, 228, 400)
    s = v.s
    sh.rect(*v(-OVH, -OVH), (L + 2 * OVH) * s, (B + 2 * OVH) * s, lw=0.7, fc="#dfe4ea")
    sh.rect(*v(-0.3, 5.7), (L + 0.6) * s, 3.6 * s, lw=0.7, fc="#b9c5d3")
    sh.line([v(-0.3, 7.5), v(L + 0.3, 7.5)], lw=0.6)
    for y, d in ((2.5, -1), (12.5, 1)):
        p = v(L / 2, y)
        sh.ax.annotate("", xy=(p[0], p[1] + d * 3 * -1), xytext=(p[0], p[1] + d * 3),
                       arrowprops=dict(arrowstyle="->", lw=0.5))
        sh.text(p[0] + 2, p[1] - 1, "i=22%", 1.8)
    sh.text(*v(L / 2 + 6, 7.8), "фонарь, конёк +6.500", 1.8)
    for x in (10, 40, 77, 107):
        for y in (-OVH, B + OVH):
            p = v(x, y)
            sh.ax.add_patch(Circle(p, 0.8, fc="white", ec="k", lw=0.4, zorder=4))
    sh.text(*v(108, -2.6), "водосточные воронки/трубы Ø100 — 8 шт.", 1.8)
    for i, x in enumerate(AX_X):
        p = v(x, B)
        sh.line([v(x, -0.5), (p[0], p[1] + 8)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] + 10.2, str(i + 1), 2.2)

    # framing scheme
    sh.view_title(180, 202, "Схема расположения элементов каркаса (план по колоннам)", 400)
    w = View(45, 150, 400)
    for x in AX_X:
        sh.line([w(x, 0), w(x, B)], lw=1.0, c="#334")
        for y in (0, B):
            p = w(x, y)
            sh.rect(p[0] - 0.7, p[1] - 0.7, 1.4, 1.4, fc="k")
    for y in (0, B, 6, 9):
        sh.line([w(0, y), w(L, y)], lw=0.4, c="#334")
    # bracing in bays 2 and 19, 10
    for k in (2, 11, 19):
        a, b = AX_X[k - 1], AX_X[k]
        for y0, y1 in ((0, 6), (9, B)):
            sh.line([w(a, y0), w(b, y1)], lw=0.4, c="#a33")
            sh.line([w(a, y1), w(b, y0)], lw=0.4, c="#a33")
    for i, x in enumerate(AX_X):
        p = w(x, B)
        sh.bubble(p[0], p[1] + 4, str(i + 1), 2.2)
    sh.text(45, 140, "— рамы Р1 (колонны К1 + ригель Б1) — 21 шт.;  — связи покрытия СВ-1 (уголок 75×6, крест) — в осях 2–3, 11–12, 19–20;", 2.0)
    sh.text(45, 135, "— вертикальные связи по колоннам СК-1 — в тех же шагах по осям А и Б;  — прогоны П1 (16П), распорки фонаря.", 2.0)

    # frame elevation 1:100
    sh.view_title(110, 122, "Рама Р1", 100)
    r = View(40, 50, 100)
    rs = r.s
    for y in (0, B):
        sh.rect(*r(y - 0.1, 0), 0.2 * rs, EAVE * rs, lw=0.7, fc="#889")
    sh.line(r.pts([(0, EAVE), (6, ROOF_MID), (9, ROOF_MID), (B, EAVE)]), lw=2.6, c="#334")
    for y in LANT_Y:
        sh.line([r(y, ROOF_MID), r(y, LANT_EAVE)], lw=1.8, c="#334")
    sh.line(r.pts([(6, LANT_EAVE), (7.5, RIDGE), (9, LANT_EAVE)]), lw=1.8, c="#334")
    sh.line([r(-1.5, 0), r(B + 1.5, 0)], lw=1.0)
    sh.text(*r(3, 4.6), "Б1 25Б1", 1.8, rot=12)
    sh.text(*r(-0.3, 1.8), "К1 20К1", 1.8, ha="right", rot=90)
    sh.text(*r(6.2, 5.3), "С1", 1.8)
    sh.hchain([r(y, 0)[0] for y in (0, 6, 9, B)], r(0, 0)[1] - 7, ["6000", "3000", "6000"], size=1.8)
    sh.text(200, 120, "Ведомость элементов каркаса", 3.0, bold=True)
    rows = [["Марка", "Сечение", "Кол.", "Длина, м", "Масса, т"],
            ["К1", "20К1 (41,5 кг/м)", "42", "4,2", f"{42 * 4.2 * 41.5 / 1000:.1f}"],
            ["Б1", "25Б1 (25,7 кг/м)", "42", "6,15", f"{42 * 6.15 * 25.7 / 1000:.1f}"],
            ["Б2", "20Б1 (21,3 кг/м), фонарь", "21", "3,0", f"{21 * 3 * 21.3 / 1000:.1f}"],
            ["С1", "Тр.кв. 100×4 стойка фонаря", "42", "1,3", f"{42 * 1.3 * 11.7 / 1000:.1f}"],
            ["С2", "Тр.кв. 100×4 стропило фонаря", "42", "1,55", f"{42 * 1.55 * 11.7 / 1000:.1f}"],
            ["П1", "16П прогоны (14,2 кг/м)", "—", f"{14 * 117:.0f}", f"{14 * 117 * 14.2 / 1000:.1f}"],
            ["ФС", "Тр.кв. 140×5 фахверк", "8", "4,8", f"{8 * 4.8 * 20.7 / 1000:.1f}"],
            ["СВ, СК", "Уголок 75×6 связи", "—", "~360", f"{360 * 6.89 / 1000:.1f}"]]
    sh.table(200, 115, [16, 62, 12, 18, 18], rows, h=5.6, size=1.9)
    sh.save()


def sheet_specs(pdf, n, total):
    sh = Sheet(pdf, "Ведомости проёмов и материалов", n, total)
    sh.view_title(110, 280, "Ведомость заполнения проёмов")
    rows = [["Марка", "Наименование", "Размер, мм", "Кол."],
            ["ОК-1", "Окно ПВХ, 2 створки (откидн.)", "2400×1200", f"{Q['ok1']}"],
            ["ОК-2", "Окно ПВХ, 1 створка", "1500×1200", f"{Q['ok2']}"],
            ["ОК-3", "Фрамуга фонаря ПВХ/алюм.", "1800×900", f"{Q['ok3']}"],
            ["ОК-4", "Окно фронтона фонаря", "2400×900", "2"],
            ["ДН-1", "Дверь мет. утеплённая наружная", "1200×2100", f"{Q['dv']}"],
            ["ДВ-1", "Дверь внутренняя мет.", "900×2100", "8"],
            ["ВР-1", "Ворота откатные/распашные, утепл.", "3600×3000", f"{Q['vr']}"]]
    sh.table(25, 272, [18, 90, 30, 20], rows, h=7)

    sh.view_title(305, 280, "Ведомость основных материалов (предварит.)")
    steel = (42 * 4.2 * 41.5 + 42 * 6.15 * 25.7 + 21 * 3 * 21.3 + 42 * 2.85 * 11.7 + 14 * 117 * 14.2
             + 8 * 4.8 * 20.7 + 360 * 6.89) / 1000
    rows = [["Наименование", "Ед.", "Кол-во"],
            ["Металлоконструкции каркаса, С255", "т", f"{steel:.1f}"],
            ["Профлист НС35-1000-0,7 (кровля)", "м²", f"{Q['roof'] * 1.1:.0f}"],
            ["Сэндвич-панель стеновая 100 мм", "м²", f"{Q['panel'] * 1.05:.0f}"],
            ["Блок бетонный 390×190×188", "м³", f"{Q['block']:.0f}"],
            ["Бетон C16/20 (фундаменты)", "м³", f"{Q['conc_f'] + Q['conc_strip']:.0f}"],
            ["Бетон C12/15 (пол прохода, кормушки)", "м³", f"{Q['floor'] * 0.15 + 2 * 108 * 0.3:.0f}"],
            ["Щебень фр. 20–40", "м³", f"{Q['floor'] * 0.15 + 2 * (L + B) * 0.15:.0f}"],
            ["Арматура A500C / A240", "т", f"{(Q['conc_f'] + Q['conc_strip']) * 0.08:.1f}"],
            ["Ограждения секций мет. h=1,2 м", "п.м", f"{2 * 18 * 5.4 + 2 * 108:.0f}"],
            ["Водосточная система Ø100", "п.м", f"{2 * L + 12 * 3.6:.0f}"],
            ["Фасонные элементы (коньки, отливы)", "п.м", f"{6 * L + 8 * 8:.0f}"],
            ["Отмостка бетонная 1000 мм", "м²", f"{2 * (L + B + 2):.0f}"]]
    sh.table(225, 272, [110, 18, 32], rows, h=6.6)

    sh.view_title(110, 195, "Схемы окон и ворот", 100)
    x = 30
    for mark, w, h in (("ОК-1", 2.4, 1.2), ("ОК-2", 1.5, 1.2), ("ОК-3", 1.8, 0.9), ("ДН-1", 1.2, 2.1),
                       ("ВР-1", 3.6, 3.0)):
        y0 = 145
        sh.rect(x, y0, w * 10, h * 10, lw=0.7, fc="#9fc3e6" if mark.startswith("ОК") else "#e5e5e5")
        if mark == "ОК-1":
            sh.line([(x + 12, y0), (x + 12, y0 + 12)], lw=0.5)
            sh.line([(x, y0 + 12), (x + 6, y0), (x + 12, y0 + 12)], lw=0.25, ls=(0, (2, 1)))
        if mark == "ВР-1":
            sh.line([(x + 18, y0), (x + 18, y0 + 30)], lw=0.5)
        sh.text(x + w * 5, y0 + h * 10 + 2, mark, 2.4, ha="center", bold=True)
        sh.text(x + w * 5, y0 - 4.5, f"{int(w * 1000)}×{int(h * 1000)}", 2.0, ha="center")
        x += w * 10 + 14
    sh.text(25, 80, "Примечания:", 2.4, bold=True)
    sh.text(25, 75, "1. Количества материалов определены укрупнённо и подлежат уточнению на стадии Р.", 2.1)
    sh.text(25, 70, "2. Масса металла приведена без учёта узловых деталей (+8–10 %).", 2.1)
    sh.text(25, 65, f"3. Площадь кровли ≈ {Q['roof']:.0f} м², стеновых панелей ≈ {Q['panel']:.0f} м² (без запаса).", 2.1)
    sh.save()


def main(out):
    names = ["Титульный лист", "Общие данные", "План на отм. 0.000. Фрагмент плана",
             "Фасады 1–21, 21–1", "Фасады А–Б, Б–А. Фрагмент фасада", "Разрез 1–1",
             "План фундаментов. Сечения", "План кровли. Схема каркаса", "Ведомости проёмов и материалов"]
    total = len(names)
    with PdfPages(out) as pdf:
        sheet_title(pdf, 1, total)
        sheet_general(pdf, 2, total, names)
        sheet_plan(pdf, 3, total)
        sheet_facades_long(pdf, 4, total)
        sheet_facades_end(pdf, 5, total)
        sheet_section(pdf, 6, total)
        sheet_foundations(pdf, 7, total)
        sheet_frame(pdf, 8, total)
        sheet_specs(pdf, 9, total)
        d = pdf.infodict()
        d["Title"] = PROJECT
    print("written", out, Q)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ovcharnya_117x15.pdf")
