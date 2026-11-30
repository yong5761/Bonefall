"""서리 망령 그리기 모듈. boss_anim.Spring 사용."""
import math
import pico2d
import sprite
import camera
import blast_fx
from boss_anim import Spring
from frost_wraith import (FLOAT, SHATTER, GROUNDED, RECOVER, GONE,
                          _ATK_FIST, _ATK_BREATH, _ATK_SWEEP,
                          _FLOAT_Y, _FIST_TRACK_T, _FIST_PAUSE_T,
                          _SWEEP_WARN_T)

_LIGHT = 'assets/light.png'

# Head asset paths
_HEAD_PATHS = [
    'assets/wraith_head.png',
    'assets/wraith_head_crack1.png',
    'assets/wraith_head_crack2.png',
    'assets/wraith_head_crack3.png',
]
_SKULL_PATH  = 'assets/wraith_skull.png'
_CLOAK_PATH  = 'assets/wraith_cloak.png'
_HAND_PATH   = 'assets/wraith_hand.png'
_FIST_PATH   = 'assets/wraith_fist.png'

# Offsets from head center (facing right, y+ = up)
_CLOAK_OFF = (-30, -230)
_HAND_OFF  = (-230, -190)
_FIST_OFF  = ( 220, -180)
_EYE_OFF   = (  55,   10)

# Per-boss draw state keyed by id(boss)
_data: dict = {}


def _ensure(boss):
    bid = id(boss)
    if bid not in _data:
        _data[bid] = {
            'cloak_y':    Spring(boss.y, 60, 8),
            'head_tilt':  Spring(0.0, 120, 12),
            'fist_sx':    Spring(1.0, 300, 10),
            'fist_sy':    Spring(1.0, 300, 10),
            'hand_bob':   Spring(0.0, 80, 10),
            'prev_x':     boss.x,
            'prev_vx':    0.0,
            'smooth_acc': 0.0,
            'cloak_phase':0.0,
            'fog_timer':  0.0,
            'fog_parts':  [],   # [x, y, age, vx, vy]
            'draw_last':  pico2d.SDL_GetTicks(),
        }
    return _data[bid]


def draw(boss):
    if boss.state == GONE and not getattr(boss, '_gone_reset_draw', False):
        # keep state so springs persist across GONE→FLOAT
        pass

    if boss._lives <= 0 and boss.state == GONE:
        _data.pop(id(boss), None)
        return

    bid = id(boss)
    d   = _ensure(boss)
    now = pico2d.SDL_GetTicks()
    dt  = min((now - d['draw_last']) / 1000.0, 0.05)
    d['draw_last'] = now
    now_s = now / 1000.0

    sign   = -1 if boss.flip else 1
    flip_s = 'h' if boss.flip else ''
    bx     = int(boss.x + camera.ox)
    by     = boss.y + camera.oy

    # ── spring updates ────────────────────────────────────────────────────
    # Cloak follows head y with lag
    d['cloak_y'].update(boss.y, dt)
    cloak_y = d['cloak_y'].value + camera.oy

    # Head tilt (inertia)
    dx      = boss.x - d['prev_x']
    vx_now  = dx / dt if dt > 1e-4 else 0.0
    alpha_e = 1.0 - math.exp(-dt / 0.1)
    sm_acc  = d['smooth_acc'] + alpha_e * ((vx_now - d['prev_vx']) / dt if dt > 1e-4 else 0.0 - d['smooth_acc'])
    d['smooth_acc'] = sm_acc
    d['prev_vx']    = vx_now
    d['prev_x']     = boss.x
    tilt_tgt = max(-10.0, min(10.0, sm_acc * 0.004))
    d['head_tilt'].update(tilt_tgt, dt)
    head_ang = d['head_tilt'].value
    if boss.state == _ATK_BREATH or (boss._attack == _ATK_BREATH and boss.state == FLOAT):
        head_ang -= 15.0  # dipped for breath

    # Hand bob (two hands in different phases)
    d['hand_bob'].update(0.0, dt)  # target is 0, let it spring naturally
    bob = 10.0 * math.sin(now_s * 2.0 * math.pi * 0.7)
    bob2= 10.0 * math.sin(now_s * 2.0 * math.pi * 0.7 + math.pi * 0.6)

    # Fist squash (spring toward 1)
    d['fist_sx'].update(1.0, dt)
    d['fist_sy'].update(1.0, dt)
    fist_sx = d['fist_sx'].value
    fist_sy = d['fist_sy'].value

    # Cloak swing
    d['cloak_phase'] += dt
    cloak_ang = 6.0 * math.sin(d['cloak_phase'] * 2.0 * math.pi * 0.8)

    # Fog particles
    _update_fog(d, boss, dt, now_s)

    # ── crack flash ───────────────────────────────────────────────────────
    crack_flash = boss._crack_flash_t < 0.1
    crack_shake_x = 0
    if boss._crack_flash_t < 0.15:
        t = boss._crack_flash_t / 0.15
        crack_shake_x = int(8.0 * math.sin(t * math.pi * 6.0) * (1.0 - t))

    # ── ice tile overlay (frost breath) ───────────────────────────────────
    _draw_frost_tiles(boss)

    # ── fog ───────────────────────────────────────────────────────────────
    _draw_fog_parts(d)

    # ── draw order: cloak → head → hands → fist ──────────────────────────
    _draw_cloak(bx + crack_shake_x + sign * _CLOAK_OFF[0], cloak_y + _CLOAK_OFF[1], cloak_ang, flip_s)

    # Determine which head image to use
    state = boss.state
    use_skull = state in (SHATTER, GROUNDED, RECOVER)
    if use_skull:
        head_img_path = _SKULL_PATH
    else:
        head_img_path = _HEAD_PATHS[min(boss._cracks, 3)]

    head_x = bx + crack_shake_x
    head_y = int(by)
    _draw_head(head_img_path, head_x, head_y,
               math.radians(head_ang), flip_s, crack_flash)
    if state == FLOAT and getattr(boss, '_in_vuln', False):
        _draw_weak_ring(head_x, head_y, now_s)
        _draw_floor_zone(boss, now_s)
    if state == FLOAT:
        _draw_crack_pips(boss, head_x, head_y)

    # Hands
    _draw_hands(boss, d, bx, by, sign, flip_s, bob, bob2, fist_sx, fist_sy)

    # Eye
    if state not in (GROUNDED,):
        _draw_eye(bx, head_y, sign, now_s)


# ── helper draws ──────────────────────────────────────────────────────────

def _draw_cloak(cx, cy, angle_deg, flip_s):
    img = sprite.load(_CLOAK_PATH)
    half_h = img.h / 2.0
    ang = math.radians(angle_deg)
    pivot_x = cx
    pivot_y = cy + half_h
    draw_x = int(pivot_x + half_h * math.sin(ang))
    draw_y = int(pivot_y - half_h * math.cos(ang))
    pico2d.SDL_SetTextureColorMod(img.texture, *sprite.mul_tint(None))
    img.clip_composite_draw(0, 0, img.w, img.h, ang, flip_s,
                            draw_x, draw_y, img.w, img.h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_floor_zone(boss, now_s):
    zone = boss.weak_zone()
    if zone is None:
        return
    surf, half_w = zone
    img = sprite.load('assets/light.png')
    pulse = 0.5 + 0.5 * math.sin(now_s * 2.0 * math.pi * 3.0)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 150, 50)
    pico2d.SDL_SetTextureAlphaMod(img.texture, int(120 + 100 * pulse))
    img.draw(int(boss.x + camera.ox), int(surf + 8 + camera.oy),
             int(half_w * 2.4), 70)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_crack_pips(boss, x, y):
    img = sprite.load('assets/light.png')
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    for i in range(3):
        if i < boss._cracks:
            pico2d.SDL_SetTextureColorMod(img.texture, 255, 160, 60)
            pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
            size = 46
        else:
            pico2d.SDL_SetTextureColorMod(img.texture, 120, 200, 255)
            pico2d.SDL_SetTextureAlphaMod(img.texture, 130)
            size = 30
        img.draw(int(x + (i - 1) * 40), int(y + 210), size, size)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_weak_ring(x, y, now_s):
    img = sprite.load('assets/light.png')
    pulse = 0.5 + 0.5 * math.sin(now_s * 2.0 * math.pi * 3.0)
    size = int(420 + 80 * pulse)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 150, 50)
    pico2d.SDL_SetTextureAlphaMod(img.texture, int(110 + 120 * pulse))
    img.draw(int(x), int(y), size, size)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_head(path, bx, by, angle_rad, flip_s, flash):
    img = sprite.load(path)
    if flash:
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 200)
    else:
        pico2d.SDL_SetTextureColorMod(img.texture, *sprite.mul_tint(None))
    img.clip_composite_draw(0, 0, img.w, img.h, angle_rad, flip_s,
                            bx, by, img.w, img.h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    if flash:
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_hands(boss, d, bx, by, sign, flip_s, bob, bob2, fist_sx, fist_sy):
    state = boss.state
    img_h = sprite.load(_HAND_PATH)
    img_f = sprite.load(_FIST_PATH)

    tint = sprite.mul_tint(None)
    pico2d.SDL_SetTextureColorMod(img_h.texture, *tint)
    pico2d.SDL_SetTextureColorMod(img_f.texture, *tint)

    if state in (GROUNDED, RECOVER):
        # Hands droop to sides at ground level, with low alpha
        pico2d.SDL_SetTextureAlphaMod(img_h.texture, 120)
        # Both drawn as open hands at sides of skull
        for sx in (-1, 1):
            hx = int(bx + sign * sx * 160)
            hy = int(by - 160 + bob * 0.4)
            img_h.clip_composite_draw(0, 0, img_h.w, img_h.h, 0, flip_s,
                                      hx, hy, img_h.w, img_h.h)
        pico2d.SDL_SetTextureAlphaMod(img_h.texture, 255)
        pico2d.SDL_SetTextureColorMod(img_h.texture, 255, 255, 255)
        pico2d.SDL_SetTextureColorMod(img_f.texture, 255, 255, 255)
        return

    if state == FLOAT:
        atk = boss._attack
        atk_phase = boss._atk_phase

        # ── Fist slam attack ─────────────────────────────────────────────
        if atk == _ATK_FIST:
            # Fist: draw at world pos (boss._fist_x, boss._fist_y)
            fx_sc = int(boss._fist_x + camera.ox)
            fy_sc = int(boss._fist_y + camera.oy)
            out_w = int(img_f.w * fist_sx)
            out_h = int(img_f.h * fist_sy)
            img_f.clip_composite_draw(0, 0, img_f.w, img_f.h, 0, flip_s,
                                      fx_sc, fy_sc, out_w, out_h)
            # Open hand stays near normal position
            hx = int(bx + sign * _HAND_OFF[0] + bob2 * 0.5)
            hy = int(by + _HAND_OFF[1] + bob2)
            img_h.clip_composite_draw(0, 0, img_h.w, img_h.h, 0, flip_s,
                                      hx, hy, img_h.w, img_h.h)
            # Second hand (phase 3)
            if boss._hand2_active:
                hx2 = int(boss._hand2_x + camera.ox)
                hy2 = int(boss._hand2_y + camera.oy)
                ow2 = int(img_h.w * fist_sx)
                oh2 = int(img_h.h * fist_sy)
                img_h.clip_composite_draw(0, 0, img_h.w, img_h.h, 0, flip_s,
                                          hx2, hy2, ow2, oh2)
            # Shadow preview during tracking phase
            if atk_phase in (0, 1) and boss._fist_surface is not None:
                _draw_fist_shadow(boss._fist_x, boss._fist_surface, atk_phase)

        # ── Sweep attack ─────────────────────────────────────────────────
        elif atk == _ATK_SWEEP:
            # Both hands at sweep x, side by side
            sx_sc = int(boss._sweep_x + camera.ox)
            sy_sc = int(boss._sweep_y + camera.oy)
            flash_a = 0
            if atk_phase == 0:
                t_w = boss._atk_elapsed / _SWEEP_WARN_T
                flash_a = int(220 * math.sin(t_w * math.pi * 4.0))
                flash_a = max(0, min(255, flash_a))
            for ox_off in (-40, 40):
                if flash_a:
                    pico2d.SDL_SetTextureBlendMode(img_f.texture, pico2d.SDL_BLENDMODE_ADD)
                    pico2d.SDL_SetTextureAlphaMod(img_f.texture, flash_a)
                img_f.clip_composite_draw(0, 0, img_f.w, img_f.h, 0, flip_s,
                                          sx_sc + ox_off, sy_sc,
                                          img_f.w, img_f.h)
            if flash_a:
                pico2d.SDL_SetTextureBlendMode(img_f.texture, pico2d.SDL_BLENDMODE_BLEND)
                pico2d.SDL_SetTextureAlphaMod(img_f.texture, 255)

        else:
            # Normal float position
            hx = int(bx + sign * _HAND_OFF[0] + bob2 * 0.5)
            hy = int(by + _HAND_OFF[1] + bob2)
            img_h.clip_composite_draw(0, 0, img_h.w, img_h.h, 0, flip_s,
                                      hx, hy, img_h.w, img_h.h)
            fx_x = int(bx + sign * _FIST_OFF[0] + bob * 0.5)
            fx_y = int(by + _FIST_OFF[1] + bob)
            img_f.clip_composite_draw(0, 0, img_f.w, img_f.h, 0, flip_s,
                                      fx_x, fx_y, img_f.w, img_f.h)

    elif state == SHATTER:
        # Both hands scattered
        for i, (img, off) in enumerate([(img_h, _HAND_OFF), (img_f, _FIST_OFF)]):
            x = int(bx + sign * off[0] + 30 * (i * 2 - 1))
            y = int(by + off[1] - 20)
            img.clip_composite_draw(0, 0, img.w, img.h, 0, flip_s, x, y, img.w, img.h)

    pico2d.SDL_SetTextureColorMod(img_h.texture, 255, 255, 255)
    pico2d.SDL_SetTextureColorMod(img_f.texture, 255, 255, 255)


def _draw_fist_shadow(fist_x, surface_y, atk_phase):
    progress = 1.0 if atk_phase == 1 else 0.6
    w = int(140 * (0.5 + 0.5 * progress))
    h = max(1, w // 3)
    alpha = int(80 + 160 * progress)
    img = sprite.load('assets/shadow.png')
    pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    img.draw(int(fist_x + camera.ox),
             int(surface_y + camera.oy + 10), w, h)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)


def _draw_eye(bx, by, sign, now_s):
    pulse = int(180 + 50 * math.sin(now_s * 2.0 * math.pi * 1.5))
    pulse = max(0, min(255, pulse))
    ex = bx + sign * _EYE_OFF[0]
    ey = by + _EYE_OFF[1]
    img = sprite.load(_LIGHT)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 120, 220, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, pulse)
    img.clip_composite_draw(0, 0, 256, 256, 0, '', ex, ey, 90, 90)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_frost_tiles(boss):
    if not boss._frozen_tiles:
        return
    img = sprite.load('assets/light.png')
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.SDL_SetTextureColorMod(img.texture, 170, 210, 255)
    sz = int(80 * sprite.DRAW_SCALE)
    for tile, timer, _ in boss._frozen_tiles:
        alpha = min(255, int(160 * min(timer / 0.5, 1.0)))
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        img.draw(int(tile.cx + camera.ox),
                 int(tile.cy + camera.oy), sz, sz)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _update_fog(d, boss, dt, now_s):
    # Emit cold fog from cloak bottom
    d['fog_timer'] += dt
    if d['fog_timer'] >= 0.15:
        d['fog_timer'] -= 0.15
        import random
        cx = boss.x + random.uniform(-60, 60)
        cy = boss.y + _CLOAK_OFF[1] - 20   # near cloak bottom
        d['fog_parts'].append([cx, cy, 0.0,
                               random.uniform(-30, 30),
                               random.uniform(-40, -10)])
    alive = []
    for p in d['fog_parts']:
        p[2] += dt
        p[0] += p[3] * dt
        p[1] += p[4] * dt
        if p[2] < 0.8:
            alive.append(p)
    d['fog_parts'] = alive


def _draw_fog_parts(d):
    if not d['fog_parts']:
        return
    img = sprite.load(_LIGHT)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 160, 220, 255)
    for p in d['fog_parts']:
        t = p[2] / 0.8
        alpha = int(80 * (1.0 - t))
        size  = int(28 + 36 * t)
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                int(p[0] + camera.ox),
                                int(p[1] + camera.oy),
                                size, size)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)
