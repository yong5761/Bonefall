import pico2d
import sprite
import ui
import game_world

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_Y = 872
_W, _H = 620, 64
_SEG_W, _SEG_H, _SEG_GAP = 118, 18, 10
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


def draw(hidden=False):
    global _font
    b = _boss()
    if b is None or not _title or hidden:
        return
    if _font is None:
        _font = pico2d.load_font(_FONT_PATH, 26)
    r = pico2d.pico2d.renderer
    x0, x1 = 960 - _W // 2, 960 + _W // 2
    pico2d.SDL_SetRenderDrawBlendMode(r, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.draw_rectangle(x0, _Y - _H // 2, x1, _Y + _H // 2, 16, 12, 10, 190, filled=True)
    pico2d.draw_rectangle(x0, _Y - _H // 2, x1, _Y + _H // 2, 120, 90, 60, 255)
    total = sprite.BOSS_LIVES
    lives = max(0, b._lives)
    seg_x0 = x1 - 24 - total * _SEG_W - (total - 1) * _SEG_GAP
    for i in range(total):
        sx = seg_x0 + i * (_SEG_W + _SEG_GAP)
        pico2d.draw_rectangle(sx - 3, _Y - _SEG_H // 2 - 3, sx + _SEG_W + 3, _Y + _SEG_H // 2 + 3,
                              40, 26, 20, 255, filled=True)
        if i < lives:
            col = (210, 60, 45)
        elif i == _flash_idx and _flash_t < _FLASH_TIME and int(_flash_t / 0.08) % 2 == 0:
            col = (255, 240, 220)
        else:
            col = (70, 50, 45)
        pico2d.draw_rectangle(sx, _Y - _SEG_H // 2, sx + _SEG_W, _Y + _SEG_H // 2, *col, 255, filled=True)
        if i < lives:
            pico2d.draw_rectangle(sx, _Y + 2, sx + _SEG_W, _Y + _SEG_H // 2, 245, 120, 90, 255, filled=True)
    pico2d.SDL_SetRenderDrawBlendMode(r, pico2d.SDL_BLENDMODE_NONE)
    skull = sprite.load('assets/ui_skull.png')
    skull.draw(x0 + 34, _Y, 34, 34)
    ui.draw_text_outlined(_font, x0 + 60 + 70, _Y - 12, _title, (0xFF, 0xC4, 0x3C))
