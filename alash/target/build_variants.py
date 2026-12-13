#!/usr/bin/env python3
"""Build the three Alash Marketing ad variants from the master composition.

  kz      - Kazakh version of the full 17 s ad (display font -> Montserrat Black,
            Unbounded has no Kazakh letters)
  stories - short ~11 s cut for Stories: hook -> logo/services -> result -> CTA
            (pain + turn scenes cut out; timeline remapped, not re-animated)
  hook    - A/B variant of the full ad with a different hook: STOP sign
            "Реклама не приносит заявок? СТОП сливать бюджет"

Usage: python3 build_variants.py MASTER_DIR OUT_ROOT
Each variant is written to OUT_ROOT/<name>/ (index.html + shared assets link).
"""
import os
import re
import shutil
import sys

MASTER, OUT = sys.argv[1], sys.argv[2]
BASE = open(os.path.join(MASTER, "index.html"), encoding="utf-8").read()


def rep(s, pairs):
    for a, b in pairs:
        n = s.count(a)
        assert n == 1, f"{n}x: {a[:80]}"
        s = s.replace(a, b)
    return s


# ---------------------------------------------------------------- KZ
KZ = [
    ('<html lang="ru"', '<html lang="kk"'),
    ('--display: "Unbounded", sans-serif;', '--display: "Montserrat", sans-serif;'),
    ('РЕКЛАМА КРУТИТСЯ,<br />А <b>ЗАЯВОК</b> НЕТ?', 'ЖАРНАМА ЖҮРІП ЖАТЫР,<br />АЛ <b>ӨТІНІМ</b> ЖОҚ?'),
    ('<div id="zlabel">ЗАЯВОК</div>', '<div id="zlabel">ӨТІНІМ</div>'),
    ('ЗНАКОМО<b>?</b>', 'ТАНЫС ПА<b>?</b>'),
    ('Бюджет потрачен —<br />продаж нет</div><div class="t2">Реклама · сейчас',
     'Бюджет жұмсалды —<br />сатылым жоқ</div><div class="t2">Жарнама · қазір'),
    ('Лайки есть,<br />клиентов нет</div><div class="t2">Instagram · сейчас',
     'Лайк бар,<br />клиент жоқ</div><div class="t2">Instagram · қазір'),
    ('Таргетолог<br />пропал</div><div class="t2">WhatsApp · сейчас',
     'Таргетолог<br />жоғалып кетті</div><div class="t2">WhatsApp · қазір'),
    ('<div id="p1" class="abs center">ПРОБЛЕМА</div>', '<div id="p1" class="abs center">МӘСЕЛЕ</div>'),
    ('<div id="p2" class="abs center">НЕ В РЕКЛАМЕ</div>', '<div id="p2" class="abs center">ЖАРНАМАДА ЕМЕС</div>'),
    ('<div id="p3" class="abs center">В НАСТРОЙКЕ</div>', '<div id="p3" class="abs center">БАПТАУДА</div>'),
    ('#h1a { top: 290px; font-weight: 800; font-size: 72px;', '#h1a { top: 290px; font-weight: 900; font-size: 62px;'),
    ('#p2 { top: 780px;', '#p2 { top: 785px; font-size: 80px !important;'),
    ('#arrow { top: 1240px;', '#arrow { top: 1240px; font-family: "Unbounded", sans-serif;'),
    ('#strike { position: absolute; left: 150px; top: 835px; width: 780px;',
     '#strike { position: absolute; left: 90px; top: 830px; width: 900px;'),
    ('<div class="ts">заявки, а не лайки</div>', '<div class="ts">лайк емес — өтінім</div>'),
    ('<div class="ts">который продаёт</div>', '<div class="ts">сатуға жұмыс істейді</div>'),
    ('<div class="ts">видно каждый тенге</div>', '<div class="ts">әр теңге көрінеді</div>'),
    ('ВОТ ТАК<br />ДОЛЖНО БЫТЬ', 'МІНЕ, ОСЫЛАЙ<br />БОЛУЫ КЕРЕК'),
    ('«Сколько стоит?»', '«Бағасы қанша?»'),
    ('«Хочу записаться»', '«Жазылғым келеді»'),
    ('«Есть в наличии?»', '«Қолда бар ма?»'),
    ('«Можно консультацию?»', '«Кеңес алуға бола ма?»'),
    ('«Как оформить заказ?»', '«Қалай тапсырыс беремін?»'),
    ('«Ещё актуально?»', '«Әлі де өзекті ме?»'),
    ('<div id="cta1" class="abs center">НАПИШИТЕ</div>', '<div id="cta1" class="abs center">DIRECT-КЕ</div>'),
    ('<div id="cta2" class="abs center"><span>«ЗАЯВКИ»</span></div>', '<div id="cta2" class="abs center"><span>«ӨТІНІМ»</span></div>'),
    ('<div id="cta3" class="abs center">В DIRECT</div>', '<div id="cta3" class="abs center">ДЕП ЖАЗЫҢЫЗ</div>'),
    ('ответим и подскажем,<br />с чего начать', 'жауап беріп, неден<br />бастау керегін айтамыз'),
]
kz = rep(BASE, KZ)
kz = kz.replace("<span>Заявки</span>", "<span>Өтінімдер</span>")
kz = kz.replace(">Новая заявка<", ">Жаңа өтінім<")

# ---------------------------------------------------------------- HOOK (A/B)
HOOK = [
    ('РЕКЛАМА КРУТИТСЯ,<br />А <b>ЗАЯВОК</b> НЕТ?', 'РЕКЛАМА НЕ<br />ПРИНОСИТ <b>ЗАЯВОК</b>?'),
    ('<div id="zero" class="abs center" data-layout-allow-overlap>0</div>',
     '<div id="zero" class="abs" data-layout-allow-overlap><div class="oct"><div class="oct-in">СТОП</div></div></div>'),
    ('#zero { top: 450px; font-weight: 900; font-size: 600px; line-height: 1; color: var(--red);',
     '#zero { top: 500px; left: 250px; width: 580px; height: 580px; font-weight: 900; font-size: 118px; line-height: 1; color: #fff;'),
    ('<div id="zlabel">ЗАЯВОК</div>', '<div id="zlabel">СЛИВАТЬ БЮДЖЕТ</div>'),
    ('#zlabel { font-weight: 900; font-size: 124px; line-height: 160px;',
     '#zlabel { font-weight: 900; font-size: 68px; line-height: 160px;'),
    ('      /* phones */',
     '      .oct { position: absolute; inset: 0; background: #fff; clip-path: polygon(29.3% 0, 70.7% 0, 100% 29.3%, 100% 70.7%, 70.7% 100%, 29.3% 100%, 0 70.7%, 0 29.3%); }\n'
     '      .oct-in { position: absolute; inset: 18px; background: var(--red); display: flex; align-items: center; justify-content: center; letter-spacing: 0.02em;\n'
     '        clip-path: polygon(29.3% 0, 70.7% 0, 100% 29.3%, 100% 70.7%, 70.7% 100%, 29.3% 100%, 0 70.7%, 0 29.3%); }\n'
     '      /* phones */'),
    ('tl.fromTo("#zero", { scale: 1.9, opacity: 1 }, { scale: 1, opacity: 1, duration: 0.3, ease: "power4.out" }, 0);',
     'tl.fromTo("#zero", { scale: 1.9, opacity: 1, rotation: -25 }, { scale: 1, opacity: 1, rotation: 0, duration: 0.3, ease: "power4.out" }, 0);'),
    # the sign lands on the phone's red "0" badge: aim at the badge, not the glyph centre
    ('tl.to("#zero", { scale: 0.09, x: 330, y: -150, duration: 0.5, ease: "power3.inOut" }, 1.65);',
     'tl.to("#zero", { scale: 0.12, x: 270, y: -150, duration: 0.5, ease: "power3.inOut" }, 1.65);'),
]
hook = rep(BASE, HOOK)

# ---------------------------------------------------------------- STORIES cut
# kept source segments (seconds of the master timeline), played back to back
CUTS = [(0.0, 1.85), (7.33, 13.4), (13.8, 17.0)]


def M(t):
    out = 0.0
    for a, b in CUTS:
        if t < a:
            return out
        if t <= b:
            return out + (t - a)
        out += b - a
    return out


DUR = round(M(17.0), 3)
REMAP_JS = f"""
      // ---- Stories cut: remap every tween of the master timeline onto the kept segments.
      // Tweens inside a removed segment collapse onto the cut (their end state applies instantly).
      const CUTS = {[list(c) for c in CUTS]};
      const M = (t) => {{ let o = 0; for (const [a, b] of CUTS) {{ if (t < a) return o; if (t <= b) return o + (t - a); o += b - a; }} return o; }};
      ["to", "from", "fromTo", "set"].forEach((fn) => {{
        const orig = tl[fn].bind(tl);
        tl[fn] = function (...args) {{
          const pos = args[args.length - 1];
          if (typeof pos !== "number") return orig(...args);
          const vars = args[args.length - 2];
          const d = fn === "set" ? 0 : (vars.duration ?? 0.5);
          const s0 = M(pos);
          if (fn !== "set") vars.duration = Math.max(M(pos + d) - s0, 0.0001);
          args[args.length - 1] = s0;
          return orig(...args);
        }};
      }});
"""
st = BASE.replace("      const tl = gsap.timeline({ paused: true });\n",
                  "      const tl = gsap.timeline({ paused: true });\n" + REMAP_JS, 1)
assert REMAP_JS in st


def remap_clip(m):
    tag = m.group(0)
    s = float(re.search(r'data-start="([\d.]+)"', tag).group(1))
    d = float(re.search(r'data-duration="([\d.]+)"', tag).group(1))
    is_audio = tag.startswith("<audio")
    if 'id="musA"' in tag or 'id="musB"' in tag:
        return tag  # music handled below
    ns, ne = M(s), M(s + d)
    if ne - ns < 0.05:
        return "" if is_audio else re.sub(r'data-duration="[\d.]+"', 'data-duration="0.001"', re.sub(r'data-start="[\d.]+"', f'data-start="{ns:.3f}"', tag, 1), 1)
    if is_audio:
        # if the sound started inside a removed part, skip into it
        inside_cut = not any(a <= s <= b for a, b in CUTS)
        if inside_cut:
            nxt = min(a for a, b in CUTS if a > s)
            ms = float((re.search(r'data-media-start="([\d.]+)"', tag) or [0, "0"])[1]) + (nxt - s)
            tag = re.sub(r' data-media-start="[\d.]+"', "", tag)
            tag = tag.replace(" data-start=", f' data-media-start="{ms:.3f}" data-start=', 1)
    tag = re.sub(r'data-start="[\d.]+"', f'data-start="{ns:.3f}"', tag, 1)
    tag = re.sub(r'data-duration="[\d.]+"', f'data-duration="{ne - ns:.3f}"', tag, 1)
    return tag


body_start = st.index('<div id="root"')
head, body = st[:body_start], st[body_start:]
root_tag_end = body.index(">") + 1
root_tag, rest = body[:root_tag_end], body[root_tag_end:]
rest = re.sub(r'<(div|audio)\b[^>]*data-start="([\d.]+)"[^>]*data-duration="([\d.]+)"[^>]*>',
              lambda m: remap_clip(m), rest)
root_tag = root_tag.replace('data-duration="17"', f'data-duration="{DUR}"')
st = head + root_tag + rest
st = st.replace('data-start="0" data-duration="17"', f'data-start="0" data-duration="{DUR}"')
# music: drop (9.02 s in file) lands on the gold flash (master 7.35 -> stories M(7.35))
drop = M(7.35)
st = re.sub(r'<audio id="musA"[^>]*></audio>',
            f'<audio id="musA" src="assets/music.mp3" data-start="0" data-duration="{drop:.3f}" '
            f'data-media-start="{9.02 - drop:.3f}" data-volume="3.5" data-fade-in="0.05"></audio>', st)
st = re.sub(r'<audio id="musB"[^>]*></audio>',
            f'<audio id="musB" src="assets/music.mp3" data-start="{drop:.3f}" data-duration="{DUR - drop:.3f}" '
            f'data-media-start="9.02" data-volume="0.75" data-fade-out="1.2"></audio>', st)

for name, html in (("kz", kz), ("hook", hook), ("stories", st)):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    for f in ("hyperframes.json", "package.json", "meta.json"):
        shutil.copy(os.path.join(MASTER, f), d)
    a = os.path.join(d, "assets")
    if not os.path.exists(a):
        shutil.copytree(os.path.join(MASTER, "assets"), a)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html)
    print(name, "ok", DUR if name == "stories" else 17)
