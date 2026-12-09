#!/usr/bin/env python3
"""Second reel: case study of a finished object (same engine as reel.py).

Voice: the installer's on-site reports (4474bca9 = attic, e0bf = roof), then the
company's offer (IMG_9054) and call (IMG_9050). Only clearly audible phrases are
used; words that could not be made out (e.g. the deflector maker's name) are
left out of the captions.

  0.0 – 3.9   hook: turbine close-up, drone over the house, logo; "we finished the ventilation system"
  3.9 – 14.8  roof: 4 nano-deflectors installed, work with the wind, sealed against water
 14.8 – 26.8  attic: lines assembled, wrapped; kitchen, bathroom, guest room, hall, bedrooms (checklist)
 26.8 – 31.2  offer: measuring and calculation free, warranty on all installation
 31.2 – 34.0  call + WhatsApp button
 34.0 – 37.0  end card

Usage: python3 reel_case.py SRC_DIR SFX_DIR OUT.mp4 --logo logo.png
SRC_DIR must also hold n4474.mp4 (4474bca9-….mp4 from the Drive folder) and dji1-3.mp4.
"""
import reel as R

R.DUR = 36.95
R.T_DROP = 1.20
R.T_BEN = 99.0
R.T_OFFER = 26.80
R.T_CALL = 31.25
R.T_WA = 32.32
R.T_END = 33.95
R.MUSIC_OFFSET = 15.645 - R.T_DROP

R.SHOTS = [
    dict(t0=0.00, t1=1.20, file="e0bf.mp4", src=70.0, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="roof", trans="hook"),
    dict(t0=1.20, t1=3.90, file="dji1.mp4", src=3.6, zoom=(1.14, 1.0), focus=(0.5, 0.5),
         grade="drone", trans="flash"),
    # roof
    dict(t0=3.90, t1=5.20, file="e0bf.mp4", src=47.2, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="roof", trans="punch"),
    dict(t0=5.20, t1=6.30, file="e0bf.mp4", src=35.9, zoom=(1.1, 1.0), focus=(0.5, 0.45),
         grade="roof", trans="punch"),
    dict(t0=6.30, t1=8.20, file="e0bf.mp4", src=1.0, zoom=(1.0, 1.12), focus=(0.4, 0.5),
         grade="roof", trans="cut"),
    dict(t0=8.20, t1=10.10, file="e0bf.mp4", src=77.6, zoom=(1.12, 1.0), focus=(0.5, 0.5),
         grade="roof", trans="punch"),
    dict(t0=10.10, t1=11.40, file="e0bf.mp4", src=29.0, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="roof", trans="punch"),
    dict(t0=11.40, t1=12.95, file="e0bf.mp4", src=39.1, zoom=(1.1, 1.0), focus=(0.5, 0.5),
         grade="roof", trans="cut"),
    dict(t0=12.95, t1=14.85, file="e0bf.mp4", src=72.6, zoom=(1.0, 1.12), focus=(0.5, 0.5),
         grade="roof", trans="punch"),
    # attic
    dict(t0=14.85, t1=16.85, file="n4474.mp4", src=1.0, zoom=(1.0, 1.1), focus=(0.5, 0.45),
         grade="lift", trans="flash"),
    dict(t0=16.85, t1=18.40, file="n4474.mp4", src=30.6, zoom=(1.1, 1.0), focus=(0.5, 0.5),
         grade="lift", trans="punch"),
    dict(t0=18.40, t1=20.10, file="IMG_9048.MOV", src=0.1, speed=0.85, zoom=(1.12, 1.2), focus=(0.5, 0.5),
         grade="warm", trans="cut"),
    dict(t0=20.10, t1=21.00, file="n4474.mp4", src=12.3, zoom=(1.0, 1.08), focus=(0.5, 0.5),
         grade="lift", trans="punch"),
    dict(t0=21.00, t1=22.20, file="IMG_9034.MOV", src=1.25,
         speed=[(0.0, 1.5), (0.3, 1.5), (0.5, 0.7), (2.0, 0.7)],
         zoom=(1.0, 1.08), focus=(0.5, 0.5), grade="warm", trans="punch"),
    dict(t0=22.20, t1=23.15, file="n4474.mp4", src=23.0, zoom=(1.08, 1.0), focus=(0.5, 0.5),
         grade="lift", trans="punch"),
    dict(t0=23.15, t1=23.72, file="IMG_9033.MOV", src=0.9, speed=1.2, zoom=(1.0, 1.08), focus=(0.5, 0.55),
         grade="warm", trans="punch"),
    dict(t0=23.72, t1=R.T_OFFER, file="dji2.mp4", src=27.0, zoom=(1.0, 1.12), focus=(0.5, 0.5),
         grade="drone", trans="punch"),
    # offer
    dict(t0=R.T_OFFER, t1=28.40, file="dji2.mp4", src=5.0, zoom=(1.1, 1.0), focus=(0.5, 0.5),
         grade="drone", trans="flash"),
    dict(t0=28.40, t1=30.05, file="IMG_9030.MOV", src=1.45,
         speed=[(0.0, 1.8), (0.42, 1.8), (0.62, 0.5), (2.0, 0.5)],
         zoom=(1.18, 1.04), focus=(0.5, 0.45), grade="warm", trans="punch"),
    dict(t0=30.05, t1=R.T_CALL, file="dji1.mp4", src=9.0, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="drone", trans="punch"),
    # call
    dict(t0=R.T_CALL, t1=32.30, file="IMG_9050.MOV", src=3.53, zoom=(1.22, 1.28), focus=(0.46, 0.55),
         grade="natural", trans="punch"),
    dict(t0=32.30, t1=R.T_END, file="IMG_9050.MOV", src=4.58, zoom=(1.48, 1.55), focus=(0.46, 0.50),
         grade="natural", trans="punch"),
    dict(t0=R.T_END, t1=R.DUR, file="dji3.mp4", src=8.6, zoom=(1.0, 1.1), focus=(0.5, 0.5),
         grade="endbg", trans="flash"),
]

# (file, src_start, src_end, out_start)
R.VOICE = [
    ("n4474.mp4", 1.95, 5.50, 0.30),     # Кезекті объектімізде ... вентиляция системасын жинап біттік
    ("e0bf.mp4", 10.18, 11.50, 4.00),    # төрт нанодефлекторымызды
    ("e0bf.mp4", 12.44, 13.20, 5.38),    # кеп орнаттық
    ("e0bf.mp4", 15.48, 19.20, 6.30),    # толығымен орнатылды, жел бағытында жұмыс жасайды
    ("e0bf.mp4", 47.90, 50.60, 10.15),   # су өтетін орындар қалдырмауға тырысамыз
    ("e0bf.mp4", 68.12, 68.70, 12.98),   # алдын ала
    ("e0bf.mp4", 69.84, 70.96, 13.60),   # герметик жағамыз
    ("n4474.mp4", 15.36, 17.22, 14.90),  # линиялар толығымен жиналды
    ("n4474.mp4", 39.02, 42.10, 16.90),  # толығымен ... жақсылап орап шықтық
    ("n4474.mp4", 43.36, 45.36, 20.10),  # кухня, санузел
    ("n4474.mp4", 46.54, 47.42, 22.18),  # гостевой
    ("n4474.mp4", 48.04, 48.52, 23.12),  # зал
    ("n4474.mp4", 49.18, 52.10, 23.70),  # жатын бөлмелер толығымен жиналды
    ("IMG_9054.MOV", 11.04, 15.35, 26.85),  # өлшеу, есептеу тегін ... гарантия жасап береміз
    ("IMG_9050.MOV", 3.58, 6.05, 31.30),    # толық ақпарат алу үшін төмендегі сілтемеге басыңыз
]

R.BAD_PILLS = []
R.CHECK_SIZE = 58
R.CHECK_ITEMS = [("КУХНЯ", 20.14), ("САНУЗЕЛ", 21.02), ("ГОСТЕВОЙ", 22.22), ("ЗАЛ", 23.16),
                 ("ЖАТЫН БӨЛМЕЛЕР", 23.74)]
R.TAGLINE = ("ВЕНТИЛЯЦИЯ ЖҮЙЕСІН", "ЖОБАЛАП, ОРНАТЫП БЕРЕДІ")

O, K = 15.81, 27.72   # offer / call offsets (src -> out)
R.SFX = [
    ("impact", 0.0, -9), ("whoosh_short", 0.0, -16),
    ("riser", 0.12, -19), ("impact", R.T_DROP - 0.02, -8),
    ("whoosh", 3.78, -17), ("whoosh_short", 5.12, -19), ("whoosh", 8.08, -19),
    ("whoosh_short", 10.02, -19), ("whoosh", 12.84, -19),
    ("whoosh", 14.72, -16), ("whoosh_short", 16.77, -19),
    ("pop", 20.14, -14), ("pop", 21.02, -14), ("pop", 22.22, -14), ("pop", 23.16, -14), ("pop", 23.74, -14),
    ("whoosh", R.T_OFFER - 0.14, -16),
    ("impact", 12.16 + O - 0.03, -10), ("whoosh_short", 28.32, -19), ("impact", 14.24 + O - 0.03, -10),
    ("whoosh_short", R.T_CALL - 0.08, -18), ("whoosh_short", 32.22, -19), ("pop", R.T_WA, -14),
    ("whoosh", R.T_END - 0.14, -14), ("impact", R.T_END - 0.02, -11),
    ("pop", R.T_END + 0.28, -15), ("pop", R.T_END + 0.82, -15),
    ("click", R.T_END + 1.80, -10), ("pop", R.T_END + 1.82, -18),
]

R.C.clear()
ch = R.chunk
ch([[("КЕЗЕКТІ", 0.35, ""), ("ОБЪЕКТІМІЗДЕ", 1.15, "")],
    [("ВЕНТИЛЯЦИЯ", 2.01, "hl big")], [("СИСТЕМАСЫН", 2.39, "big")]])
ch([[("ЖИНАП", 3.07, "hl huge")], [("БІТТІК", 3.45, "hl huge")]], end=3.95)
ch([[("ТӨРТ", 4.02, "hl big")], [("НАНОДЕФЛЕКТОРЫМЫЗДЫ", 4.24, "big")], [("ОРНАТТЫҚ", 5.64, "hl big")]])
ch([[("ТОЛЫҒЫМЕН", 6.32, "")], [("ОРНАТЫЛДЫ", 7.08, "hl big")]])
ch([[("ЖЕЛ", 7.76, "big"), ("БАҒЫТЫНДА", 8.56, "big")], [("ЖҰМЫС", 9.04, "hl big"), ("ЖАСАЙДЫ", 9.45, "hl big")]])
ch([[("СУ", 10.19, "hl big"), ("ӨТЕТІН", 10.85, "hl big")], [("ОРЫНДАР", 11.31, "")],
    [("ҚАЛДЫРМАУҒА", 11.69, "big")], [("ТЫРЫСАМЫЗ", 12.25, "")]])
ch([[("АЛДЫН", 13.00, ""), ("АЛА", 13.32, "")], [("ГЕРМЕТИК", 13.62, "box huge")], [("ЖАҒАМЫЗ", 14.10, "big")]],
   end=14.85)
ch([[("ЛИНИЯЛАР", 14.94, "big")], [("ТОЛЫҒЫМЕН", 15.90, "")], [("ЖИНАЛДЫ", 16.28, "hl big")]])
ch([[("ТОЛЫҒЫМЕН", 16.94, "")], [("ЖАҚСЫЛАП", 18.44, "hl big")], [("ОРАП", 19.36, "big"), ("ШЫҚТЫҚ", 19.60, "big")]],
   end=20.10)
ch([[("ТОЛЫҒЫМЕН", 24.72, "")], [("ЖИНАЛДЫ", 26.12, "hl big")]], end=R.T_OFFER)
ch([[("ӨЛШЕУ,", 11.08 + O, "big"), ("ЕСЕПТЕУ", 11.60 + O, "big")], [("ТЕГІН", 12.16 + O, "box huge")]],
   anchor=1260)
ch([[("БАРЛЫҚ", 12.60 + O, ""), ("МОНТАЖ", 13.40 + O, "")], [("ЖҰМЫСТАРЫМЫЗҒА", 13.72 + O, "big")],
    [("ГАРАНТИЯ", 14.24 + O, "box huge")], [("ЖАСАП", 14.68 + O, ""), ("БЕРЕМІЗ", 14.88 + O, "")]],
   end=R.T_CALL, anchor=1400)
ch([[("ТОЛЫҚ", 3.70 + K, ""), ("АҚПАРАТ", 3.95 + K, "")], [("АЛУ", 4.20 + K, ""), ("ҮШІН", 4.32 + K, "")]],
   anchor=1270)
ch([[("ТӨМЕНДЕГІ", 4.60 + K, "")], [("СІЛТЕМЕГЕ", 5.06 + K, "big")],
    [("БАСЫҢЫЗ", 5.46 + K, "hl big")]], end=R.T_END, anchor=1270)
for c in R.C:
    c.pop("auto_end", None)

if __name__ == "__main__":
    R.main()
