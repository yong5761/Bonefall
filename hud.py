import math
import pico2d
import sprite
import ui
import bomb
import game_world

_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
_INTRO_TIME = 1.6
_SLOT_ANIM_TIME = 0.12
_LEVER_BOUNCE_TIME = 0.25

_SLOT_XS = (205, 285, 365)
_SLOT_Y = 1000
_ICON_W, _ICON_H = 72, 102
_SCALE_NORMAL = 0.60
_SCALE_SEL = 0.72
_SCALE_BOUNCE_START = 0.85

_LEV_SRC_W, _LEV_SRC_H = 48, 64
_SCALE_LEV = 1.0

_GAUGE_X, _GAUGE_Y = 285, 952
_GAUGE_FRAME_W, _GAUGE_FRAME_H = 176, 32
_GAUGE_FILL_W, _GAUGE_FILL_H = 164, 20

_hud_font = None
_hud_font_small = None
_intro_font = None

_hud_time = 0.0
_prev_bomb_type = -1
_slot_anim_elapsed = 0.0

_enemies_cleared = False
_lever_bounce_elapsed = 0.0
_lever_pulse_elapsed = 0.0


def init():
    global _hud_font, _hud_font_small, _intro_font
    _hud_font = pico2d.load_font(_FONT_PATH, 22)
    _hud_font_small = pico2d.load_font(_FONT_PATH, 18)
    _intro_font = pico2d.load_font(_FONT_PATH, 64)


def finish():
    global _hud_font, _hud_font_small, _intro_font
    _hud_font = None
    _hud_font_small = None
    _intro_font = None


def on_load_stage():
    global _enemies_cleared, _lever_bounce_elapsed, _lever_pulse_elapsed, _prev_bomb_type
    _enemies_cleared = False
    _lever_bounce_elapsed = 0.0
    _lever_pulse_elapsed = 0.0
    _prev_bomb_type = -1


def update(frame_time):
    global _hud_time, _prev_bomb_type, _slot_anim_elapsed
    global _enemies_cleared, _lever_bounce_elapsed, _lever_pulse_elapsed

    _hud_time += frame_time

    curr_type = bomb.get_type()
    if _prev_bomb_type != -1 and curr_type != _prev_bomb_type:
        _slot_anim_elapsed = _SLOT_ANIM_TIME
    _prev_bomb_type = curr_type
    if _slot_anim_elapsed > 0.0:
        _slot_anim_elapsed = max(0.0, _slot_anim_elapsed - frame_time)

    curr_cleared = len(game_world.get_enemies()) == 0
    if curr_cleared and not _enemies_cleared:
        _enemies_cleared = True
        _lever_bounce_elapsed = _LEVER_BOUNCE_TIME
    if _lever_bounce_elapsed > 0.0:
        _lever_bounce_elapsed = max(0.0, _lever_bounce_elapsed - frame_time)
    if _enemies_cleared:
        _lever_pulse_elapsed += frame_time


def draw(stage_idx, intro_elapsed, attempt):
    sprite.load('assets/hud_bar.png').draw(960, 1000)
    _draw_bomb_ring()
    _draw_bomb_slots()
    _draw_gauge()
    _draw_enemies_panel()
    _draw_lever()
    _draw_stage_panel(stage_idx, attempt)
    _draw_intro(stage_idx, intro_elapsed)


def _draw_bomb_ring():
    bomb_img = sprite.load(('assets/ui_bomb_push.png',
                            'assets/ui_bomb_pull.png',
                            'assets/ui_bomb_ice.png')[bomb.get_type()])
    bomb_img.draw(90, 1005)
    sprite.load('assets/ui_icon_ring.png').draw(90, 990)


def _draw_bomb_slots():
    _PATHS = ('assets/ui_bomb_push.png',
              'assets/ui_bomb_pull.png',
              'assets/ui_bomb_ice.png')
    curr_type = bomb.get_type()
    for i, cx in enumerate(_SLOT_XS):
        img = sprite.load(_PATHS[i])
        if i == curr_type:
            if _slot_anim_elapsed > 0.0:
                t = _slot_anim_elapsed / _SLOT_ANIM_TIME
                scale = _SCALE_SEL + (_SCALE_BOUNCE_START - _SCALE_SEL) * t
            else:
                scale = _SCALE_SEL
            alpha = 255
        else:
            scale = _SCALE_NORMAL
            alpha = 130
        w = int(_ICON_W * scale)
        h = int(_ICON_H * scale)
        if alpha < 255:
            pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        img.clip_composite_draw(0, 0, _ICON_W, _ICON_H, 0, '', cx, _SLOT_Y, w, h)
        if alpha < 255:
            pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
        if i == curr_type:
            icon_bottom = _SLOT_Y - h // 2
            lx = cx - w // 2
            rx = cx + w // 2
            pico2d.draw_rectangle(lx, icon_bottom - 3, rx, icon_bottom,
                                  220, 170, 70, 255, filled=True)


def _draw_gauge():
    active = bomb.get_active()
    if active is None:
        return
    frame_img = sprite.load('assets/ui_gauge_frame.png')
    fill_img = sprite.load('assets/ui_gauge_fill.png')
    frame_img.clip_composite_draw(0, 0, _GAUGE_FRAME_W, _GAUGE_FRAME_H, 0, '',
                                  _GAUGE_X, _GAUGE_Y,
                                  _GAUGE_FRAME_W, _GAUGE_FRAME_H)
    remaining = max(0.0, 1.0 - active.fuse / bomb.FUSE_TIME)
    fill_w = max(0, int(_GAUGE_FILL_W * remaining))
    if fill_w == 0:
        return
    fill_left = _GAUGE_X - _GAUGE_FILL_W // 2
    dest_cx = fill_left + fill_w // 2
    if active.fuse_hold and active.state == bomb.FALLING:
        pico2d.SDL_SetTextureColorMod(fill_img.texture, 120, 200, 240)
    alpha = 255
    if remaining < 0.3:
        alpha = 255 if int(_hud_time * 8) % 2 == 0 else 140
    pico2d.SDL_SetTextureAlphaMod(fill_img.texture, alpha)
    fill_img.clip_composite_draw(0, 0, fill_w, _GAUGE_FILL_H, 0, '',
                                 dest_cx, _GAUGE_Y, fill_w, _GAUGE_FILL_H)
    pico2d.SDL_SetTextureColorMod(fill_img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(fill_img.texture, 255)


def _draw_enemies_panel():
    sprite.load('assets/ui_panel.png').draw(960, 990)
    color = (0xEC, 0xE8, 0xE1)
    bosses = [e for e in game_world.get_enemies()
              if getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives')]
    if bosses:
        boss = bosses[0]
        lives = boss._lives
        total = sprite.BOSS_LIVES
        skull = sprite.load('assets/ui_skull.png')
        start = 960 - (total - 1) * 17
        for i in range(total):
            if i < lives:
                pico2d.SDL_SetTextureColorMod(skull.texture, 220, 130, 120)
                pico2d.SDL_SetTextureAlphaMod(skull.texture, 255)
            else:
                pico2d.SDL_SetTextureColorMod(skull.texture, 90, 70, 65)
                pico2d.SDL_SetTextureAlphaMod(skull.texture, 160)
            skull.draw(start + i * 34, 990, 30, 30)
        pico2d.SDL_SetTextureColorMod(skull.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(skull.texture, 255)
        return
    left = sum(1 for e in game_world.get_enemies()
               if not (getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives')))
    if 0 < left <= 5:
        skull = sprite.load('assets/ui_skull.png')
        start = 960 - (left - 1) * 17
        for i in range(left):
            skull.draw(start + i * 34, 990, 30, 30)
    elif left > 5:
        ui.draw_text_outlined(_hud_font, 960, 990, f'적 {left}', color)


def _draw_boss_lives():
    bosses = [e for e in game_world.get_enemies()
              if getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives')]
    if not bosses:
        return
    boss = bosses[0]
    lives = boss._lives
    total = sprite.BOSS_LIVES
    skull = sprite.load('assets/ui_skull.png')
    start_x = 960 - (total - 1) * 24
    for i in range(total):
        if i < lives:
            pico2d.SDL_SetTextureColorMod(skull.texture, 220, 130, 120)
            pico2d.SDL_SetTextureAlphaMod(skull.texture, 255)
        else:
            pico2d.SDL_SetTextureColorMod(skull.texture, 90, 70, 65)
            pico2d.SDL_SetTextureAlphaMod(skull.texture, 160)
        skull.draw(start_x + i * 48, 948, 40, 40)
    pico2d.SDL_SetTextureColorMod(skull.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(skull.texture, 255)


def _draw_lever():
    if not game_world.get_levers():
        return
    if _lever_bounce_elapsed > 0.0:
        t = _lever_bounce_elapsed / _LEVER_BOUNCE_TIME
        scale = _SCALE_LEV + (1.3 - _SCALE_LEV) * t
    else:
        scale = _SCALE_LEV
    out_w = int(_LEV_SRC_W * scale)
    out_h = int(_LEV_SRC_H * scale)
    img = sprite.load(sprite.SHEETS['lever'][0])
    alpha = 150 if game_world.get_enemies() else 255
    pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    img.clip_composite_draw(0, 0, _LEV_SRC_W, _LEV_SRC_H, 0, '',
                            1100, 990, out_w, out_h)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    if _enemies_cleared:
        light_img = sprite.load('assets/light.png')
        pulse = int(170 + 50 * math.sin(_lever_pulse_elapsed * 2 * math.pi / 1.2))
        pulse = max(0, min(255, pulse))
        pico2d.SDL_SetTextureBlendMode(light_img.texture, pico2d.SDL_BLENDMODE_ADD)
        pico2d.SDL_SetTextureColorMod(light_img.texture, 120, 200, 255)
        pico2d.SDL_SetTextureAlphaMod(light_img.texture, pulse)
        light_img.clip_composite_draw(0, 0, 256, 256, 0, '', 1080, 990, 90, 90)
        pico2d.SDL_SetTextureColorMod(light_img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureBlendMode(light_img.texture, pico2d.SDL_BLENDMODE_BLEND)
        pico2d.SDL_SetTextureAlphaMod(light_img.texture, 255)


def _draw_stage_panel(stage_idx, attempt):
    sprite.load('assets/ui_panel.png').draw(1830, 990)
    color = (0xEC, 0xE8, 0xE1)
    ui.draw_text_outlined(_hud_font, 1830, 990, f'STAGE {stage_idx + 1}', color)
    ui.draw_text_outlined(_hud_font_small, 1830, 948, f'시도 {attempt}', (190, 180, 165))


def _draw_intro(stage_idx, intro_elapsed):
    if intro_elapsed >= _INTRO_TIME:
        return
    fade_start = _INTRO_TIME - 0.6
    t = 0.0 if intro_elapsed < fade_start else (intro_elapsed - fade_start) / 0.6
    base = (0xEC, 0xE8, 0xE1)
    dark = (0x1A, 0x14, 0x11)
    color = tuple(int(base[i] + (dark[i] - base[i]) * t) for i in range(3))
    ui.draw_text_outlined(_intro_font, 960, 640, f'STAGE {stage_idx + 1}', color)
