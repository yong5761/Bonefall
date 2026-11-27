import math
import random
import pico2d
import sprite
import camera

DUST_COUNT  = 28
EMBER_COUNT = 14
DRIP_COUNT  = 6
SNOW_COUNT  = 40

_LIGHT_PATH      = 'assets/light.png'
_DUST_COLOR_MINE = (230, 200, 160)
_DUST_COLOR_LOOP = (190, 205, 230)
_SNOW_COLOR      = (225, 238, 255)
_EMBER_COLOR     = (255, 150,  60)
_DRIP_COLOR      = (170, 210, 240)

_SCENE_BY_BG = {
    'background_mine.png':        'mine',
    'background_mine_deep.png':   'mine',
    'background_loop.png':        'loop',
    'background_loop_deep.png':   'loop',
    'background_ice.png':         'ice',
    'background_ice_deep.png':    'ice',
    'background_engine.png':      'engine',
    'background_engine_deep.png': 'engine',
    'background_boss.png':        'engine',
}

_scene = None
_dust  = []
_embers = []
_drips  = []
_time   = 0.0


def set_scene(bg_name):
    global _scene, _time
    _dust.clear()
    _embers.clear()
    _drips.clear()
    _time = 0.0
    _scene = _SCENE_BY_BG.get(bg_name)
    if _scene is None:
        return
    _init_dust()
    if _scene in ('mine', 'engine'):
        _init_embers()
    elif _scene == 'loop':
        _init_drips()


def clear():
    global _scene, _time
    _scene = None
    _time  = 0.0
    _dust.clear()
    _embers.clear()
    _drips.clear()


def _init_dust():
    for _ in range(DUST_COUNT if _scene != 'ice' else SNOW_COUNT):
        if _scene == 'ice':
            _dust.append([
                random.uniform(0, 1920),
                random.uniform(0, 1080),
                random.uniform(-20,   5),
                random.uniform(-60, -25),
                random.uniform(12,   26),
                random.randint(110, 190),
                random.uniform(0, math.pi * 2),
            ])
        else:
            _dust.append([
                random.uniform(0, 1920),
                random.uniform(0, 1080),
                random.uniform(-12, 12),
                random.uniform(  4, 16),
                random.uniform( 16, 34),
                random.randint( 60, 130),
                random.uniform(0, math.pi * 2),
            ])


def _init_embers():
    for _ in range(EMBER_COUNT):
        max_life = random.uniform(3.0, 6.0)
        _embers.append([
            random.uniform(0, 1920),
            random.uniform(0, 1080),
            random.uniform(40, 110),
            random.uniform(12,  22),
            random.uniform(0, max_life),
            max_life,
        ])


def _make_drip_xs():
    slot = (1680 - 240) / DRIP_COUNT
    xs = []
    for i in range(DRIP_COUNT):
        center = 240 + slot * (i + 0.5)
        xs.append(int(center + random.uniform(-20, 20)))
    return xs


def _init_drips():
    for x in _make_drip_xs():
        _drips.append([
            float(x),
            1060.0,
            0.0,
            random.uniform(1.5, 4.0),
        ])


def update(frame_time):
    global _time
    if _scene is None:
        return
    _time += frame_time
    _update_dust(frame_time)
    if _scene in ('mine', 'engine'):
        _update_embers(frame_time)
    elif _scene == 'loop':
        _update_drips(frame_time)


def _update_dust(frame_time):
    for d in _dust:
        d[0] += d[2] * frame_time + math.sin(d[6] + _time * 0.7) * 6 * frame_time
        d[1] += d[3] * frame_time
        # 세로 되감기
        if d[1] > 1080 + 20:
            d[1] = -20.0
            d[0] = random.uniform(0, 1920)
        elif d[1] < -20:
            d[1] = 1100.0
            d[0] = random.uniform(0, 1920)
        # 가로 되감기 (별개 if)
        if d[0] < -20:
            d[0] = 1940.0
        elif d[0] > 1940:
            d[0] = -20.0


def _update_embers(frame_time):
    for d in _embers:
        d[4] += frame_time
        if d[4] >= d[5]:
            d[0] = random.uniform(0, 1920)
            d[1] = random.uniform(0, 300)
            d[2] = random.uniform(40, 110)
            d[3] = random.uniform(12, 22)
            d[5] = random.uniform(3.0, 6.0)
            d[4] = 0.0
            continue
        d[0] += math.sin(d[4] * 2.5) * 14 * frame_time
        d[1] += d[2] * frame_time


def _update_drips(frame_time):
    for d in _drips:
        if d[3] > 0:
            d[3] -= frame_time
        else:
            d[2] += -1600 * frame_time
            d[1] += d[2] * frame_time
            if d[1] < 40:
                d[1] = 1060.0
                d[2] = 0.0
                d[3] = random.uniform(1.5, 4.0)


def draw():
    if _scene is None:
        return
    img = sprite.load(_LIGHT_PATH)

    if _scene == 'mine' or _scene == 'engine':
        dust_color = _DUST_COLOR_MINE
    elif _scene == 'loop':
        dust_color = _DUST_COLOR_LOOP
    else:
        dust_color = _SNOW_COLOR

    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.SDL_SetTextureColorMod(img.texture, *dust_color)
    for d in _dust:
        pico2d.SDL_SetTextureAlphaMod(img.texture, int(d[5]))
        img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                int(d[0] + camera.ox), int(d[1] + camera.oy),
                                int(d[4]), int(d[4]))

    if _scene in ('mine', 'engine'):
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
        pico2d.SDL_SetTextureColorMod(img.texture, *_EMBER_COLOR)
        for d in _embers:
            t = d[4] / d[5]
            if t < 0.2:
                alpha = int(255 * t / 0.2)
            elif t > 0.6:
                alpha = int(255 * (1.0 - t) / 0.4)
            else:
                alpha = 255
            pico2d.SDL_SetTextureAlphaMod(img.texture, max(0, min(255, alpha)))
            img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                    int(d[0] + camera.ox), int(d[1] + camera.oy),
                                    int(d[3]), int(d[3]))

    if _scene == 'loop':
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
        pico2d.SDL_SetTextureColorMod(img.texture, *_DRIP_COLOR)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 220)
        for d in _drips:
            if d[3] > 0:
                continue
            img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                    int(d[0] + camera.ox), int(d[1] + camera.oy),
                                    12, 12)

    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
