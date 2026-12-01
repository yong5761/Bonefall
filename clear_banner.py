import pico2d
import sprite
import ui

DURATION = 2.8
_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_COLOR = (0xEC, 0xE8, 0xE1)
_ACCENT = (0xFF, 0xC4, 0x3C)

_active = False
_t = 0.0
_title = 'assets/txt_clear.png'
_lines = []
_font = None


def start(title_path, lines):
    global _active, _t, _title, _lines, _font
    if _font is None:
        _font = pico2d.load_font(_FONT_PATH, 34)
    _active = True
    _t = 0.0
    _title = title_path
    _lines = list(lines)


def clear():
    global _active, _t
    _active = False
    _t = 0.0


def is_active():
    return _active


def done():
    return _active and _t >= DURATION


def update(frame_time):
    global _t
    if _active:
        _t += frame_time


def _scale(t):
    if t < 0.18:
        return 2.2 - 1.3 * (t / 0.18)
    if t < 0.32:
        return 0.9 + 0.1 * ((t - 0.18) / 0.14)
    return 1.0


def draw():
    if not _active:
        return
    r = pico2d.pico2d.renderer
    dim = int(150 * min(_t / 0.3, 1.0))
    pico2d.SDL_SetRenderDrawBlendMode(r, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.draw_rectangle(0, 380, 1920, 820, 0, 0, 0, dim, filled=True)
    pico2d.SDL_SetRenderDrawBlendMode(r, pico2d.SDL_BLENDMODE_NONE)
    img = sprite.load(_title)
    s = _scale(_t)
    img.composite_draw(0, '', 960, 680, int(img.w * s), int(img.h * s))
    for i, (label, value) in enumerate(_lines):
        appear = 0.5 + 0.3 * i
        if _t < appear:
            continue
        y = 520 - i * 52
        ui.draw_text_outlined(_font, 900, y, label, _COLOR)
        ui.draw_text_outlined(_font, 1080, y, value, _ACCENT)
