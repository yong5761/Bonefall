import pico2d
import game_framework
import sprite
import ui

total_time = 0.0

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_COLOR = (0xEC, 0xE8, 0xE1)
_ACCENT = (0xFF, 0xC4, 0x3C)
_BLINK_HALF = 0.4

_image = None
_font = None
_font_small = None
_start = 0.0


def init():
    global _image, _font, _font_small, _start
    _image = pico2d.load_image('assets/title_screen.png')
    _font = pico2d.load_font(_FONT_PATH, 40)
    _font_small = pico2d.load_font(_FONT_PATH, 30)
    _start = pico2d.get_time()
    import bgm
    bgm.play('title')


def finish():
    global _image, _font, _font_small
    _image = None
    _font = None
    _font_small = None


def update():
    pass


def _scale(t):
    if t < 0.3:
        return 2.4 - 1.5 * (t / 0.3)
    if t < 0.5:
        return 0.9 + 0.1 * ((t - 0.3) / 0.2)
    return 1.0


def render():
    t = pico2d.get_time() - _start
    _image.draw(960, 540)
    r = pico2d.pico2d.renderer
    pico2d.SDL_SetRenderDrawBlendMode(r, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.draw_rectangle(0, 0, 1920, 1080, 0, 0, 0, int(170 * min(t / 0.8, 1.0)), filled=True)
    pico2d.SDL_SetRenderDrawBlendMode(r, pico2d.SDL_BLENDMODE_NONE)
    img = sprite.load('assets/txt_end.png')
    s = _scale(t)
    img.composite_draw(0, '', 960, 640, int(img.w * s), int(img.h * s))
    if t > 0.8:
        m, sec = int(total_time) // 60, int(total_time) % 60
        ui.draw_text_outlined(_font, 960, 450, 'THANK YOU FOR PLAYING', _COLOR)
        ui.draw_text_outlined(_font_small, 960, 380, f'플레이 시간 {m}:{sec:02d}', _ACCENT)
    if t > 1.6 and int(t / _BLINK_HALF) % 2 == 0:
        ui.draw_text_outlined(_font_small, 960, 160, 'Press Enter', _COLOR)
    pico2d.update_canvas()


def handle_events():
    import title_mode
    for event in pico2d.get_events():
        if event.type == pico2d.SDL_QUIT:
            game_framework.quit()
            return
        if event.type == pico2d.SDL_KEYDOWN and event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_ESCAPE):
            if pico2d.get_time() - _start > 1.0:
                game_framework.change_mode(title_mode)
                return
