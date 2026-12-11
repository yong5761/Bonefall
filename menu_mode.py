import pico2d
import game_framework
import save_data
import stage
import sound

_bg = None
_items = None
_items_sel = None
_sel = 0

_ITEM_COUNT = 5
_PANEL_CX = 960
_PANEL_CY = 540
_PANEL_H = 450
_ITEM_H = 90
_SRC_H = 100
_ITEM_W = 540


def init():
    global _bg, _items, _items_sel, _sel
    _bg = pico2d.load_image('assets/menu_bg.png')
    _items = pico2d.load_image('assets/menu_items.png')
    _items_sel = pico2d.load_image('assets/menu_items_sel.png')
    _sel = 0
    import bgm
    bgm.play('title')


def finish():
    global _bg, _items, _items_sel
    _bg = None
    _items = None
    _items_sel = None


def update():
    pass


def render():
    _bg.draw(_PANEL_CX, _PANEL_CY)
    top_y = _PANEL_CY + _PANEL_H // 2
    for i in range(_ITEM_COUNT):
        item_y = top_y - _ITEM_H // 2 - i * _ITEM_H
        src_bottom = _items.h - (i + 1) * _SRC_H
        sheet = _items_sel if i == _sel else _items
        sheet.clip_draw(0, src_bottom, sheet.w, _SRC_H, _PANEL_CX, item_y, _ITEM_W, _ITEM_H)
    pico2d.update_canvas()


def handle_events():
    global _sel
    import title_mode
    for event in pico2d.get_events():
        if event.type == pico2d.SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_ESCAPE:
                game_framework.change_mode(title_mode)
                return
            elif event.key == pico2d.SDLK_UP:
                _sel = (_sel - 1) % _ITEM_COUNT
                sound.play('ui_move')
            elif event.key == pico2d.SDLK_DOWN:
                _sel = (_sel + 1) % _ITEM_COUNT
                sound.play('ui_move')
            elif event.key == pico2d.SDLK_RETURN:
                sound.play('ui_select')
                _execute()
                return


def pause():
    pass


def resume():
    pass


def _execute():
    import play_mode
    if _sel == 0:
        play_mode.start_stage = 0
        play_mode.carry_time = True
        save_data.save_play_time(0.0)
        game_framework.change_mode(play_mode)
        return
    elif _sel == 1:
        play_mode.start_stage = min(save_data.load(), stage.STAGE_COUNT - 1)
        play_mode.carry_time = True
        game_framework.change_mode(play_mode)
        return
    elif _sel == 2:
        import stage_select_mode
        game_framework.push_mode(stage_select_mode)
        return
    elif _sel == 3:
        import settings_mode
        game_framework.push_mode(settings_mode)
        return
    elif _sel == 4:
        game_framework.quit()
        return
