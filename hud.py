import pico2d
import sprite
import ui
import bomb
import game_world

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_INTRO_TIME = 1.6

_hud_font = None
_intro_font = None


def init():
    global _hud_font, _intro_font
    _hud_font = pico2d.load_font(_FONT_PATH, 22)
    _intro_font = pico2d.load_font(_FONT_PATH, 64)


def finish():
    global _hud_font, _intro_font
    _hud_font = None
    _intro_font = None


def draw(stage_idx, intro_elapsed):
    sprite.load('assets/hud_bar.png').draw(960, 1000)
    bomb_img = sprite.load(('assets/ui_bomb_push.png',
                            'assets/ui_bomb_pull.png',
                            'assets/ui_bomb_ice.png')[bomb.get_type()])
    bomb_img.draw(90, 1005)
    sprite.load('assets/ui_icon_ring.png').draw(90, 990)
    sprite.load('assets/ui_panel.png').draw(250, 990)
    sprite.load('assets/ui_panel.png').draw(1830, 990)
    color = (0xEC, 0xE8, 0xE1)
    left = len(game_world.get_enemies())
    if 0 < left <= 5:
        skull = sprite.load('assets/ui_skull.png')
        start = 250 - (left - 1) * 17
        for i in range(left):
            skull.draw(start + i * 34, 990, 30, 30)
    elif left > 5:
        ui.draw_text_outlined(_hud_font, 250, 990, f'적 {left}', color)
    ui.draw_text_outlined(_hud_font, 1830, 990, f'STAGE {stage_idx + 1}', color)
    _draw_intro(stage_idx, intro_elapsed)


def _draw_intro(stage_idx, intro_elapsed):
    if intro_elapsed >= _INTRO_TIME:
        return
    fade_start = _INTRO_TIME - 0.6
    t = 0.0 if intro_elapsed < fade_start else (intro_elapsed - fade_start) / 0.6
    base = (0xEC, 0xE8, 0xE1)
    dark = (0x1A, 0x14, 0x11)
    color = tuple(int(base[i] + (dark[i] - base[i]) * t) for i in range(3))
    ui.draw_text_outlined(_intro_font, 960, 640, f'STAGE {stage_idx + 1}', color)
