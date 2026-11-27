import math
import random
import pico2d
import sprite
import camera

_LIGHTS_BY_BG = {
    'background_mine.png': [
        (178,  543, 230, (255, 170,  80)),
        (968,  543, 230, (255, 170,  80)),
        (1664, 543, 230, (255, 170,  80)),
    ],
    'background_mine_deep.png': [
        (367,  690, 230, (255, 170,  80)),
        (1292, 669, 230, (255, 170,  80)),
        (1800, 617, 230, (255, 170,  80)),
    ],
    'background_loop.png': [
        (488,  865, 190, (255, 150,  60)),
        (1662, 825, 190, (255, 150,  60)),
        (712,  502, 140, (255, 140,  50)),
        (900,  518, 140, (255, 140,  50)),
        (1110, 575, 140, (255, 140,  50)),
    ],
    'background_loop_deep.png': [
        (811,  638, 190, (255, 150,  60)),
        (1476, 898, 190, (255, 150,  60)),
    ],
    'background_ice.png': [
        (202,  558, 200, (150, 200, 255)),
        (945,  662, 200, (150, 200, 255)),
        (1703, 565, 200, (150, 200, 255)),
    ],
    'background_ice_deep.png': [
        (379,  805, 180, (120, 200, 255)),
        (723,  391, 180, (120, 200, 255)),
        (1711, 529, 180, (120, 200, 255)),
    ],
    'background_engine.png': [
        (480,  654, 260, (255, 140,  50)),
        (1848, 612, 260, (255, 140,  50)),
    ],
    'background_engine_deep.png': [
        (219,  744, 240, (255, 140,  50)),
        (1175, 310, 240, (255, 140,  50)),
    ],
    'background_boss.png': [
        (995,  480, 380, (255, 120,  40)),
        (995,  330, 220, (255, 120,  40)),
    ],
}

_lights = []   # [x, y, size, color, phase1, phase2]
_elapsed = 0.0


def set_scene(bg_name):
    global _elapsed
    _lights.clear()
    _elapsed = 0.0
    for x, y, size, color in _LIGHTS_BY_BG.get(bg_name, []):
        _lights.append([x, y, size, color,
                        random.uniform(0, math.pi * 2),
                        random.uniform(0, math.pi * 2)])


def clear():
    global _elapsed
    _lights.clear()
    _elapsed = 0.0


def update(frame_time):
    global _elapsed
    _elapsed += frame_time


def draw():
    if not _lights:
        return
    img = sprite.load('assets/light.png')
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    for x, y, size, color, phase1, phase2 in _lights:
        a = (110
             + 25 * math.sin(_elapsed * 2.3 + phase1)
             + 15 * math.sin(_elapsed * 7.1 + phase2))
        s = size * (1.0 + 0.04 * math.sin(_elapsed * 1.7 + phase1))
        pico2d.SDL_SetTextureColorMod(img.texture, *color)
        pico2d.SDL_SetTextureAlphaMod(img.texture, max(0, min(255, int(a))))
        img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                int(x + camera.ox), int(y + camera.oy),
                                int(s), int(s))
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
