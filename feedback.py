import math
import pico2d
import sprite
import camera

COMBO_WINDOW = 1.2
POP_TIME = 1.1

_IMAGES = {
    1: 'assets/txt_out.png',
    2: 'assets/txt_double.png',
    3: 'assets/txt_triple.png',
    4: 'assets/txt_multi.png',
}

_pops = []
_combo = 0
_since_last = 99.0
_falls = 0


def reset():
    global _combo, _since_last, _falls
    _pops.clear()
    _combo = 0
    _since_last = 99.0
    _falls = 0


def fall_count():
    return _falls


def on_enemy_fell(x):
    global _combo, _since_last, _falls
    _falls += 1
    if _since_last <= COMBO_WINDOW:
        _combo += 1
    else:
        _combo = 1
    _since_last = 0.0
    if _combo >= 2:
        _pops[:] = [p for p in _pops if p['combo'] < 2]
        camera.shake(6 + 3 * min(_combo, 4), 0.25, 0, 1)
    px = max(240.0, min(1680.0, float(x)))
    _pops.append({'path': _IMAGES[min(_combo, 4)], 'x': px, 'y': 300.0 if _combo < 2 else 640.0,
                  't': 0.0, 'combo': _combo})


def update(frame_time):
    global _since_last
    _since_last += frame_time
    for p in _pops:
        p['t'] += frame_time
    _pops[:] = [p for p in _pops if p['t'] < POP_TIME]


def _punch(t):
    if t < 0.12:
        k = t / 0.12
        return 1.7 - 0.85 * k
    if t < 0.22:
        k = (t - 0.12) / 0.1
        return 0.85 + 0.15 * k
    return 1.0


def draw():
    for p in _pops:
        img = sprite.load(p['path'])
        t = p['t']
        s = _punch(t)
        alpha = 255 if t < POP_TIME - 0.3 else int(255 * (POP_TIME - t) / 0.3)
        y = p['y'] + 50.0 * min(t / POP_TIME, 1.0)
        wob = math.radians(4.0 * math.sin(t * 30.0) * max(0.0, 1.0 - t / 0.3)) if p['combo'] >= 2 else 0.0
        pico2d.SDL_SetTextureAlphaMod(img.texture, max(0, alpha))
        img.composite_draw(wob, '', int(p['x'] + camera.ox), int(y + camera.oy), int(img.w * s), int(img.h * s))
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
