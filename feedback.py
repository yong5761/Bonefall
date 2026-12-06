import math
import random
import pico2d
import sprite
import game_world
import camera
import sound

SHAKE_TIME = 0.45
SHARD_TIME = 0.7
FLASH_TIME = 0.25
_HUD_Y = 990.0
_SKULL = 30
_GRAVITY = -1500.0

_dying = []
_shards = []
_flashes = []
_falls = 0


def reset():
    global _falls
    _dying.clear()
    _shards.clear()
    _flashes.clear()
    _falls = 0


def fall_count():
    return _falls


def pending():
    return len(_dying)


def _alive_count():
    return sum(1 for e in game_world.get_enemies()
               if not (getattr(e, 'IS_BOSS', False) and hasattr(e, '_lives')))


def slot_x(i, n):
    if n > 5 or n <= 0:
        return 960.0
    return 960.0 - (n - 1) * 17 + i * 34


def on_enemy_fell(x):
    global _falls
    _falls += 1
    _dying.append({'t': -0.15 * len(_dying)})


def _burst(x):
    for qx in (0, 1):
        for qy in (0, 1):
            ang = math.atan2(qy - 0.5, qx - 0.5)
            spd = random.uniform(220.0, 380.0)
            _shards.append({'x': x + (qx - 0.5) * 10, 'y': _HUD_Y + (qy - 0.5) * 10,
                            'vx': math.cos(ang) * spd, 'vy': math.sin(ang) * spd + 260.0,
                            'rot': 0.0, 'vr': random.uniform(-900.0, 900.0),
                            'sx': qx * 20, 'sy': qy * 20, 'sw': 20, 'size': 18, 't': 0.0})
    for _ in range(5):
        ang = random.uniform(0.0, math.tau)
        spd = random.uniform(150.0, 420.0)
        _shards.append({'x': x, 'y': _HUD_Y, 'vx': math.cos(ang) * spd,
                        'vy': math.sin(ang) * spd + 200.0,
                        'rot': 0.0, 'vr': random.uniform(-1200.0, 1200.0),
                        'sx': random.choice((0, 10, 20)), 'sy': random.choice((0, 10, 20)),
                        'sw': 12, 'size': random.choice((7, 9, 11)), 't': 0.0})
    _flashes.append({'x': x, 't': 0.0})
    camera.shake(4, 0.12, 0, 1)
    sound.play('skull_pop')


def update(frame_time):
    for d in _dying:
        d['t'] += frame_time
    if _dying and _dying[0]['t'] >= SHAKE_TIME:
        n = _alive_count() + len(_dying)
        _burst(slot_x(n - len(_dying), n))
        _dying.pop(0)
    for s in _shards:
        s['t'] += frame_time
        s['vy'] += _GRAVITY * frame_time
        s['x'] += s['vx'] * frame_time
        s['y'] += s['vy'] * frame_time
        s['rot'] += s['vr'] * frame_time
    _shards[:] = [s for s in _shards if s['t'] < SHARD_TIME]
    for fl in _flashes:
        fl['t'] += frame_time
    _flashes[:] = [fl for fl in _flashes if fl['t'] < FLASH_TIME]


def draw():
    skull = sprite.load('assets/ui_skull.png')
    n = _alive_count() + len(_dying)
    base = n - len(_dying)
    for i, d in enumerate(_dying):
        x = slot_x(base + i, n)
        t = max(0.0, d['t'])
        k = t / SHAKE_TIME
        amp = 1.5 + 3.5 * k
        jx = random.uniform(-amp, amp) if t > 0.0 else 0.0
        jy = random.uniform(-amp, amp) if t > 0.0 else 0.0
        red = int(255 * k)
        pico2d.SDL_SetTextureColorMod(skull.texture, 255, 255 - red // 2, 255 - red)
        size = int(_SKULL * (1.0 + 0.25 * k))
        skull.composite_draw(math.radians(jx * 3.0), '', x + jx, _HUD_Y + jy, size, size)
    pico2d.SDL_SetTextureColorMod(skull.texture, 255, 255, 255)
    for s in _shards:
        a = 1.0 - s['t'] / SHARD_TIME
        pico2d.SDL_SetTextureAlphaMod(skull.texture, int(255 * a))
        skull.clip_composite_draw(s['sx'], s['sy'], s['sw'], s['sw'], math.radians(s['rot']), '',
                                  s['x'], s['y'], s['size'], s['size'])
    pico2d.SDL_SetTextureAlphaMod(skull.texture, 255)
    if not _flashes:
        return
    light = sprite.load('assets/light.png')
    pico2d.SDL_SetTextureBlendMode(light.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(light.texture, 255, 200, 120)
    for fl in _flashes:
        k = fl['t'] / FLASH_TIME
        pico2d.SDL_SetTextureAlphaMod(light.texture, int(255 * (1.0 - k)))
        sz = int(50 + 90 * k)
        light.clip_composite_draw(0, 0, 256, 256, 0, '', fl['x'], _HUD_Y, sz, sz)
    pico2d.SDL_SetTextureColorMod(light.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(light.texture, 255)
    pico2d.SDL_SetTextureBlendMode(light.texture, pico2d.SDL_BLENDMODE_BLEND)
