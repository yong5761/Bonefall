import pico2d
import ui

_SLIDE_TIME = 0.25
_FADE_TIME = 0.2
_BAR_H = 110

_active = False
_elapsed = 0.0
_duration = 0.0
_title = ''
_font = None


def start_letterbox(duration, title):
    global _active, _elapsed, _duration, _title, _font
    _active = True
    _elapsed = 0.0
    _duration = float(duration)
    _title = title
    if _font is None:
        _font = pico2d.load_font('assets/fonts/Galmuri11.ttf', 22)


def clear():
    global _active
    _active = False


def is_active():
    return _active


def update(frame_time):
    global _elapsed, _active
    if not _active:
        return
    _elapsed += frame_time
    if _elapsed >= _duration:
        _active = False


def draw():
    if not _active:
        return

    slide_in = min(_elapsed / _SLIDE_TIME, 1.0)
    slide_out_elapsed = _elapsed - (_duration - _SLIDE_TIME)
    slide_out = max(0.0, min(slide_out_elapsed / _SLIDE_TIME, 1.0))
    bar_h = int(_BAR_H * slide_in * (1.0 - slide_out))

    if bar_h <= 0:
        return

    pico2d.SDL_SetRenderDrawBlendMode(pico2d.pico2d.renderer, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.draw_rectangle(0, 0, 1920, bar_h, 0, 0, 0, 255, filled=True)
    pico2d.draw_rectangle(0, 1080 - bar_h, 1920, 1080, 0, 0, 0, 255, filled=True)
    pico2d.SDL_SetRenderDrawBlendMode(pico2d.pico2d.renderer, pico2d.SDL_BLENDMODE_NONE)

    if _font is not None and slide_in >= 1.0 and slide_out_elapsed <= 0.0:
        alpha_t = min((_elapsed - _SLIDE_TIME) / _FADE_TIME, 1.0)
        r = int(0xEC * alpha_t)
        g = int(0xE8 * alpha_t)
        b = int(0xE1 * alpha_t)
        ui.draw_text_outlined(_font, 960, _BAR_H // 2, _title, (r, g, b))
