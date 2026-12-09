#!/usr/bin/env python3
"""Third reel: the presenter outside by the house (IMG_9053), same engine as reel.py.

  0.0 – 6.1   hook: "Үй салдыңыз. Енді терезесі терлеп, қабырғасы көгеріп кетпесін десеңіз,
              вентиляция қоюды сіздерге ұсынамыз" (drone, window and mould cutaways, presenter)
  6.1 – 10.7  brand on the drop: "Тепло Сервис компаниясы толық үйіңізге есептеп, монтаж
              жұмыстарымен барлығын жасап береді" over installation footage
 10.9 – 19.8  benefits (IMG_9054 voice-over) with checklist
 19.8 – 24.3  offer: measuring/calculation free, warranty
 24.3 – 27.5  presenter: "толық ақпарат алып, тапсырыс беру үшін төмендегі сілтемені басыңыз" + WhatsApp
 27.5 – 30.5  end card

Usage: python3 reel_house.py SRC_DIR SFX_DIR OUT.mp4 --logo logo.png
"""
import reel as R

R.DUR = 30.50
R.T_DROP = 6.07
R.T_BEN = 10.90
R.T_OFFER = 19.80
R.T_CALL = 24.30
R.T_WA = 25.96
R.T_END = 27.50
R.MUSIC_OFFSET = 15.645 - R.T_DROP

MED = dict(zoom=(2.55, 2.65), focus=(0.49, 0.58))
CLOSE = dict(zoom=(3.15, 3.25), focus=(0.49, 0.56))

R.SHOTS = [
    dict(t0=0.00, t1=1.40, file="dji1.mp4", src=3.6, zoom=(1.18, 1.04), focus=(0.5, 0.5),
         grade="drone", trans="hook"),
    dict(t0=1.40, t1=2.60, file="example.mp4", src=22.75, zoom=(1.36, 1.48), focus=(0.5, 0.68),
         grade="cool", trans="punch"),
    dict(t0=2.60, t1=3.80, file="example.mp4", src=24.40, speed=0.85, zoom=(1.58, 1.68), focus=(0.62, 0.585),
         grade="cool", trans="punch", clean=[(0.62, 0.76, "yellow")]),
    dict(t0=3.80, t1=R.T_DROP, file="IMG_9053.MOV", src=3.80 + 2.05, grade="sunny", trans="punch",
         zoom=(2.55, 2.65), focus=(0.42, 0.58)),
    # brand + installation
    dict(t0=R.T_DROP, t1=7.30, file="IMG_9053.MOV", src=R.T_DROP + 2.05, zoom=(1.0, 1.06), focus=(0.5, 0.55),
         grade="sunny", trans="flash"),
    dict(t0=7.30, t1=8.40, file="IMG_9040.MOV", src=0.4, zoom=(1.0, 1.1), focus=(0.55, 0.5),
         grade="warm", trans="punch"),
    dict(t0=8.40, t1=9.80, file="IMG_9030.MOV", src=1.45,
         speed=[(0.0, 1.8), (0.42, 1.8), (0.62, 0.5), (2.0, 0.5)],
         zoom=(1.18, 1.04), focus=(0.5, 0.45), grade="warm", trans="punch"),
    dict(t0=9.80, t1=R.T_BEN, file="IMG_9048.MOV", src=0.25, zoom=(1.12, 1.2), focus=(0.5, 0.5),
         grade="warm", trans="cut"),
    # benefits
    dict(t0=R.T_BEN, t1=12.90, file="example.mp4", src=28.6, zoom=(1.42, 1.50), focus=(0.5, 0.73),
         grade="lift", trans="punch"),
    dict(t0=12.90, t1=14.30, file="IMG_9034.MOV", src=1.25,
         speed=[(0.0, 1.5), (0.3, 1.5), (0.5, 0.7), (2.0, 0.7)],
         zoom=(1.0, 1.08), focus=(0.5, 0.5), grade="warm", trans="punch"),
    dict(t0=14.30, t1=15.40, file="IMG_9049.MOV", src=0.6, zoom=(1.1, 1.0), focus=(0.5, 0.5),
         grade="warm", trans="cut"),
    dict(t0=15.40, t1=16.60, file="IMG_9036.MOV", src=0.4, speed=0.8, zoom=(1.15, 1.02), focus=(0.5, 0.55),
         grade="warm", trans="punch"),
    dict(t0=16.60, t1=17.75, file="e0bf.mp4", src=1.0, zoom=(1.0, 1.1), focus=(0.4, 0.5),
         grade="roof", trans="punch"),
    dict(t0=17.75, t1=R.T_OFFER, file="dji2.mp4", src=27.0, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="drone", trans="cut"),
    # offer
    dict(t0=R.T_OFFER, t1=21.40, file="e0bf.mp4", src=47.2, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="roof", trans="flash"),
    dict(t0=21.40, t1=22.90, file="e0bf.mp4", src=39.1, zoom=(1.1, 1.0), focus=(0.5, 0.5),
         grade="roof", trans="punch"),
    dict(t0=22.90, t1=R.T_CALL, file="dji1.mp4", src=9.0, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="drone", trans="punch"),
    # call: presenter by the house
    dict(t0=R.T_CALL, t1=25.90, file="IMG_9053.MOV", src=R.T_CALL - 11.52, grade="sunny", trans="punch", **MED),
    dict(t0=25.90, t1=R.T_END, file="IMG_9053.MOV", src=25.90 - 11.52, grade="sunny", trans="punch", **CLOSE),
    dict(t0=R.T_END, t1=R.DUR, file="dji3.mp4", src=8.6, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="endbg", trans="flash"),
]

H1, E, H2 = -2.05, 8.80, 11.52   # src -> out offsets
R.VOICE = [
    ("IMG_9053.MOV", 2.05, 12.78, 0.0),      # Үй салдыңыз ... барлығын жасап береді
    ("IMG_9054.MOV", 2.10, 15.35, 10.90),    # Біріншіден ... гарантия жасап береміз
    ("IMG_9053.MOV", 12.78, 15.90, 24.30),   # Толық ақпарат алып ... сілтемені басыңыз
]

R.BAD_PILLS = [("ТЕРЕЗЕ ТЕРЛЕЙДІ", 4.22 + H1), ("ҚАБЫРҒА КӨГЕРЕДІ", 5.24 + H1)]
R.PILLS_END = 3.80
R.CHECK_SIZE = 48
R.CHECK_ITEMS = [("ТАЗА АУА", 2.82 + E), ("КОНДЕНСАТ АЗАЯДЫ", 4.36 + E),
                 ("КӨГЕРУДЕН САҚТАЙДЫ", 6.60 + E), ("КОМФОРТТЫ КЛИМАТ", 8.98 + E)]

R.SFX = [
    ("impact", 0.0, -9), ("whoosh_short", 0.0, -16),
    ("whoosh_short", 1.32, -17), ("pop", 4.22 + H1, -15), ("whoosh_short", 2.52, -17), ("pop", 5.24 + H1, -15),
    ("whoosh", 3.70, -17),
    ("riser", 4.98, -18), ("impact", R.T_DROP - 0.02, -7),
    ("whoosh_short", 7.22, -19), ("whoosh", 8.30, -18), ("whoosh_short", 9.72, -20),
    ("whoosh", R.T_BEN - 0.14, -16),
    ("pop", 2.82 + E, -15), ("pop", 4.36 + E, -15), ("pop", 6.60 + E, -15), ("pop", 8.98 + E, -15),
    ("whoosh_short", 12.82, -19), ("whoosh_short", 15.32, -20), ("whoosh", 16.50, -19),
    ("whoosh", R.T_OFFER - 0.14, -16),
    ("impact", 12.16 + E - 0.03, -10), ("whoosh_short", 21.32, -19), ("impact", 14.24 + E - 0.03, -10),
    ("whoosh_short", R.T_CALL - 0.08, -18), ("whoosh_short", 25.82, -19), ("pop", R.T_WA, -14),
    ("whoosh", R.T_END - 0.14, -14), ("impact", R.T_END - 0.02, -11),
    ("pop", R.T_END + 0.28, -15), ("pop", R.T_END + 0.82, -15),
    ("click", R.T_END + 1.80, -10), ("pop", R.T_END + 1.82, -18),
]

R.C.clear()
ch = R.chunk
# hook
ch([[("ҮЙ", 2.18 + H1, "hl huge")], [("САЛДЫҢЫЗ", 2.98 + H1, "big")]])
ch([[("ЕНДІ", 3.46 + H1, "")], [("ТЕРЕЗЕСІ", 3.68 + H1, "big")], [("ТЕРЛЕП,", 4.22 + H1, "bad big")]])
ch([[("ҚАБЫРҒАСЫ", 4.74 + H1, "big")], [("КӨГЕРІП", 5.24 + H1, "bad big")],
    [("КЕТПЕСІН", 5.46 + H1, ""), ("ДЕСЕҢІЗ,", 5.90 + H1, "")]])
ch([[("ВЕНТИЛЯЦИЯ", 6.32 + H1, "hl big")], [("ҚОЮДЫ", 6.82 + H1, "big")],
    [("СІЗДЕРГЕ", 7.22 + H1, ""), ("ҰСЫНАМЫЗ", 7.62 + H1, "")]], end=R.T_DROP)
# brand: "Тепло Сервис компаниясы" is carried by the logo slam
ch([[("ТОЛЫҚ", 9.22 + H1, ""), ("ҮЙІҢІЗГЕ", 9.60 + H1, "")], [("ЕСЕПТЕП,", 10.26 + H1, "hl big")]])
ch([[("МОНТАЖ", 10.78 + H1, "hl big")], [("ЖҰМЫСТАРЫМЕН", 11.10 + H1, "")]])
ch([[("БАРЛЫҒЫН", 11.56 + H1, "big")], [("ЖАСАП", 12.10 + H1, ""), ("БЕРЕДІ", 12.34 + H1, "")]], end=R.T_BEN)
# benefits
ch([[("БІРІНШІДЕН,", 2.28 + E, "")], [("ТАЗА", 2.82 + E, "hl big"), ("АУАНЫҢ", 3.06 + E, "hl big")],
    [("ТҰРАҚТЫ", 3.44 + E, ""), ("АЙНАЛЫМЫ", 3.72 + E, "")]])
ch([[("КОНДЕНСАТТЫҢ,", 4.36 + E, "big")], [("АРТЫҚ", 5.20 + E, ""), ("ЫЛҒАЛДЫҢ", 5.52 + E, "")],
    [("АЗАЮЫ", 5.94 + E, "hl big")]])
ch([[("ПЛЕСЕНЬ,", 6.60 + E, "big")], [("КӨГЕРУДЕН", 7.68 + E, "hl big")], [("САҚТАЙДЫ", 8.30 + E, "")]])
ch([[("ҮЙІҢІЗ", 8.98 + E, "")], [("КОМФОРТТЫ", 9.46 + E, "hl big")],
    [("КЛИМАТТА", 10.02 + E, ""), ("ТҰРАДЫ", 10.58 + E, "")]], end=R.T_OFFER)
# offer
ch([[("ӨЛШЕУ,", 11.08 + E, "big"), ("ЕСЕПТЕУ", 11.60 + E, "big")], [("ТЕГІН", 12.16 + E, "box huge")]],
   anchor=1260)
ch([[("БАРЛЫҚ", 12.60 + E, ""), ("МОНТАЖ", 13.40 + E, "")], [("ЖҰМЫСТАРЫМЫЗҒА", 13.72 + E, "big")],
    [("ГАРАНТИЯ", 14.24 + E, "box huge")], [("ЖАСАП", 14.68 + E, ""), ("БЕРЕМІЗ", 14.88 + E, "")]],
   end=R.T_CALL, anchor=1400)
# call
ch([[("ТОЛЫҚ", 12.80 + H2, ""), ("АҚПАРАТ", 13.22 + H2, ""), ("АЛЫП,", 13.40 + H2, "")],
    [("ТАПСЫРЫС", 13.70 + H2, "hl big")], [("БЕРУ", 14.06 + H2, ""), ("ҮШІН", 14.26 + H2, "")]], anchor=1270)
ch([[("ТӨМЕНДЕГІ", 14.44 + H2, "")], [("СІЛТЕМЕНІ", 15.02 + H2, "big")],
    [("БАСЫҢЫЗ", 15.46 + H2, "hl big")]], end=R.T_END, anchor=1270)
for c in R.C:
    c.pop("auto_end", None)

if __name__ == "__main__":
    R.main()
