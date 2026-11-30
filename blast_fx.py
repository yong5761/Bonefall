import math
import random
import pico2d
import sprite
import camera

_R = sprite.BLAST_RADIUS_SRC * sprite.DRAW_SCALE

_RING_LIFE      = 0.28
_SPARK_LIFE_MIN = 0.35
_SPARK_LIFE_MAX = 0.6
_SPARK_GRAVITY  = -1800.0
_SMOKE_LIFE     = 0.9
_SPARK_COUNT    = 20
_SMOKE_COUNT    = 6

_COLORS = {0: (255, 170, 80), 1: (170, 130, 255), 2: (160, 225, 255)}

_rings  = []
_sparks = []
_smokes = []


def spawn(x, y, blast_type):
    _rings.append([float(x), float(y), 0.0, blast_type])

    for _ in range(_SPARK_COUNT):
        if blast_type == 1:
            angle = random.uniform(0, 2 * math.pi)
            sx = x + math.cos(angle) * _R
            sy = y + math.sin(angle) * _R
            speed = random.uniform(900, 1300)
            vx = -math.cos(angle) * speed
            vy = -math.sin(angle) * speed
        else:
            if random.random() < 2.0 / 3.0:
                angle = random.uniform(0, math.pi)
            else:
                angle = random.uniform(math.pi, 2 * math.pi)
            speed = random.uniform(500, 1100)
            sx = float(x)
            sy = float(y)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
        life = random.uniform(_SPARK_LIFE_MIN, _SPARK_LIFE_MAX)
        size = random.randint(14, 24)
        _sparks.append([sx, sy, vx, vy, 0.0, life, size, blast_type, float(x), float(y)])

    for _ in range(_SMOKE_COUNT):
        lat = random.uniform(-40, 40)
        _smokes.append([float(x), float(y), lat, 0.0, blast_type])


def update(frame_time):
    alive = []
    for r in _rings:
        r[2] += frame_time
        if r[2] < _RING_LIFE:
            alive.append(r)
    _rings[:] = alive

    alive = []
    for s in _sparks:
        s[4] += frame_time
        if s[7] != 1:
            s[3] += _SPARK_GRAVITY * frame_time
        s[0] += s[2] * frame_time
        s[1] += s[3] * frame_time
        if s[4] >= s[5]:
            continue
        if s[7] == 1:
            dx = s[0] - s[8]
            dy = s[1] - s[9]
            if dx * dx + dy * dy <= 400:
                continue
        alive.append(s)
    _sparks[:] = alive

    alive = []
    for sm in _smokes:
        sm[3] += frame_time
        sm[1] += 60.0 * frame_time
        sm[0] += sm[2] * frame_time
        if sm[3] < _SMOKE_LIFE:
            alive.append(sm)
    _smokes[:] = alive


def draw_back():
    if not _smokes:
        return
    img = sprite.load('assets/light.png')
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
    for sm in _smokes:
        t = sm[3] / _SMOKE_LIFE
        alpha = int(150 * (1.0 - t))
        size = int(60 + 90 * t)
        rgb = (220, 235, 255) if sm[4] == 2 else (70, 58, 50)
        pico2d.SDL_SetTextureColorMod(img.texture, *rgb)
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        img.draw(int(sm[0] + camera.ox), int(sm[1] + camera.oy), size, size)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)


def draw_front():
    if _rings:
        img = sprite.load('assets/ui_icon_ring.png')
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
        for r in _rings:
            t = r[2] / _RING_LIFE
            alpha = int(230 * (1.0 - t))
            blast_type = r[3]
            if blast_type == 1:
                ease = t * t
                size = int(2 * _R * (1.0 - 0.8 * ease))
            else:
                ease = 1.0 - (1.0 - t) ** 2
                size = int(2 * _R * (0.25 + 0.75 * ease))
            pico2d.SDL_SetTextureColorMod(img.texture, *_COLORS[blast_type])
            pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
            img.draw(int(r[0] + camera.ox), int(r[1] + camera.oy), size, size)
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)

    if _sparks:
        img = sprite.load('assets/light.png')
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
        for s in _sparks:
            t = s[4] / s[5]
            alpha = int(255 * (1.0 - t))
            pico2d.SDL_SetTextureColorMod(img.texture, *_COLORS[s[7]])
            pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
            img.draw(int(s[0] + camera.ox), int(s[1] + camera.oy), s[6], s[6])
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def clear():
    _rings.clear()
    _sparks.clear()
    _smokes.clear()
