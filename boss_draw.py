"""
기계 전차 보스 그리기 모듈.
부품 경로/크기/오프셋은 아래 상수로만 관리한다.
"""
import math
import pico2d
import sprite
import camera
import boss_anim
from boss import (TELL, CHARGE, SLAM_AIR, GROGGY, GONE, DROP_IN,
                  FALL, COLLAPSE, WALK, LEAP_AIR,
                  _ATK_CHARGE, _ATK_SLAM, _ATK_BONE)

# ── 교체 지점 ──────────────────────────────────────────────────────────────
BODY  = ('assets/boss_body.png',  500, 300, 1.0)
ARM   = ('assets/boss_arm.png',   340, 130, 1.0, 57)   # pivot_px
WHEEL = ('assets/boss_wheel.png', 150, 150, 1.0)
WHEEL_RADIUS   = 74
WHEEL_OFFSETS  = ((-126, -76), (60, -76))   # (rear, front)
ARM_MOUNT      = (122, 58)
RIDER_OFFSET   = (0, 168)
RIDER_PATH     = 'assets/boss_rider.png'
RIDER_CENTER_DY = 28
RIDER_PIVOT_DY  = 112   # 발(pivot)은 draw center에서 아래로 112px
EYE_OFFSET     = (94, 72)
FURNACE_OFFSET = (110, 11)
CHIMNEY_OFFSET = (-165, 140)
SLAM_HIT_DEG   = -42
# ──────────────────────────────────────────────────────────────────────────

_LIGHT_PATH  = 'assets/light.png'
_SHADOW_PATH = 'assets/shadow.png'

_STEAM_LIFE      = 1.0
_STEAM_RISE      = 90.0
_GROGGY_INTERVAL = 150
_NORMAL_INTERVAL = 600

_AIR_STATES = (SLAM_AIR, LEAP_AIR, DROP_IN)

# ── 보스별 상태 (id(boss) 키) ───────────────────────────────────────────────
_steam:          dict = {}
_steam_last:     dict = {}
_draw_last:      dict = {}
_prev_x:         dict = {}
_wheel_deg:      dict = {}
_prev_state:     dict = {}
_prev_guard_flash: dict = {}
_prev_vx:        dict = {}
_smooth_accel:   dict = {}
_tell_dust_t:    dict = {}
_charge_trail:   dict = {}
_trail_timer:    dict = {}

_BODY_H_SC = BODY[2] * BODY[3]   # 300 * 1.0 = 300  (상수, 한 번만 계산)


# ── 공개 ──────────────────────────────────────────────────────────────────

def rider_head(boss):
    sign = -1 if boss.flip else 1
    return (boss.x + sign * EYE_OFFSET[0],
            boss.y + RIDER_OFFSET[1] + EYE_OFFSET[1])


def draw(boss):
    if boss.state == GONE:
        bid = id(boss)
        for d in (_steam, _steam_last, _draw_last, _prev_x, _wheel_deg,
                  _prev_state, _prev_guard_flash, _prev_vx, _smooth_accel,
                  _tell_dust_t, _charge_trail, _trail_timer):
            d.pop(bid, None)
        boss_anim.remove(bid)
        return

    bid  = id(boss)
    now  = pico2d.SDL_GetTicks()
    dt   = (now - _draw_last[bid]) / 1000.0 if bid in _draw_last else 0.016
    dt   = min(dt, 0.05)
    _draw_last[bid] = now
    now_s = now / 1000.0

    # 바퀴 각도 (이동 → 회전)
    px  = _prev_x.get(bid, boss.x)
    dx  = boss.x - px
    if bid not in _wheel_deg:
        _wheel_deg[bid] = 0.0
    _wheel_deg[bid] -= math.degrees(dx / WHEEL_RADIUS)
    _prev_x[bid] = boss.x

    draw_x = int(boss.x + camera.ox)
    draw_y = boss.y + camera.oy
    sign   = -1 if boss.flip else 1
    flip_s = 'h' if boss.flip else ''
    state  = boss.state

    # 틴트
    flash = boss._guard_flash_t < sprite.FLASH_TIME
    if flash:
        body_tint  = sprite.mul_tint((255, 240, 200))
        rider_tint = sprite.mul_tint(None)
    elif boss._rage_t > 0:
        blink_on  = int(now_s * 10) % 2 == 0
        rage_c    = (255, 110, 90) if blink_on else None
        body_tint  = sprite.mul_tint(rage_c)
        rider_tint = sprite.mul_tint(rage_c)
    else:
        body_tint  = sprite.mul_tint(None)
        rider_tint = sprite.mul_tint(None)

    # ── 스프링 ──────────────────────────────────────────────────────────────
    sp = boss_anim.get(bid)
    if boss_anim.is_new(bid):
        sp['rider_y'].snap(draw_y)

    prev_st = _prev_state.get(bid, state)
    _prev_state[bid] = state

    if prev_st != state:
        if state in (SLAM_AIR, LEAP_AIR):        # 도약 순간
            sp['body_sy'].snap(1.18)
            sp['body_sx'].snap(0.88)
        if prev_st in _AIR_STATES and state not in _AIR_STATES:   # 착지 순간
            sp['body_sy'].snap(0.75)
            sp['body_sx'].snap(1.2)
            sp['bob_y'].kick(-600)
            sp['arm_ang'].snap(SLAM_HIT_DEG)
        if state != CHARGE:
            _charge_trail.pop(bid, None)
            _trail_timer.pop(bid, None)

    # 가드 플래시 순간 → 맞은 방향으로 kick
    prev_gft = _prev_guard_flash.get(bid, 999.0)
    curr_gft = boss._guard_flash_t
    if prev_gft > 0.02 and curr_gft < 0.02:
        gsvx = boss._guard_slide_vx
        kick_dir = -math.copysign(1.0, gsvx) if gsvx != 0.0 else 1.0
        sp['body_ang'].kick(kick_dir * 90)
    _prev_guard_flash[bid] = curr_gft

    # 관성 가속도 (지수평활 τ=0.1s)
    vx_now    = dx / dt if dt > 1e-4 else 0.0
    prev_vx_v = _prev_vx.get(bid, vx_now)
    raw_accel = (vx_now - prev_vx_v) / dt if dt > 1e-4 else 0.0
    prev_sm   = _smooth_accel.get(bid, 0.0)
    alpha_e   = 1.0 - math.exp(-dt / 0.1)
    sm_accel  = prev_sm + alpha_e * (raw_accel - prev_sm)
    _prev_vx[bid]      = vx_now
    _smooth_accel[bid] = sm_accel
    inertia_tilt = max(-12.0, min(12.0, sm_accel * 0.006))

    # TELL+CHARGE: 바퀴 헛돌기 + 먼지 + 셰이크
    extra_x = 0
    if state == TELL and boss._next_attack == _ATK_CHARGE:
        _wheel_deg[bid] -= sign * 1440.0 * dt
        extra_x = int(4.0 * math.sin(boss._tell_elapsed * 40.0))
        _tell_dust_t[bid] = _tell_dust_t.get(bid, 0.0) + dt
        if _tell_dust_t[bid] >= 0.05:
            _tell_dust_t[bid] -= 0.05
            import fx as _fx
            rear_x = boss.x + sign * WHEEL_OFFSETS[0][0]
            rear_y = boss.y + WHEEL_OFFSETS[0][1]
            _fx.trigger_dust_puff(rear_x, rear_y, 25)
    else:
        _tell_dust_t.pop(bid, None)

    # ── 스프링 목표값 계산 ──────────────────────────────────────────────────
    arm_tgt      = -20.0
    body_ang_tgt = inertia_tilt
    body_sy_tgt  = 1.0
    body_sx_tgt  = 1.0
    bob_y_tgt    = 0.0

    if state == WALK:
        t            = (boss._cooldown_elapsed % 0.5) / 0.5 * 2.0 * math.pi
        bob_y_tgt    = 4.0 * math.sin(t)
        arm_tgt      = -20.0 + 6.0 * math.sin(t * 0.5)

    elif state == TELL:
        atk = boss._next_attack
        if atk == _ATK_CHARGE:
            arm_tgt      = -45.0
            body_ang_tgt += 6.0 * sign          # 뒤로 젖히기
        elif atk == _ATK_SLAM:
            arm_tgt     = -15.0 if boss._tell_elapsed < 0.08 else 70.0
            body_sy_tgt = 0.86
            body_sx_tgt = 1.1
        elif atk == _ATK_BONE:
            arm_tgt = 30.0

    elif state == CHARGE:
        arm_tgt     = 0.0
        body_sx_tgt = 1.06
        body_sy_tgt = 0.95

    elif state in (SLAM_AIR, LEAP_AIR):
        arm_tgt = 70.0

    elif state in (GROGGY, COLLAPSE):
        body_ang_tgt += sign * (15.0 + 4.0 * math.sin(
            boss._groggy_elapsed * 2.0 * math.pi / 1.5))
        bob_y_tgt = -20.0

    elif state == FALL:
        body_ang_tgt += boss._fall_elapsed * 90.0

    # 분노 호흡
    if boss._rage_t > 0:
        breath       = 0.03 * math.sin(now_s * 8.0 * math.pi)
        body_sy_tgt += breath
        body_sx_tgt += breath

    # 스프링 갱신
    sp['arm_ang'].update(arm_tgt,     dt)
    sp['body_ang'].update(body_ang_tgt, dt)
    sp['body_sy'].update(body_sy_tgt, dt)
    sp['body_sx'].update(body_sx_tgt, dt)
    sp['bob_y'].update(bob_y_tgt,     dt)
    sp['rider_y'].update(draw_y,      dt)   # draw_y 를 한 박자 늦게

    rider_ang_tgt = (-25.0 * sign if state in (GROGGY, COLLAPSE)
                     else sp['body_ang'].value)
    sp['rider_ang'].update(rider_ang_tgt, dt)

    arm_v      = sp['arm_ang'].value
    body_ang_v = sp['body_ang'].value
    body_sy_v  = max(0.3, sp['body_sy'].value)
    body_sx_v  = max(0.3, sp['body_sx'].value)
    bob_y_v    = sp['bob_y'].value
    rider_y_v  = sp['rider_y'].value
    rider_av   = sp['rider_ang'].value

    bx = draw_x + extra_x
    by = draw_y + bob_y_v

    # ── 돌진 잔상 ──────────────────────────────────────────────────────────
    if state == CHARGE:
        if bid not in _trail_timer:
            _trail_timer[bid] = 0.0
            _charge_trail[bid] = []
        _trail_timer[bid] += dt
        if _trail_timer[bid] >= 0.035:
            _trail_timer[bid] -= 0.035
            _charge_trail[bid].append((bx, by, body_ang_v, body_sx_v, body_sy_v))
            if len(_charge_trail[bid]) > 4:
                _charge_trail[bid].pop(0)
        # 잔상 그리기 (오래된 것 먼저 → 가장 뒤에)
        _alphas = (25, 50, 80, 110)
        trail   = _charge_trail.get(bid, [])
        path, sw, sh, sc = BODY
        img = sprite.load(path)
        for i, snap in enumerate(trail):
            a_idx = len(_alphas) - len(trail) + i
            if a_idx < 0:
                continue
            tbx, tby, tang, tsx, tsy = snap
            tout_w  = int(sw * sc * tsx)
            tout_h  = int(sh * sc * tsy)
            tby_adj = tby - int(_BODY_H_SC * (1.0 - tsy) / 2.0)
            pico2d.SDL_SetTextureColorMod(img.texture, 150, 200, 255)
            pico2d.SDL_SetTextureAlphaMod(img.texture, _alphas[a_idx])
            img.clip_composite_draw(0, 0, sw, sh, math.radians(tang), flip_s,
                                    int(tbx), int(tby_adj), tout_w, tout_h)
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)

    # ── 메인 그리기 ─────────────────────────────────────────────────────────
    rider_rx = int(bx + sign * RIDER_OFFSET[0])
    rider_ry_base = rider_y_v + RIDER_OFFSET[1]  # 스프링 y + 오프셋
    _draw_rider_sp(boss, rider_rx, rider_ry_base, rider_av, sign, flip_s, rider_tint)
    _draw_body(bx, by, body_ang_v, body_sy_v, body_sx_v, body_tint, flip_s)
    _draw_furnace(boss, bx, by, sign, now)
    for i in range(2):
        _draw_wheel(bx, by, sign, i, _wheel_deg[bid])
    _draw_arm(bx, by, arm_v, sign, flip_s, body_tint)

    if state not in (GROGGY, GONE, FALL):
        _draw_eye(boss, bx, rider_y_v, sign)

    if state not in (GONE, FALL, DROP_IN):
        _draw_guard_pips(boss, bx, rider_y_v, sign, now)

    # 착지 플래시 (ADD 가산, 0.07초)
    if boss._slam_land_t < 0.07:
        fa = int(170 * (1.0 - boss._slam_land_t / 0.07))
        path, sw, sh, sc = BODY
        bimg = sprite.load(path)
        out_w  = int(sw * sc * body_sx_v)
        out_h  = int(sh * sc * body_sy_v)
        by_adj = int(by - _BODY_H_SC * (1.0 - body_sy_v) / 2.0)
        pico2d.SDL_SetTextureBlendMode(bimg.texture, pico2d.SDL_BLENDMODE_ADD)
        pico2d.SDL_SetTextureColorMod(bimg.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(bimg.texture, fa)
        bimg.clip_composite_draw(0, 0, sw, sh, math.radians(body_ang_v), flip_s,
                                 int(bx), by_adj, out_w, out_h)
        path2, sw2, sh2, sc2, piv2 = ARM
        aimg = sprite.load(path2)
        ow2  = int(sw2 * sc2)
        oh2  = int(sh2 * sc2)
        off2 = sw2 / 2.0 - piv2
        ax2  = bx + sign * ARM_MOUNT[0]
        ay2  = by + ARM_MOUNT[1]
        a2   = math.radians(arm_v)
        cx2  = int(ax2 + sign * math.cos(a2) * off2)
        cy2  = int(ay2 +        math.sin(a2) * off2)
        rot2 = math.radians(arm_v if sign > 0 else -arm_v)
        pico2d.SDL_SetTextureColorMod(aimg.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(aimg.texture, fa)
        aimg.clip_composite_draw(0, 0, sw2, sh2, rot2, flip_s, cx2, cy2, ow2, oh2)
        for img2 in (bimg, aimg):
            pico2d.SDL_SetTextureBlendMode(img2.texture, pico2d.SDL_BLENDMODE_BLEND)
            pico2d.SDL_SetTextureAlphaMod(img2.texture, 255)
            pico2d.SDL_SetTextureColorMod(img2.texture, 255, 255, 255)

    _tick_smoke(boss, dt, now)
    _draw_smoke(boss)

    if state == DROP_IN:
        _draw_drop_shadow(boss)


# ── 내부 헬퍼 ──────────────────────────────────────────────────────────────

def _draw_body(bx, by, angle_deg, scale_y, scale_x, tint, flip_s,
               blend=None, alpha=255):
    path, sw, sh, sc = BODY
    img    = sprite.load(path)
    out_w  = int(sw * sc * scale_x)
    out_h  = int(sh * sc * scale_y)
    # 바닥(바퀴 위치)이 뜨지 않도록 중심을 내림
    by_adj = int(by - _BODY_H_SC * (1.0 - scale_y) / 2.0)
    if blend is not None:
        pico2d.SDL_SetTextureBlendMode(img.texture, blend)
    if alpha != 255:
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, sw, sh, math.radians(angle_deg), flip_s,
                            int(bx), by_adj, out_w, out_h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    if alpha != 255:
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    if blend is not None:
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_arm(bx, by, arm_ang, sign, flip_s, tint):
    path, sw, sh, sc, pivot_px = ARM
    img    = sprite.load(path)
    out_w  = int(sw * sc)
    out_h  = int(sh * sc)
    offset = sw / 2.0 - pivot_px
    ax  = bx + sign * ARM_MOUNT[0]
    ay  = by + ARM_MOUNT[1]
    a   = math.radians(arm_ang)
    cx  = int(ax + sign * math.cos(a) * offset)
    cy  = int(ay +        math.sin(a) * offset)
    rot = math.radians(arm_ang if sign > 0 else -arm_ang)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, sw, sh, rot, flip_s, cx, cy, out_w, out_h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_wheel(bx, by, sign, idx, wheel_deg):
    path, sw, sh, sc = WHEEL
    img   = sprite.load(path)
    out_w = int(sw * sc)
    out_h = int(sh * sc)
    ox, oy = WHEEL_OFFSETS[idx]
    wx = int(bx + sign * ox)
    wy = int(by + oy)
    img.clip_composite_draw(0, 0, sw, sh, math.radians(wheel_deg), '', wx, wy, out_w, out_h)


def _draw_rider_sp(boss, rx, ry_base, rider_ang_v, sign, flip_s, tint):
    """rider_ang 스프링 + 발 pivot 보정으로 탑승자 그리기."""
    ang_rad = math.radians(rider_ang_v)
    # 발(pivot)은 draw center에서 아래로 RIDER_PIVOT_DY
    nominal_cy = ry_base + RIDER_CENTER_DY
    draw_rx = int(rx - sign * RIDER_PIVOT_DY * math.sin(ang_rad))
    draw_ry = int(nominal_cy - RIDER_PIVOT_DY * (1.0 - math.cos(ang_rad)))
    if boss.state in (GROGGY, COLLAPSE):
        tint = tuple(int(c * 0.6) for c in tint)
    img = sprite.load(RIDER_PATH)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, img.w, img.h, ang_rad, flip_s,
                            draw_rx, draw_ry, img.w, img.h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_eye(boss, bx, rider_y_v, sign):
    rx    = bx + sign * RIDER_OFFSET[0]
    ry    = rider_y_v + RIDER_OFFSET[1]
    ex    = int(rx + sign * EYE_OFFSET[0])
    ey    = int(ry + EYE_OFFSET[1])
    alpha = 230 if boss.state == TELL else 140
    img   = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 60, 40)
    pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    img.clip_composite_draw(0, 0, 256, 256, 0, '', ex, ey, 54, 54)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_guard_pips(boss, bx, rider_y_v, sign, now_ms):
    rx     = bx + sign * RIDER_OFFSET[0]
    ry     = rider_y_v + RIDER_OFFSET[1]
    base_x = int(rx)
    base_y = int(ry + 180)
    total  = sprite.BOSS_GUARD_HITS
    filled = boss._guard_count
    state  = boss.state
    img    = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    for i in range(total):
        px = base_x + (i - 1) * 26
        if state == GROGGY:
            t     = (now_ms / 1000.0) % 0.3 / 0.3
            alpha = 240 if t < 0.5 else 60
            pico2d.SDL_SetTextureColorMod(img.texture, 255, 80, 60)
            pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        elif i < filled:
            pico2d.SDL_SetTextureColorMod(img.texture, 255, 200, 80)
            pico2d.SDL_SetTextureAlphaMod(img.texture, 240)
        else:
            pico2d.SDL_SetTextureColorMod(img.texture, 120, 90, 60)
            pico2d.SDL_SetTextureAlphaMod(img.texture, 110)
        img.clip_composite_draw(0, 0, 256, 256, 0, '', px, base_y, 22, 22)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_furnace(boss, bx, by, sign, now_ms):
    state = boss.state
    t     = now_ms / 1000.0
    alpha = 110 + 25 * math.sin(t * 3.1) + 15 * math.sin(t * 8.3)
    if state in (GROGGY, COLLAPSE):
        alpha = 50
    elif (state == CHARGE or
          (state == TELL and boss._next_attack == _ATK_CHARGE)):
        alpha += 60
    alpha = max(0, min(255, int(alpha)))
    fx = int(bx + sign * FURNACE_OFFSET[0])
    fy = int(by + FURNACE_OFFSET[1])
    img = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 120, 40)
    pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    img.clip_composite_draw(0, 0, 256, 256, 0, '', fx, fy, 170, 170)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _tick_smoke(boss, dt, now_ms):
    bid   = id(boss)
    state = boss.state
    if bid not in _steam:
        _steam[bid]      = []
        _steam_last[bid] = 0
    alive = []
    for p in _steam[bid]:
        p[2] += dt
        p[1] += _STEAM_RISE * dt
        if p[2] < _STEAM_LIFE:
            alive.append(p)
    _steam[bid] = alive
    is_groggy = state in (GROGGY, COLLAPSE)
    interval  = _GROGGY_INTERVAL if is_groggy else _NORMAL_INTERVAL
    if now_ms - _steam_last[bid] >= interval:
        _steam_last[bid] = now_ms
        sign = -1 if boss.flip else 1
        cx_w = boss.x + sign * CHIMNEY_OFFSET[0]
        cy_w = boss.y + CHIMNEY_OFFSET[1]
        _steam[bid].append([float(cx_w), float(cy_w), 0.0, is_groggy])


def _draw_smoke(boss):
    bid = id(boss)
    if not _steam.get(bid):
        return
    img = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 160, 160, 160)
    for p in _steam[bid]:
        t         = p[2] / _STEAM_LIFE
        is_groggy = p[3]
        alpha_max = 180 if is_groggy else 70
        alpha     = max(0, int(alpha_max * (1.0 - t)))
        size      = int(30 + 50 * t)
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                int(p[0] + camera.ox),
                                int(p[1] + camera.oy),
                                size, size)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_drop_shadow(boss):
    import game_world
    feet_y  = boss.y - boss.half_h
    surface = None
    for tile in game_world.get_tiles():
        if boss.x + boss.half_w * 0.5 <= tile.left_x:
            continue
        if boss.x - boss.half_w * 0.5 >= tile.right_x:
            continue
        if tile.surface_y < feet_y:
            if surface is None or tile.surface_y > surface:
                surface = tile.surface_y
    if surface is None:
        return
    dist     = max(1.0, feet_y - surface)
    max_dist = max(1.0, 1180.0 - surface)
    t        = 1.0 - min(dist / max_dist, 1.0)
    size     = int(60 + 220 * t)
    alpha    = max(0, min(255, int(220 * (t + 0.1))))
    img = sprite.load(_SHADOW_PATH)
    pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    img.draw(int(boss.x + camera.ox), int(surface + camera.oy + 10),
             size, size // 3)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
