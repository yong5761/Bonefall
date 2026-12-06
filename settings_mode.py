import pico2d
import game_framework
import save_data
import sprite
import ui
import sound
import bgm

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_ROWS = (('bgm', 'BGM'), ('sfx', 'SFX'))
_ROW_YS = (600, 470)
_LABEL_X = 720
_BAR_CX = 990
_BAR_W = 380
_SEG_GAP = 4
_STEPS = 10
_ORANGE = (0xE0, 0x89, 0x3A)
_WHITE = (0xEC, 0xE8, 0xE1)
_DIM = (0x94, 0xA5, 0xB4)

_bg = None
_title = None
_font = None
_font_hint = None
_sel = 0


def init():
    global _bg, _font, _font_hint, _sel, _title
    _bg = pico2d.load_image('assets/menu_bg.png')
    _title = pico2d.load_image('assets/menu_items.png')
    _font = pico2d.load_font(_FONT_PATH, 36)
    _font_hint = pico2d.load_font(_FONT_PATH, 22)
    _sel = 0


def finish():
    global _bg, _font, _font_hint, _title
    _bg = None
    _title = None
    _font = None
    _font_hint = None


def update():
    pass


def _slice3(path, cx, cy, w, cap):
    img = sprite.load(path)
    sw, sh = img.w, img.h
    left = cx - w // 2
    img.clip_draw(0, 0, cap, sh, left + cap / 2, cy, cap, sh)
    img.clip_draw(cap, 0, sw - 2 * cap, sh, cx, cy, w - 2 * cap, sh)
    img.clip_draw(sw - cap, 0, cap, sh, left + w - cap / 2, cy, cap, sh)


def _draw_row(i, key, label, y):
    selected = i == _sel
    value = save_data.get_setting(key)
    color = _ORANGE if selected else _WHITE
    ui.draw_text_outlined(_font, _LABEL_X, y, label, color)
    _slice3('assets/ui_gauge_frame.png', _BAR_CX, y, _BAR_W, 6)
    ix0 = _BAR_CX - _BAR_W // 2 + 6
    ix1 = _BAR_CX + _BAR_W // 2 - 6
    seg = (ix1 - ix0 - (_STEPS - 1) * _SEG_GAP) / _STEPS
    for s in range(_STEPS):
        x0 = int(ix0 + s * (seg + _SEG_GAP))
        x1 = int(x0 + seg)
        if s < value:
            c = _ORANGE if selected else (0xB8, 0x6E, 0x30)
            pico2d.draw_rectangle(x0, y - 10, x1, y + 10, c[0], c[1], c[2], 255, filled=True)
            pico2d.draw_rectangle(x0, y + 4, x1, y + 10, 0xF5, 0xB0, 0x6A, 255, filled=True)
        else:
            pico2d.draw_rectangle(x0, y - 10, x1, y + 10, 0x34, 0x28, 0x26, 255, filled=True)
    ui.draw_text_outlined(_font, _BAR_CX + _BAR_W // 2 + 60, y, f'{value * 10}%', color)
    if selected:
        ui.draw_text_outlined(_font, _LABEL_X - 60, y, '▸', _ORANGE)


def render():
    _bg.draw(960, 540)
    _title.clip_draw(0, _title.h - 400, _title.w, 100, 960, 720, 600, 100)
    for i, (key, label) in enumerate(_ROWS):
        _draw_row(i, key, label, _ROW_YS[i])
    ui.draw_text_outlined(_font_hint, 960, 340,
                          '↑ ↓  선택      ← →  조절      ESC  뒤로',
                          _DIM)
    pico2d.update_canvas()


def _change(delta):
    key = _ROWS[_sel][0]
    v = save_data.get_setting(key) + delta
    if v < 0 or v > _STEPS:
        return
    save_data.set_setting(key, v)
    if key == 'bgm':
        bgm.apply_volume()
        sound.play('ui_move')
    else:
        sound.apply_volume()
        sound.play('skull_pop')


def handle_events():
    global _sel
    for event in pico2d.get_events():
        if event.type == pico2d.SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE or event.key == pico2d.SDLK_RETURN:
                sound.play('ui_select')
                game_framework.pop_mode()
                return
            elif event.key == pico2d.SDLK_UP:
                _sel = (_sel - 1) % len(_ROWS)
                sound.play('ui_move')
            elif event.key == pico2d.SDLK_DOWN:
                _sel = (_sel + 1) % len(_ROWS)
                sound.play('ui_move')
            elif event.key == pico2d.SDLK_LEFT:
                _change(-1)
            elif event.key == pico2d.SDLK_RIGHT:
                _change(1)


def pause():
    pass


def resume():
    pass
