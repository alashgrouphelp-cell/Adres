#!/usr/bin/env python3
"""Эскизный проект комплекса: 6 овчарен 117x15 м, бытовой корпус, склад кормов.

Usage: python3 complex.py OUT.pdf
"""
import sys

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Polygon

import drawings as dr
from drawings import Sheet, View

dr.CODE = "ОВК-6-ЭП"
dr.PROJECT = "Овцеводческий комплекс\n(6 овчарен, бытовой корпус, склад)"

# ------------------------------------------------------------------ генплан (м)
# Начало координат — юго-западный угол ограждения; X — на восток, Y — на север.
# Компоновка по референсам: два ряда по 3 овчарни по обе стороны центральной
# асфальтированной дороги, торцы с тамбурами и силосами обращены к дороге.
SITE = (235.0, 318.0)
BARN_L, BARN_B = 117.0, 15.0
BARN_X = [115.0, 150.0, 185.0]                       # разрыв между овчарнями 20 м
ROAD_C = (154.0, 162.0)                              # центральная дорога, Y
BARN_S_Y = (25.0, 142.0)                             # южный ряд, торец с тамбуром у Y = 142
BARN_N_Y = (174.0, 291.0)                            # северный ряд, торец с тамбуром у Y = 174
VEST = 6.0                                           # тамбур 6,0 x 4,6 м перед воротами
SILO_R = 1.3                                         # силос корма Ø2,6 м, 2 шт. на овчарню
PADDOCK = 8.0                                        # выгульная площадка вдоль восточной стены
BARNS = [(x, BARN_S_Y[0], "S") for x in BARN_X] + [(x, BARN_N_Y[0], "N") for x in BARN_X]
STAFF = (30.0, 172.0, 24.0, 12.0)                    # x, y, длина (вдоль X), ширина
STORE = (30.0, 124.0, 48.0, 18.0)                    # x, y, длина (X), ширина (Y); ворота — на север
KPP = (5.0, 164.0, 6.0, 4.0)
DEZ = (14.0, ROAD_C[0], 9.0, 8.0)                    # дезбарьер на въезде
PARK = (58.0, 164.0, 24.0, 6.0)                      # стоянка
ASPHALT = [  # x1, y1, x2, y2
    (0.0, ROAD_C[0], 222.0, ROAD_C[1]),   # центральная дорога (въезд с запада)
    (95.0, 10.0, 102.0, 305.0),           # западная кольцевая
    (215.0, 10.0, 222.0, 305.0),          # восточная кольцевая
    (95.0, 10.0, 222.0, 17.0),            # южная
    (95.0, 298.0, 222.0, 305.0),          # северная
    (30.0, 142.0, 78.0, ROAD_C[0]),       # площадка у ворот склада
    PARK[:2] + (PARK[0] + PARK[2], PARK[1] + PARK[3]),
]
for x in BARN_X:                          # площадки у тамбуров и подъезды к дальним торцам
    ASPHALT.append((x + 3.0, BARN_S_Y[1] + VEST, x + 12.0, ROAD_C[0]))
    ASPHALT.append((x + 3.0, ROAD_C[1], x + 12.0, BARN_N_Y[0] - VEST))
    ASPHALT.append((x + 4.5, 17.0, x + 10.5, BARN_S_Y[0]))
    ASPHALT.append((x + 4.5, BARN_N_Y[1], x + 10.5, 298.0))
ROADS = ASPHALT


def silos(x, y0, side):
    """Центры силосов у торца с тамбуром."""
    yc = BARN_S_Y[1] + 2.6 if side == "S" else BARN_N_Y[0] - 2.6
    return [(x + 2.2, yc), (x + 12.8, yc)]


def vestibule(x, side):
    if side == "S":
        return (x + 5.2, BARN_S_Y[1], 4.6, VEST)
    return (x + 5.2, BARN_N_Y[0] - VEST, 4.6, VEST)


# бытовой корпус 24 x 12: оси 1–5 (шаг 6) x А–В (6 + 6), коридор 1,8 м
SB_L, SB_B, SB_EAVE, SB_RIDGE = 24.0, 12.0, 3.3, 4.9
SB_ROOMS = [  # x1, x2, y1, y2, №, назначение
    (0.0, 6.0, 0.0, 5.1, 1, "Кабинет управляющего / зоотехника"),
    (6.0, 9.0, 0.0, 5.1, 2, "Тамбур, вход (чистая зона)"),
    (9.0, 15.0, 0.0, 5.1, 3, "Комната приёма пищи"),
    (15.0, 24.0, 0.0, 5.1, 4, "Комната отдыха / собраний"),
    (0.0, 4.5, 6.9, 12.0, 5, "Гардероб домашней одежды, муж."),
    (4.5, 7.5, 6.9, 12.0, 6, "Душевая, муж."),
    (7.5, 10.5, 6.9, 12.0, 7, "Санузлы"),
    (10.5, 13.5, 6.9, 12.0, 8, "Душевая, жен."),
    (13.5, 18.0, 6.9, 12.0, 9, "Гардероб домашней одежды, жен."),
    (18.0, 21.0, 6.9, 12.0, 10, "Ветпункт"),
    (21.0, 24.0, 6.9, 12.0, 11, "Гардероб спецодежды, дезкамера"),
    (0.0, 24.0, 5.1, 6.9, 12, "Коридор"),
]
SB_WINDOWS_S = [(1.5, 4.5), (10.5, 13.5), (16.5, 19.5), (20.5, 23.0)]   # по оси А
SB_WINDOWS_N = [(1.0, 3.0), (5.3, 6.7), (8.3, 9.7), (11.3, 12.7), (14.5, 17.0), (18.8, 20.2), (21.8, 23.2)]
SB_DOOR_IN = (7.0, 8.2)       # вход по оси А (из чистой зоны)
SB_DOOR_OUT = (5.4, 6.6)      # выход в торце по оси 5 (в производственную зону), по Y

# склад 48 x 18: оси 1–9 (шаг 6) x А–Б (18)
ST_L, ST_B, ST_EAVE, ST_RIDGE = 48.0, 18.0, 6.0, 7.2
ST_GATES_END = (7.0, 11.0, 4.5)            # в торцах, по Y (ширина 4 м)
ST_GATES_SIDE = [(9.0, 13.0), (33.0, 37.0)]  # по оси Б (к дороге), по X
ST_STRIP = (4.6, 5.4)                       # светопрозрачная лента (поликарбонат)


def site_q():
    barns = 6 * BARN_L * BARN_B
    staff = SB_L * SB_B
    store = ST_L * ST_B
    kpp = KPP[2] * KPP[3]
    vest = 6 * 4.6 * VEST
    build = barns + staff + store + kpp + vest
    import numpy as np
    g = np.zeros((int(SITE[1] * 2), int(SITE[0] * 2)), bool)   # объединение площадок, шаг 0,5 м
    for x1, y1, x2, y2 in ROADS:
        g[int(y1 * 2):int(y2 * 2), int(x1 * 2):int(x2 * 2)] = True
    roads = g.sum() / 4.0
    area = SITE[0] * SITE[1]
    paddock = 6 * PADDOCK * (BARN_L - 6)
    return dict(barns=barns, staff=staff, store=store, kpp=kpp, vest=vest, build=build, roads=roads, area=area,
                paddock=paddock, green=area - build - roads - paddock)


SQ = site_q()


# ------------------------------------------------------------------ helpers
def poly(sh, pts, **kw):
    sh.poly(pts, **kw)


def label_circle(sh, x, y, n, r=2.6):
    sh.ax.add_patch(Circle((x, y), r, fc="white", ec="k", lw=0.5, zorder=6))
    sh.text(x, y, str(n), r * 0.9, ha="center", va="center", z=7)


def north_arrow(sh, x, y):
    sh.poly([(x, y + 12), (x - 3, y), (x, y + 3), (x + 3, y)], lw=0.6, fc="k")
    sh.text(x, y + 13, "С", 3, ha="center", bold=True)


# ------------------------------------------------------------------ sheets
def sheet_title(pdf, n, total):
    sh = Sheet(pdf, "Титульный лист", n, total)
    sh.text(217, 250, "ЭСКИЗНЫЙ ПРОЕКТ", 7, ha="center", bold=True)
    sh.text(217, 228, "ОВЦЕВОДЧЕСКИЙ КОМПЛЕКС", 9, ha="center", bold=True)
    sh.text(217, 213, "6 овчарен 117 × 15 м в два ряда · бытовой корпус 24 × 12 м · склад кормов 48 × 18 м", 4, ha="center")
    sh.text(217, 203, f"Вместимость — до {6 * 1100:,} голов".replace(",", " ")
            + f" · площадь участка {SQ['area'] / 10000:.1f} га", 4, ha="center")
    sh.text(217, 185, "Раздел: Генеральный план, АР, КР (бытовой корпус и склад)", 4, ha="center")
    sh.text(217, 168, dr.CODE, 6, ha="center", bold=True)
    sh.text(217, 178, "Овчарни — по проекту ОВ-117/15-ЭП", 3.2, ha="center")
    sh.text(217, 164, "", 1)
    v = View(182.5, 72, 3500)
    sh.rect(*v(0, 0), SITE[0] * v.s, SITE[1] * v.s, lw=0.6, fc="#f4f6ef")
    sh.rect(*v(0, ROAD_C[0]), 222 * v.s, 8 * v.s, lw=0, fc="#888")
    for x, y, _ in BARNS:
        sh.rect(*v(x, y), BARN_B * v.s, BARN_L * v.s, lw=0.4, fc="#8aa3c4")
    sh.rect(*v(STAFF[0], STAFF[1]), STAFF[2] * v.s, STAFF[3] * v.s, lw=0.4, fc="#c9a46a")
    sh.rect(*v(STORE[0], STORE[1]), STORE[2] * v.s, STORE[3] * v.s, lw=0.4, fc="#c9a46a")
    sh.text(217, 66, dr.ORG, 3.5, ha="center")
    sh.save()


def sheet_genplan(pdf, n, total):
    sh = Sheet(pdf, "Генеральный план", n, total)
    sh.view_title(120, 284, "Генеральный план", 1500)
    v = View(40, 30, 1500)
    s = v.s
    W, H = SITE
    sh.rect(*v(0, 0), W * s, H * s, lw=0, fc="#e6eed8")
    tree = dict(fc="#9bbb7a", ec="#6d8f50", lw=0.3, zorder=3)
    for x in range(6, int(W) - 2, 8):
        for y in (3.5, H - 3.5):
            sh.ax.add_patch(Circle(v(x, y), 1.0, **tree))
    for y in range(10, int(H) - 4, 8):
        for x in (3.5, W - 3.5):
            if not (ROAD_C[0] - 4 < y < ROAD_C[1] + 4 and x < 10):
                sh.ax.add_patch(Circle(v(x, y), 1.0, **tree))
    for x in range(8, 90, 10):                                    # аллея вдоль центральной дороги
        for y in (ROAD_C[0] - 3, ROAD_C[1] + 3):
            if not (STORE[0] - 1 < x < STORE[0] + STORE[2] + 1 and y < ROAD_C[0]) and not (PARK[0] - 1 < x < PARK[0] + PARK[2] + 1 and y > ROAD_C[1]) and not (KPP[0] - 2 < x < KPP[0] + KPP[2] + 2 and y > ROAD_C[1]):
                sh.ax.add_patch(Circle(v(x, y), 0.9, **tree))
    for x1, y1, x2, y2 in ROADS:
        sh.rect(*v(x1, y1), (x2 - x1) * s, (y2 - y1) * s, lw=0, fc="#9a9a9a", z=2)
    # ограждение с разрывом под въезд
    ls = (0, (6, 1.5, 1, 1.5))
    sh.line([v(0, ROAD_C[0] - 0.5), v(0, 0), v(W, 0), v(W, H), v(0, H), v(0, ROAD_C[1] + 0.5)], lw=1.0, ls=ls)
    sh.line([v(-0.5, ROAD_C[0] - 0.5), v(-0.5, ROAD_C[1] + 0.5)], lw=1.6, c="#235")
    # овчарни, тамбуры, силосы, выгулы
    for i, (x, y, side) in enumerate(BARNS):
        sh.rect(*v(x + BARN_B + 1, y + 3), PADDOCK * s, (BARN_L - 6) * s, lw=0.4, fc="#efe6c8", ec="#8a6a3a", z=3)
        sh.rect(*v(x, y), BARN_B * s, BARN_L * s, lw=0.9, fc="#d7e2f0", z=4)
        sh.line([v(x + 6, y), v(x + 6, y + BARN_L)], lw=0.3, z=5)
        sh.line([v(x + 9, y), v(x + 9, y + BARN_L)], lw=0.3, z=5)
        vx, vy, vw, vh = vestibule(x, side)
        sh.rect(*v(vx, vy), vw * s, vh * s, lw=0.7, fc="#d7e2f0", z=4)
        for cx, cy in silos(x, y, side):
            sh.ax.add_patch(Circle(v(cx, cy), SILO_R * s, fc="#c8ccd2", ec="k", lw=0.5, zorder=5))
        label_circle(sh, *v(x + 7.5, y + BARN_L / 2), 1, r=2.2)
        sh.text(*v(x + 7.5, y + BARN_L / 2 - 11), f"№{i + 1}", 1.8, ha="center", z=6)
        if i == 0:
            label_circle(sh, *v(x + BARN_B + 1 + PADDOCK / 2, y + 30), 7, r=1.8)
    sh.rect(*v(STAFF[0], STAFF[1]), STAFF[2] * s, STAFF[3] * s, lw=0.9, fc="#f0dfc0", z=4)
    label_circle(sh, *v(STAFF[0] + 12, STAFF[1] + 6), 2, r=2.2)
    sh.rect(*v(STORE[0], STORE[1]), STORE[2] * s, STORE[3] * s, lw=0.9, fc="#f0dfc0", z=4)
    label_circle(sh, *v(STORE[0] + 24, STORE[1] + 9), 3, r=2.2)
    sh.rect(*v(KPP[0], KPP[1]), KPP[2] * s, KPP[3] * s, lw=0.8, fc="#f0dfc0", z=4)
    label_circle(sh, *v(KPP[0] + 3, KPP[1] + 10), 4, r=1.8)
    sh.rect(*v(DEZ[0], DEZ[1]), DEZ[2] * s, DEZ[3] * s, lw=0.6, fc="#5f6a76", z=4)
    label_circle(sh, *v(DEZ[0] + 4.5, DEZ[1] - 7), 5, r=1.8)
    cx, cy = silos(*BARNS[3])[0]
    label_circle(sh, *v(cx - 5, cy + 5), 6, r=1.8)
    label_circle(sh, *v(PARK[0] + 12, PARK[1] + 3), 8, r=1.8)
    # размеры
    top = v(0, H)[1]
    xs = [0, BARN_X[0], BARN_X[0] + 15, BARN_X[1], BARN_X[1] + 15, BARN_X[2], BARN_X[2] + 15, W]
    sh.hchain([v(x, 0)[0] for x in xs], top + 5, [f"{(b - a) * 1000:.0f}" for a, b in zip(xs, xs[1:])],
              ext_from=top, size=1.3)
    sh.hchain([v(0, 0)[0], v(W, 0)[0]], top + 10, [f"{W * 1000:.0f}"], size=1.7)
    ys = [0, BARN_S_Y[0], BARN_S_Y[1], ROAD_C[0], ROAD_C[1], BARN_N_Y[0], BARN_N_Y[1], H]
    rx = v(W, 0)[0]
    sh.vchain([v(0, y)[1] for y in ys], rx + 7, [f"{(b - a) * 1000:.0f}" for a, b in zip(ys, ys[1:])],
              ext_from=rx, size=1.3)
    sh.vchain([v(0, 0)[1], v(0, H)[1]], rx + 14, [f"{H * 1000:.0f}"], size=1.7)
    north_arrow(sh, 250, 250)
    sh.text(*v(-3, ROAD_C[1] + 2), "въезд", 1.8, ha="right")

    x0 = 290
    sh.text(x0, 262, "Экспликация зданий и сооружений", 2.8, bold=True)
    rows = [["№", "Наименование", "Кол."],
            ["1", "Овчарня 117×15 м с тамбуром", "6"],
            ["2", "Бытовой корпус 24×12 м", "1"],
            ["3", "Склад кормов 48×18 м", "1"],
            ["4", "КПП 6×4 м", "1"],
            ["5", "Дезбарьер 9×8 м", "1"],
            ["6", "Силос корма Ø2,6 м, V≈20 м³", "12"],
            ["7", "Выгульная площадка 8×111 м", "6"],
            ["8", "Стоянка автотранспорта", "1"]]
    sh.table(x0, 257, [7, 62, 10], rows, h=5.0, size=1.7)
    sh.text(x0, 205, "ТЭП участка", 2.8, bold=True)
    rows = [["Показатель", "Ед.", "Кол."],
            ["Площадь участка", "га", f"{SQ['area'] / 1e4:.2f}"],
            ["Площадь застройки", "м²", f"{SQ['build']:.0f}"],
            ["Асфальтобетонные проезды, площадки", "м²", f"{SQ['roads']:.0f}"],
            ["Выгульные площадки", "м²", f"{SQ['paddock']:.0f}"],
            ["Озеленение, прочее", "м²", f"{SQ['green']:.0f}"],
            ["Плотность застройки", "%", f"{SQ['build'] / SQ['area'] * 100:.0f}"],
            ["Вместимость", "гол.", "6 600"]]
    sh.table(x0, 200, [55, 9, 15], rows, h=5.0, size=1.7)
    sh.text(x0, 152, "Условные обозначения", 2.8, bold=True)
    sh.line([(x0, 146), (x0 + 10, 146)], lw=1.0, ls=ls)
    sh.text(x0 + 12, 145, "ограждение h = 2,0 м", 1.8)
    sh.rect(x0, 138, 10, 4, lw=0, fc="#9a9a9a")
    sh.text(x0 + 12, 139, "асфальтобетонное покрытие", 1.8)
    sh.rect(x0, 131, 10, 4, lw=0.4, fc="#efe6c8", ec="#8a6a3a")
    sh.text(x0 + 12, 132, "выгул, ограждение — деревянные жерди", 1.8)
    sh.ax.add_patch(Circle((x0 + 5, 126), 1.0, fc="#c8ccd2", ec="k", lw=0.5))
    sh.text(x0 + 12, 125, "силос корма", 1.8)
    sh.ax.add_patch(Circle((x0 + 5, 120), 1.0, **tree))
    sh.text(x0 + 12, 119, "озеленение", 1.8)
    sh.text(x0, 110, "Примечания:", 2.2, bold=True)
    for i, t in enumerate(["1. Два ряда по 3 овчарни по обе стороны центральной",
                           "   дороги; разрыв между овчарнями 20 м.",
                           "2. Торцы с тамбурами и силосами — к центральной",
                           "   дороге (подвоз корма); дальние торцы — к кольцевой",
                           "   дороге (вывоз навоза).",
                           "3. Бытовой корпус — санпропускник у въезда.",
                           "4. Навозохранилище, водоснабжение, сети —",
                           "   по отдельному заданию."]):
        sh.text(x0, 105 - i * 4.0, t, 1.7)
    sh.save()


def gable_elev(sh, v, L, B, eave, ridge, plinth=1.2, wins=(), wb=1.5, wt=2.7, doors=(), gates=(), ridge_line=True):
    """Продольный фасад простого здания: окна (x1,x2), двери (x1,x2,h), ворота (x1,x2,h)."""
    s = v.s
    sh.poly(v.pts([(0, 0), (L, 0), (L, plinth), (0, plinth)]), lw=0.6, fc="#c9c9c9", hatch="---")
    sh.poly(v.pts([(0, plinth), (L, plinth), (L, eave), (0, eave)]), lw=0.6, fc="#eef1f5")
    sh.poly(v.pts([(-0.4, eave - 0.05), (L + 0.4, eave - 0.05), (L + 0.4, ridge), (-0.4, ridge)]), lw=0.5, fc="#d0d6de")
    sh.poly(v.pts([(-0.4, eave - 0.1), (L + 0.4, eave - 0.1), (L + 0.4, eave + 0.12), (-0.4, eave + 0.12)]),
            lw=0.5, fc="#2f4f7f")
    for a, b in wins:
        sh.rect(*v(a, wb), (b - a) * s, (wt - wb) * s, lw=0.5, fc="#9fc3e6", ec="#1d3c66")
    for a, b, h in doors:
        sh.rect(*v(a, 0), (b - a) * s, h * s, lw=0.6, fc="#f4f4f4", z=3)
    for a, b, h in gates:
        sh.rect(*v(a, 0), (b - a) * s, h * s, lw=0.6, fc="#dfe3e8", z=3)
        for k in range(1, int(h / 0.5)):
            sh.line([v(a, k * 0.5), v(b, k * 0.5)], lw=0.15, z=4)
    sh.line([v(-2, 0), v(L + 2, 0)], lw=1.4)


def gable_end(sh, v, B, eave, ridge, plinth=1.2, wins=(), wb=1.5, wt=2.7, doors=(), gates=()):
    s = v.s
    prof = [(0, 0), (0, eave), (B / 2, ridge), (B, eave), (B, 0)]
    sh.poly(v.pts(prof), lw=0.8, fc="#eef1f5")
    sh.poly(v.pts([(0, 0), (B, 0), (B, plinth), (0, plinth)]), lw=0.6, fc="#c9c9c9", hatch="---")
    sh.line(v.pts([(-0.4, eave - 0.4 * (ridge - eave) / (B / 2)), (B / 2, ridge), (B + 0.4, eave - 0.4 * (ridge - eave) / (B / 2))]),
            lw=2.0, c="#2f4f7f")
    for a, b in wins:
        sh.rect(*v(a, wb), (b - a) * s, (wt - wb) * s, lw=0.5, fc="#9fc3e6", ec="#1d3c66")
    for a, b, h in doors:
        sh.rect(*v(a, 0), (b - a) * s, h * s, lw=0.6, fc="#f4f4f4", z=3)
    for a, b, h in gates:
        sh.rect(*v(a, 0), (b - a) * s, h * s, lw=0.6, fc="#dfe3e8", z=3)
        for k in range(1, int(h / 0.5)):
            sh.line([v(a, k * 0.5), v(b, k * 0.5)], lw=0.15, z=4)
    sh.line([v(-1.5, 0), v(B + 1.5, 0)], lw=1.4)


def sheet_staff(pdf, n, total):
    sh = Sheet(pdf, "Бытовой корпус. План, фасады", n, total)
    sh.view_title(150, 282, "Бытовой корпус. План на отм. 0.000", 100)
    v = View(38, 145, 100)
    s = v.s
    t = 0.39
    # наружные стены
    for (x1, y1, x2, y2) in [(0, 0, SB_L, t), (0, SB_B - t, SB_L, SB_B), (0, 0, t, SB_B), (SB_L - t, 0, SB_L, SB_B)]:
        sh.rect(*v(x1, y1), (x2 - x1) * s, (y2 - y1) * s, lw=1.0, fc="#aaa", hatch="////", z=3)
    # перегородки
    for x1, x2, y1, y2, num, name in SB_ROOMS:
        if num == 12:
            continue
        for x in (x1, x2):
            if 0 < x < SB_L:
                sh.rect(*v(x - 0.06, y1 if y1 > 0 else t), 0.12 * s, ((y2 if y2 < SB_B else SB_B - t) - (y1 if y1 > 0 else t)) * s,
                        lw=0.5, fc="#bbb", z=3)
    for y in (5.1, 6.9):
        sh.rect(*v(t, y - 0.06), (SB_L - 2 * t) * s, 0.12 * s, lw=0.5, fc="#bbb", z=3)
    # окна
    for a, b in SB_WINDOWS_S:
        sh.rect(*v(a, 0), (b - a) * s, t * s, lw=0.4, fc="white", z=4)
        sh.line([v(a, t / 2), v(b, t / 2)], lw=0.4, z=5)
    for a, b in SB_WINDOWS_N:
        sh.rect(*v(a, SB_B - t), (b - a) * s, t * s, lw=0.4, fc="white", z=4)
        sh.line([v(a, SB_B - t / 2), v(b, SB_B - t / 2)], lw=0.4, z=5)
    # двери: вход (ось А), выход (ось 5), внутренние
    a, b = SB_DOOR_IN
    sh.rect(*v(a, -0.05), (b - a) * s, (t + 0.1) * s, lw=0, fc="white", ec="white", z=4)
    sh.line([v(a, t), v(a, t + 1.2)], lw=0.5, z=5)
    a, b = SB_DOOR_OUT
    sh.rect(*v(SB_L - t - 0.05, a), (t + 0.1) * s, (b - a) * s, lw=0, fc="white", ec="white", z=4)
    sh.line([v(SB_L - t, b), v(SB_L - t - 1.2, b)], lw=0.5, z=5)
    for x1, x2, y1, y2, num, name in SB_ROOMS:
        if num in (2, 12):
            continue
        cx = (x1 + x2) / 2
        yd = 5.1 if y2 <= 5.1 else 6.9
        sh.rect(*v(cx - 0.45, yd - 0.1), 0.9 * s, 0.2 * s, lw=0, fc="white", ec="white", z=4)
        sh.line([v(cx - 0.45, yd), v(cx - 0.45, yd + (-0.9 if yd == 5.1 else 0.9))], lw=0.4, z=5)
    sh.rect(*v(6.0 - 0.1, 5.1 - 0.1), 0.2 * s, 0.2 * s, lw=0, fc="white", ec="white", z=4)
    sh.rect(*v(7.0, 5.1 - 0.1), 1.2 * s, 0.2 * s, lw=0, fc="white", ec="white", z=4)
    # сантехника (условно)
    for x in (5.0, 6.5, 11.0, 12.5):
        sh.rect(*v(x - 0.45, 11.1), 0.9 * s, 0.9 * s, lw=0.3, fc="white", z=4)
        sh.line([v(x - 0.45, 11.1), v(x + 0.45, 12.0)], lw=0.2, z=5)
    for x in (8.1, 9.1, 10.0):
        sh.ax.add_patch(Polygon(v.pts([(x - 0.25, 11.0), (x + 0.25, 11.0), (x + 0.2, 11.6), (x - 0.2, 11.6)]),
                                fc="white", ec="k", lw=0.3, zorder=5))
    # номера
    for x1, x2, y1, y2, num, name in SB_ROOMS:
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        if num == 12:
            cx = 16.5
        label_circle(sh, *v(cx, cy), num, r=2.4)
        area = (x2 - x1 - 0.12) * (y2 - y1 - 0.12 - (0.33 if y1 == 0 or y2 == SB_B else 0))
        sh.text(*v(cx, cy - 1.0), f"{area:.1f}", 1.8, ha="center", z=6)
    sh.text(*v(7.6, -1.2), "вход", 1.8, ha="center", va="top")
    sh.text(*v(SB_L + 1.2, 6.0), "выход в\nпроизв. зону", 1.6, va="center")
    # оси
    axx = [0, 6, 12, 18, 24]
    for i, x in enumerate(axx):
        p = v(x, SB_B)
        sh.line([v(x, -1), (p[0], p[1] + 8)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] + 11, str(i + 1), 3)
    for name, y in (("А", 0), ("Б", 6), ("В", 12)):
        p = v(0, y)
        sh.line([(p[0] - 8, p[1]), v(SB_L, y)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0] - 11, p[1], name, 3)
    sh.hchain([v(x, 0)[0] for x in axx], v(0, 0)[1] - 9, ["6000"] * 4, ext_from=v(0, 0)[1], size=2.0)
    sh.hchain([v(0, 0)[0], v(SB_L, 0)[0]], v(0, 0)[1] - 15, ["24000"], size=2.2)
    sh.vchain([v(0, y)[1] for y in (0, 5.1, 6.9, 12)], v(SB_L, 0)[0] + 18, ["5100", "1800", "5100"],
              ext_from=v(SB_L, 0)[0], size=1.8)

    # фасад 1–5
    sh.view_title(150, 124, "Фасад 1–5 (по оси А)", 100)
    f = View(38, 64, 100)
    gable_elev(sh, f, SB_L, SB_B, SB_EAVE, SB_RIDGE, wins=SB_WINDOWS_S, doors=[(SB_DOOR_IN[0], SB_DOOR_IN[1], 2.1)])
    for val, z in (("±0.000", 0), ("+3.300", SB_EAVE), ("+4.900", SB_RIDGE)):
        sh.level(f(0, 0)[0] - 4, f(0, z)[1], val, right=False, size=1.8)

    # экспликация
    sh.text(306, 272, "Экспликация помещений", 2.8, bold=True)
    rows = [["№", "Наименование", "м²"]]
    for x1, x2, y1, y2, num, name in SB_ROOMS:
        area = (x2 - x1 - 0.12) * (y2 - y1 - 0.12 - (0.33 if y1 == 0 or y2 == SB_B else 0))
        rows.append([str(num), name, f"{area:.1f}"])
    sh.table(306, 267, [8, 82, 14], rows, h=5.6, size=1.8)
    sh.text(306, 188, "Конструкции:", 2.2, bold=True)
    for i, line in enumerate(["— каркас стальной (колонны 14К1, ригели 20Б1);",
                              "— стены: блок 390 до +1.200, выше сэндвич-панель 150 мм;",
                              "— перегородки: блок 190 мм / ГКЛВ в мокрых зонах;",
                              "— кровля: профлист НС35 по прогонам, утеплитель 200 мм;",
                              "— полы: керамогранит, в душевых — трап и уклон 1 %;",
                              "— высота помещений 3,0 м (подвесной потолок).",
                              "Санпропускник: вход (2) → гардероб домашней одежды",
                              "(5, 9) → душ (6, 8) → гардероб спецодежды (11) →",
                              "выход в производственную зону по оси 5."]):
        sh.text(306, 182 - i * 4.4, line, 1.8)
    sh.save()


def sheet_store(pdf, n, total):
    sh = Sheet(pdf, "Склад кормов. План, фасады, разрез", n, total)
    sh.view_title(345, 282, "Склад кормов. План на отм. 0.000", 200)
    v = View(38, 176, 200)
    s = v.s
    t = 0.39
    axx = [6.0 * i for i in range(9)]
    for (x1, y1, x2, y2) in [(0, 0, ST_L, t), (0, ST_B - t, ST_L, ST_B), (0, 0, t, ST_B), (ST_L - t, 0, ST_L, ST_B)]:
        sh.rect(*v(x1, y1), (x2 - x1) * s, (y2 - y1) * s, lw=0.9, fc="#aaa", hatch="////", z=3)
    for x in axx:
        for y in (0, ST_B):
            p = v(x, y)
            sh.rect(p[0] - 0.8, p[1] - 0.8, 1.6, 1.6, lw=0.3, fc="k", z=4)
    for xg in (0, ST_L):
        sh.rect(v(xg, ST_GATES_END[0])[0] - 1, v(0, ST_GATES_END[0])[1], 2, 4 * s, lw=0, fc="white", ec="white", z=5)
        sh.line([v(xg, ST_GATES_END[0]), v(xg, ST_GATES_END[1])], lw=1.0, c="#235", z=6)
    for a, b in ST_GATES_SIDE:
        sh.rect(*v(a, ST_B - t - 0.2), (b - a) * s, (t + 0.4) * s, lw=0, fc="white", ec="white", z=5)
        sh.line([v(a, ST_B), v(b, ST_B)], lw=1.0, c="#235", z=6)
    # зоны хранения
    sh.rect(*v(1.0, 1.0), 22 * s, 6 * s, lw=0.4, fc="#f3e7c9", hatch="..", z=2)
    sh.text(*v(12, 4), "сено, солома (рулоны) ~ 130 т", 1.8, ha="center", va="center", z=6)
    sh.rect(*v(25, 1.0), 22 * s, 6 * s, lw=0.4, fc="#f3e7c9", hatch="..", z=2)
    sh.text(*v(36, 4), "сено, солома ~ 130 т", 1.8, ha="center", va="center", z=6)
    for i in range(4):
        sh.rect(*v(26 + i * 5.2, 12.0), 4.8 * s, 5.0 * s, lw=0.5, fc="#e6d6a8", z=2)
    sh.text(*v(36, 11.0), "закрома: комбикорм, зерно (4 × 25 м²)", 1.8, ha="center", z=6)
    sh.text(*v(12, 12.5), "проезд погрузчика / трактора", 1.8, ha="center", z=6)
    for i, x in enumerate(axx):
        p = v(x, ST_B)
        sh.line([v(x, -1), (p[0], p[1] + 6)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0], p[1] + 8.5, str(i + 1), 2.5)
    for name, y in (("А", 0), ("Б", ST_B)):
        p = v(0, y)
        sh.line([(p[0] - 6, p[1]), v(ST_L, y)], lw=0.2, ls=(0, (8, 2, 1, 2)))
        sh.bubble(p[0] - 8.5, p[1], name, 2.5)
    sh.hchain([v(x, 0)[0] for x in axx], v(0, 0)[1] - 6, ["6000"] * 8, ext_from=v(0, 0)[1], size=1.7)
    sh.hchain([v(0, 0)[0], v(ST_L, 0)[0]], v(0, 0)[1] - 11, ["48000"], size=2.0)
    sh.vchain([v(0, 0)[1], v(0, ST_B)[1]], v(ST_L, 0)[0] + 9, ["18000"], ext_from=v(ST_L, 0)[0], size=2.0)

    sh.view_title(340, 140, "Фасад 9–1 (по оси Б, к дороге)", 200)
    f = View(38, 120, 200)
    gable_elev(sh, f, ST_L, ST_B, ST_EAVE, ST_RIDGE, wins=[(x + 0.5, x + 5.5) for x in axx[:-1]],
               wb=ST_STRIP[0], wt=ST_STRIP[1], gates=[(a, b, 4.5) for a, b in ST_GATES_SIDE])
    for val, z in (("±0.000", 0), ("+6.000", ST_EAVE), ("+7.200", ST_RIDGE)):
        sh.level(f(ST_L, 0)[0] + 4, f(0, z)[1], val, right=True, size=1.8)

    sh.view_title(85, 112, "Фасад А–Б (торец)", 200)
    e = View(40, 70, 200)
    gable_end(sh, e, ST_B, ST_EAVE, ST_RIDGE, wins=[(1.0, 6.0), (12.0, 17.0)], wb=ST_STRIP[0], wt=ST_STRIP[1],
              gates=[(ST_GATES_END[0], ST_GATES_END[1], ST_GATES_END[2])])
    sh.hchain([e(x, 0)[0] for x in (0, 7, 11, 18)], e(0, 0)[1] - 6, ["7000", "4000", "7000"], size=1.6)

    sh.view_title(185, 112, "Разрез 1–1", 200)
    r = View(140, 70, 200)
    rs = r.s
    for y in (0, ST_B):
        sh.rect(*r(y - 0.15 if y else 0, 0), 0.3 * rs, ST_EAVE * rs, lw=0.6, fc="#556")
    sh.line(r.pts([(0, ST_EAVE), (ST_B / 2, ST_RIDGE), (ST_B, ST_EAVE)]), lw=2.0, c="#334")
    sh.line(r.pts([(-0.4, ST_EAVE - 0.05), (ST_B / 2, ST_RIDGE + 0.15), (ST_B + 0.4, ST_EAVE - 0.05)]), lw=1.0, c="#2f4f7f")
    sh.rect(*r(0, -0.2), ST_B * rs, 0.2 * rs, lw=0.4, fc="#ccc", hatch="..")
    sh.rect(*r(0.6, 0), 5 * rs, 3.6 * rs, lw=0.3, fc="#f3e7c9", hatch="..")
    sh.text(*r(3.1, 1.6), "сено", 1.6, ha="center")
    sh.line([r(-1, 0), r(ST_B + 1, 0)], lw=1.2)
    for val, z in (("±0.000", 0), ("+6.000", ST_EAVE), ("+7.200", ST_RIDGE)):
        sh.level(r(ST_B, 0)[0] + 4, r(0, z)[1], val, right=True, size=1.6)

    sh.text(298, 262, "Характеристики склада", 2.8, bold=True)
    for i, line in enumerate([f"Площадь застройки — {ST_L * ST_B:.0f} м²;",
                              f"полезная площадь ≈ {(ST_L - 0.8) * (ST_B - 0.8):.0f} м², объём ≈ "
                              f"{ST_L * (ST_B * ST_EAVE + ST_B * (ST_RIDGE - ST_EAVE) / 2):.0f} м³.",
                              "Каркас — стальные рамы пролётом 18 м,",
                              "шаг 6 м, высота до низа ригеля 6,0 м.",
                              "Стены — блок 390 до +1.200, выше",
                              "профлист / сэндвич-панель; световая",
                              "лента из поликарбоната +4.600…+5.400.",
                              "Ворота секционные 4000×4500:",
                              "2 в торцах, 2 по оси Б — всего 4 шт.",
                              "Пол — бетон C20/25 200 мм по щебню.",
                              "Ёмкость: сено/солома ~260 т,",
                              "комбикорм и зерно ~100 т (закрома).",
                              "Запас ≈ на 2–3 мес. при 6 600 головах;",
                              "основной запас сена — под навесом/в скирдах."]):
        sh.text(298, 255 - i * 4.6, line, 1.9)
    sh.save()


def sheet_specs(pdf, n, total):
    sh = Sheet(pdf, "Сводные показатели", n, total)
    sh.view_title(115, 280, "Сводные технико-экономические показатели")
    rows = [["Здание", "Кол.", "Площадь застр., м²", "Всего, м²"],
            ["Овчарня 117×15 м (по ОВ-117/15-ЭП)", "6", "1755", f"{6 * 1755}"],
            ["Бытовой корпус 24×12 м", "1", f"{SB_L * SB_B:.0f}", f"{SB_L * SB_B:.0f}"],
            ["Склад кормов 48×18 м", "1", f"{ST_L * ST_B:.0f}", f"{ST_L * ST_B:.0f}"],
            ["КПП 6×4 м", "1", "24", "24"],
            ["Тамбур овчарни 4,6×6,0 м", "6", "28", f"{SQ['vest']:.0f}"],
            ["Итого", "", "", f"{SQ['build']:.0f}"]]
    sh.table(25, 272, [90, 15, 35, 30], rows, h=7)
    sh.view_title(115, 215, "Ведомость основных материалов: корпус и склад (предварит.)")
    st_steel = (2 * 9 * 6.3 * 41.5 + 9 * 2 * 9.1 * 36.6 + 8 * 6 * 12 * 14.2) / 1000
    sb_steel = (2 * 5 * 3.5 * 24.0 + 5 * 2 * 6.2 * 21.3 + 4 * 6 * 8 * 10.4) / 1000
    rows = [["Наименование", "Ед.", "Корпус", "Склад"],
            ["Металлоконструкции каркаса", "т", f"{sb_steel:.1f}", f"{st_steel:.1f}"],
            ["Профлист кровельный НС35", "м²", f"{2 * 6.3 * 24.8 * 1.1:.0f}", f"{2 * 9.15 * 48.8 * 1.1:.0f}"],
            ["Сэндвич-панель стеновая", "м²", f"{2 * (SB_L + SB_B) * 2.1 + 2 * 9.6:.0f}",
             f"{2 * (ST_L + ST_B) * 4.8 + 2 * 10.8:.0f}"],
            ["Блок бетонный 390 (цоколь)", "м³", f"{2 * (SB_L + SB_B) * 1.2 * 0.39:.0f}",
             f"{2 * (ST_L + ST_B) * 1.2 * 0.39:.0f}"],
            ["Бетон фундаментов C16/20", "м³", "28", "78"],
            ["Бетон пола", "м³", f"{SB_L * SB_B * 0.1:.0f}", f"{ST_L * ST_B * 0.2:.0f}"],
            ["Окна ПВХ / поликарбонат", "м²", f"{(len(SB_WINDOWS_S) + len(SB_WINDOWS_N)) * 2.4:.0f}",
             f"{(16 + 4) * 5 * 0.8:.0f}"],
            ["Ворота секционные 4000×4500", "шт.", "—", "4"],
            ["Двери наружные / внутренние", "шт.", "2 / 10", "1 / —"]]
    sh.table(25, 208, [80, 15, 30, 30], rows, h=6.6)
    sh.text(240, 272, "Примечания", 2.6, bold=True)
    for i, line in enumerate(["1. Комплекс — эскизный проект; рабочую документацию",
                              "   разрабатывает лицензированная организация.",
                              "2. Размеры бытового корпуса и склада приняты",
                              "   типовыми и уточняются заказчиком.",
                              "3. Не входят в состав: навозохранилище, водоснабжение",
                              "   (скважина, башня), электроснабжение (КТП),",
                              "   канализация (септик), весовая.",
                              "4. Разрывы приняты по СП РК (ветеринарно-санитарные",
                              "   и противопожарные требования) — проверить при",
                              "   привязке к участку.",
                              "5. Ориентация овчарен — продольной осью С–Ю для",
                              "   равномерной инсоляции.",
                              "6. Силосы корма (12 шт.) и выгулы с ограждением",
                              "   из деревянных жердей — по каталогу поставщика.",
                              "7. Покрытие проездов — асфальтобетон по щебню."]):
        sh.text(240, 266 - i * 5.2, line, 2.0)
    sh.save()


def main(out):
    total = 6
    with PdfPages(out) as pdf:
        sheet_title(pdf, 1, total)
        sheet_genplan(pdf, 2, total)
        sheet_staff(pdf, 3, total)
        sheet_store(pdf, 4, total)
        sheet_specs(pdf, 5, total)
        # лист 6 — ссылка на проект овчарни
        sh = Sheet(pdf, "Овчарня — ссылка", 6, total)
        sh.text(217, 160, "Чертежи овчарни 117 × 15 м — см. комплект ОВ-117/15-ЭП", 5, ha="center", bold=True)
        sh.text(217, 145, "(файл ovcharnya_117x15.pdf, 9 листов)", 3.5, ha="center")
        sh.save()
    print("written", out, SQ)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "kompleks.pdf")
