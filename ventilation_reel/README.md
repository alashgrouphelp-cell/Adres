# Тепло Сервис — рекламный Reels (вентиляция)

`teplo_servis_reel.mp4` — 1080×1920, 30 fps, H.264 High (CRF 16) + AAC 256k, 38 с.

Пересборка:
```bash
pip install numpy pillow opencv-python-headless
./fetch_sources.sh src
python3 sfx.py sfx
python3 reel.py src sfx teplo_servis_reel.mp4 --logo logo.png
```
`--logo logo.png` — фирменный логотип Teplo Service (на белой плашке); без флага рисуется временный знак.
Монтажный лист (кадры, скорости, зумы, переходы, субтитры, SFX) — списки `SHOTS`, `VOICE`, `SFX` и `chunk(...)` в `reel.py`.

## Второй ролик — кейс готового объекта

`teplo_servis_case_reel.mp4` — 37 с: отчёт монтажника (крыша, чердак), список помещений, оффер, WhatsApp.
```bash
python3 reel_case.py src sfx teplo_servis_case_reel.mp4 --logo logo.png
```
