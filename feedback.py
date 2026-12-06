import math
import random
import pico2d
import sprite
import game_world

FLY_TIME = 0.65
FLASH_TIME = 0.3
_START_Y = 70.0
_HUD_Y = 990.0

_fliers = []
_flashes = []
_falls = 0


def reset():
    global _falls
    _fliers.clear()
    _flashes.clear()
    _falls = 0


def fall_count():
    return _falls


def _slot_x():
    left = sum(1 for e in game_world.get_enemies()
               if not (getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives')))
    if left > 5 or left <= 0:
        return 960.0
    return 960.0 + (left - 1) * 17


def on_enemy_fell(x):
    global _falls
    _falls += 1
    sx = max(60.0, min(1860.0, float(x)))
    _fliers.append({'sx': sx, 'tx': _slot_x(), 't': -0.08 * len(_fliers),
                    'spin': random.choice((-540.0, 540.0))})


def update(frame_time):
    for f in _fliers:
        f['t'] += frame_time
        if f['t'] >= FLY_TIME:
            _flashes.append({'x': f['tx'], 't': 0.0})
    _fliers[:] = [f for f in _fliers if f['t'] < FLY_TIME]
    for fl in _flashes:
        fl['t'] += frame_time
    _flashes[:] = [fl for fl in _flashes if fl['t'] < FLASH_TIME]


def _ease(k):
    return 1.0 - (1.0 - k) ** 3


def draw():
    skull = sprite.load('assets/ui_skull.png')
    for f in _fliers:
        if f['t'] < 0.0:
            continue
        k = min(1.0, f['t'] / FLY_TIME)
        e = _ease(k)
        x = f['sx'] + (f['tx'] - f['sx']) * e
        y = _START_Y + (_HUD_Y - _START_Y) * e + 260.0 * math.sin(math.pi * k)
        size = int(56 + (34 - 56) * k)
        rot = math.radians(f['spin'] * (1.0 - e))
        skull.composite_draw(rot, '', x, y, size, size)
    if not _flashes:
        return
    light = sprite.load('assets/light.png')
    pico2d.SDL_SetTextureBlendMode(light.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(light.texture, 255, 190, 90)
    for fl in _flashes:
        k = fl['t'] / FLASH_TIME
        pico2d.SDL_SetTextureAlphaMod(light.texture, int(230 * (1.0 - k)))
        s = int(60 + 80 * k)
        light.clip_composite_draw(0, 0, 256, 256, 0, '', fl['x'], _HUD_Y, s, s)
    pico2d.SDL_SetTextureColorMod(light.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(light.texture, 255)
    pico2d.SDL_SetTextureBlendMode(light.texture, pico2d.SDL_BLENDMODE_BLEND)
