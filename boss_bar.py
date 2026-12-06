import pico2d
import sprite
import ui
import game_world

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_W = 440
_PLATE_Y = 990
_GAUGE_Y = 948
_PLATE_CAP = 20
_GAUGE_CAP = 6
_SEG_GAP = 4
_FLASH_TIME = 0.6

_font = None
_prev_lives = None
_flash_t = 99.0
_flash_idx = -1
_title = ''


def set_title(title):
    global _title, _prev_lives, _flash_t
    _title = title
    _prev_lives = None
    _flash_t = 99.0


def active():
    return _boss() is not None and bool(_title)


def _boss():
    for e in game_world.get_enemies():
        if getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives'):
            return e
    return None


def update(frame_time):
    global _prev_lives, _flash_t, _flash_idx
    _flash_t += frame_time
    b = _boss()
    if b is None:
        return
    if _prev_lives is not None and b._lives < _prev_lives:
        _flash_t = 0.0
        _flash_idx = b._lives
    _prev_lives = b._lives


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
    if b is None or not _title:
        return
    if _font is None:
        _font = pico2d.load_font(_FONT_PATH, 26)
    _slice3('assets/ui_panel.png', 960, _PLATE_Y, _W, _PLATE_CAP)
    _slice3('assets/ui_gauge_frame.png', 960, _GAUGE_Y, _W, _GAUGE_CAP)
    skull = sprite.load('assets/ui_skull.png')
    skull.draw(960 - _W // 2 + 41, _PLATE_Y, 30, 30)
    skull.composite_draw(0, 'h', 960 + _W // 2 - 41, _PLATE_Y, 30, 30)
    ui.draw_text_outlined(_font, 960, _PLATE_Y, _title, (0xFF, 0xC4, 0x3C))
    total = sprite.BOSS_LIVES
    lives = max(0, b._lives)
    ix0 = 960 - _W // 2 + _GAUGE_CAP
    ix1 = 960 + _W // 2 - _GAUGE_CAP
    seg = (ix1 - ix0 - (total - 1) * _SEG_GAP) / total
    y0, y1 = _GAUGE_Y - 10, _GAUGE_Y + 10
    for i in range(total):
        x0 = int(ix0 + i * (seg + _SEG_GAP))
        x1 = int(x0 + seg)
        if i < lives:
            pico2d.draw_rectangle(x0, y0, x1, y1, 200, 56, 42, 255, filled=True)
            pico2d.draw_rectangle(x0, y1 - 6, x1, y1, 240, 110, 80, 255, filled=True)
        elif i == _flash_idx and _flash_t < _FLASH_TIME and int(_flash_t / 0.08) % 2 == 0:
            pico2d.draw_rectangle(x0, y0, x1, y1, 255, 240, 220, 255, filled=True)
        else:
            pico2d.draw_rectangle(x0, y0, x1, y1, 52, 40, 38, 255, filled=True)
