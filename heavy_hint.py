import math
import pico2d
import sprite
import ui

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_TEXT = '한 번 더!'
_TEXT_COLOR = (255, 214, 90)
_BAR_W = 104
_BAR_H = 16
_FILL_W = 98
_FILL_H = 10

_font = None


def _get_font():
    global _font
    if _font is None:
        _font = pico2d.load_font(_FONT_PATH, 26)
    return _font


def draw(cx, top_y, remaining, elapsed):
    if remaining <= 0.0:
        return
    bob = 4.0 * math.sin(elapsed * 10.0)
    bar_y = int(top_y - 50)
    text_y = int(top_y - 22 + bob)
    if remaining > 0.3 or int(elapsed * 10) % 2 == 0:
        ui.draw_text_outlined(_get_font(), cx, text_y, _TEXT, _TEXT_COLOR)
    frame_img = sprite.load('assets/ui_gauge_frame.png')
    fill_img = sprite.load('assets/ui_gauge_fill.png')
    frame_img.clip_composite_draw(0, 0, frame_img.w, frame_img.h, 0, '',
                                  int(cx), bar_y, _BAR_W, _BAR_H)
    fill_w = max(0, int(_FILL_W * remaining))
    if fill_w == 0:
        return
    src_w = max(1, int(fill_img.w * remaining))
    left = cx - _FILL_W // 2
    pico2d.SDL_SetTextureColorMod(fill_img.texture, 255, 200, 90)
    fill_img.clip_composite_draw(0, 0, src_w, fill_img.h, 0, '',
                                 int(left + fill_w // 2), bar_y, fill_w, _FILL_H)
    pico2d.SDL_SetTextureColorMod(fill_img.texture, 255, 255, 255)
