import pico2d
import sprite
import ui
import game_world
import cinematic
import math
import sound

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_W = 440
_PLATE_Y = 990
_GAUGE_Y = 948
_PLATE_CAP = 20
_GAUGE_CAP = 6
_SEG_GAP = 4
_FLASH_TIME = 0.15
_BREAK_TIME = 0.5
_SHAKE_TIME = 0.4
_SHAKE_AMP = 9.0
_APPEAR_TIME = 0.45

_font = None
_prev_lives = None
_flash_t = 99.0
_flash_idx = -1
_title = ''
_appear_t = 0.0
_pulse_t = 0.0


def set_title(title):
    global _title, _prev_lives, _flash_t, _appear_t
    _title = title
    _prev_lives = None
    _flash_t = 99.0
    _appear_t = 0.0


def active():
    return bool(_title) and (_boss() is not None or _prev_lives is not None)


def _boss():
    for e in game_world.get_enemies():
        if getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives'):
            return e
    return None


def update(frame_time):
    global _prev_lives, _flash_t, _flash_idx, _appear_t, _pulse_t
    _flash_t += frame_time
    _pulse_t += frame_time
    if not cinematic.is_active():
        _appear_t += frame_time
    b = _boss()
    if b is None:
        if _prev_lives:
            _flash_t = 0.0
            _flash_idx = 0
            _prev_lives = 0
            sound.play('boss_hit')
        return
    if _prev_lives is not None and b._lives < _prev_lives:
        _flash_t = 0.0
        _flash_idx = b._lives
        sound.play('boss_hit')
    _prev_lives = b._lives


def _ease_out_back(k):
    c = 1.7
    k -= 1.0
    return 1.0 + k * k * ((c + 1.0) * k + c)


def _slice3(path, cx, cy, w, cap):
    img = sprite.load(path)
    sw, sh = img.w, img.h
    left = cx - w // 2
    img.clip_draw(0, 0, cap, sh, left + cap / 2, cy, cap, sh)
    img.clip_draw(cap, 0, sw - 2 * cap, sh, cx, cy, w - 2 * cap, sh)
    img.clip_draw(sw - cap, 0, cap, sh, left + w - cap / 2, cy, cap, sh)


def draw():
    global _font
    b = _boss()
    if not active():
        return
    if _font is None:
        _font = pico2d.load_font(_FONT_PATH, 26)
    k = min(1.0, _appear_t / _APPEAR_TIME)
    dy = (1.0 - _ease_out_back(k)) * 140
    dx = 0.0
    if _flash_t < _SHAKE_TIME:
        amp = _SHAKE_AMP * (1.0 - _flash_t / _SHAKE_TIME)
        dx = math.sin(_flash_t * 70.0) * amp
    cx = 960 + dx
    py = _PLATE_Y + dy
    gy = _GAUGE_Y + dy
    _slice3('assets/ui_panel.png', cx, py, _W, _PLATE_CAP)
    _slice3('assets/ui_gauge_frame.png', cx, gy, _W, _GAUGE_CAP)
    skull = sprite.load('assets/ui_skull.png')
    skull.draw(cx - _W // 2 + 41, py, 30, 30)
    skull.composite_draw(0, 'h', cx + _W // 2 - 41, py, 30, 30)
    ui.draw_text_outlined(_font, cx, py, _title, (0xFF, 0xC4, 0x3C))
    total = sprite.BOSS_LIVES
    lives = max(0, b._lives) if b is not None else 0
    ix0 = cx - _W // 2 + _GAUGE_CAP
    ix1 = cx + _W // 2 - _GAUGE_CAP
    seg = (ix1 - ix0 - (total - 1) * _SEG_GAP) / total
    y0, y1 = gy - 10, gy + 10
    for i in range(total):
        x0 = int(ix0 + i * (seg + _SEG_GAP))
        x1 = int(x0 + seg)
        if i < lives:
            hi = 0
            if lives == 1:
                hi = int(40 + 40 * math.sin(_pulse_t * 8.0))
            pico2d.draw_rectangle(x0, y0, x1, y1, min(255, 200 + hi), 56 + hi // 2, 42, 255, filled=True)
            pico2d.draw_rectangle(x0, y1 - 6, x1, y1, 240, min(255, 110 + hi), 80, 255, filled=True)
            continue
        pico2d.draw_rectangle(x0, y0, x1, y1, 52, 40, 38, 255, filled=True)
        if i != _flash_idx:
            continue
        if _flash_t < _FLASH_TIME:
            pico2d.draw_rectangle(x0, y0, x1, y1, 255, 240, 220, 255, filled=True)
        elif _flash_t < _FLASH_TIME + _BREAK_TIME:
            r = 1.0 - (_flash_t - _FLASH_TIME) / _BREAK_TIME
            half = int((x1 - x0) * r / 2)
            mid = (x0 + x1) // 2
            if half > 0:
                pico2d.draw_rectangle(mid - half, y0 + 3, mid + half, y1 - 3, 230, 90, 60, 255, filled=True)
