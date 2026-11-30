"""
기계 전차 보스 그리기 모듈.
부품 경로/크기/오프셋은 아래 상수로만 관리한다.
"""
import math
import pico2d
import sprite
import camera
from boss import (TELL, CHARGE, SLAM_AIR, GROGGY, GONE, DROP_IN,
                  FALL, COLLAPSE, WALK, LEAP_AIR,
                  _ATK_CHARGE, _ATK_SLAM, _ATK_BONE)

# ── 교체 지점 ──────────────────────────────────────────────────────────────
BODY  = ('assets/boss_body.png',  500, 300, 1.0)
ARM   = ('assets/boss_arm.png',   340, 130, 1.0, 57)   # (path, sw, sh, scale, pivot_px)
WHEEL = ('assets/boss_wheel.png', 150, 150, 1.0)
WHEEL_RADIUS   = 74
WHEEL_OFFSETS  = ((-126, -76), (60, -76))   # (rear, front) — x: facing-dir is +
ARM_MOUNT      = (122, 58)
RIDER_OFFSET   = (0, 168)
EYE_OFFSET     = (55, 2)
FURNACE_OFFSET = (110, 11)
CHIMNEY_OFFSET = (-165, 140)
SLAM_HIT_DEG   = -42
# ──────────────────────────────────────────────────────────────────────────

_LIGHT_PATH  = 'assets/light.png'
_SHADOW_PATH = 'assets/shadow.png'

_STEAM_LIFE      = 1.0    # 초
_STEAM_RISE      = 90.0   # px/s (월드)
_GROGGY_INTERVAL = 150    # ms (그로기 증기 간격)
_NORMAL_INTERVAL = 600    # ms (평소 굴뚝 연기 간격)

# 보스별 상태 — id(boss) 를 키로 사용
_steam:     dict = {}   # [[world_x, world_y, age_sec, is_groggy], ...]
_steam_last: dict = {}  # 마지막 연기 발생 SDL_GetTicks
_draw_last:  dict = {}  # 마지막 draw SDL_GetTicks (dt 추정용)
_prev_x:     dict = {}  # 이전 프레임 boss.x (바퀴 회전 계산)
_wheel_deg:  dict = {}  # 누적 바퀴 회전각 (도)


# ── 공개 ──────────────────────────────────────────────────────────────────

def rider_head(boss):
    """조종사 눈의 월드 좌표 — 뼈 발사 기준점."""
    sign = -1 if boss.flip else 1
    return (boss.x + sign * EYE_OFFSET[0],
            boss.y + RIDER_OFFSET[1] + EYE_OFFSET[1])


def draw(boss):
    if boss.state == GONE:
        bid = id(boss)
        _steam.pop(bid, None)
        _steam_last.pop(bid, None)
        _draw_last.pop(bid, None)
        _prev_x.pop(bid, None)
        _wheel_deg.pop(bid, None)
        return

    bid = id(boss)
    now = pico2d.SDL_GetTicks()
    dt  = (now - _draw_last[bid]) / 1000.0 if bid in _draw_last else 0.016
    dt  = min(dt, 0.05)
    _draw_last[bid] = now

    # 바퀴 각도 갱신 (dx / r 를 도로 변환)
    px = _prev_x.get(bid, boss.x)
    dx = boss.x - px
    if bid not in _wheel_deg:
        _wheel_deg[bid] = 0.0
    _wheel_deg[bid] -= math.degrees(dx / WHEEL_RADIUS)
    _prev_x[bid] = boss.x

    draw_x = int(boss.x + camera.ox)
    draw_y = boss.y + camera.oy          # FOOT_MARGIN 빼지 않음
    sign   = -1 if boss.flip else 1
    flip_s = 'h' if boss.flip else ''

    flash = boss._guard_flash_t < sprite.FLASH_TIME
    if flash:
        body_tint  = sprite.mul_tint((255, 240, 200))
        rider_tint = sprite.mul_tint(None)
    elif boss._rage_t > 0:
        blink_on   = int(now / 100) % 2 == 0
        rage_tint  = (255, 110, 90) if blink_on else None
        body_tint  = sprite.mul_tint(rage_tint)
        rider_tint = sprite.mul_tint(rage_tint)
    else:
        body_tint  = sprite.mul_tint(None)
        rider_tint = sprite.mul_tint(None)

    # ── 상태별 파라미터 (각도는 모두 도 단위) ───────────────────────────────
    bob_y    = 0.0
    body_ang = 0.0
    body_sy  = 1.0
    arm_ang  = -20.0
    extra_x  = 0

    state = boss.state
    if state == WALK:
        t       = (boss._cooldown_elapsed % 0.5) / 0.5 * 2.0 * math.pi
        bob_y   = 4.0 * math.sin(t)
        arm_ang = -20.0 + 6.0 * math.sin(t * 0.5)

    elif state == TELL:
        atk = boss._next_attack
        if atk == _ATK_CHARGE:
            arm_ang = -45.0
            extra_x = int(4.0 * math.sin(boss._tell_elapsed * 40.0))
        elif atk == _ATK_SLAM:
            arm_ang = min(boss._tell_elapsed / 0.2, 1.0) * 70.0
            body_sy = 0.92
        elif atk == _ATK_BONE:
            arm_ang = 30.0

    elif state == CHARGE:
        body_ang = -8.0 * sign
        arm_ang  = 0.0

    elif state in (SLAM_AIR, LEAP_AIR):
        arm_ang = 70.0

    elif state in (GROGGY, COLLAPSE):
        body_ang = 15.0 * sign
        bob_y    = -20.0

    elif state == FALL:
        body_ang = boss._fall_elapsed * 90.0

    # 착지 직후 팔 내려침 트윈: 70° → SLAM_HIT_DEG
    if boss._slam_land_t < 0.12:
        t_ratio = boss._slam_land_t / 0.12
        arm_ang = 70.0 + t_ratio * (SLAM_HIT_DEG - 70.0)

    bx = draw_x + extra_x
    by = draw_y + bob_y

    # ── 그리기 순서: 조종사 → 몸통 → 화로 빛 → 바퀴 2개 → 팔 → 눈빛 → 연기 ──
    _draw_rider(boss, bx, by, sign, flip_s, rider_tint)
    _draw_body(bx, by, body_ang, body_sy, body_tint, flip_s)
    _draw_furnace(boss, bx, by, sign, now)
    for i in range(2):
        _draw_wheel(bx, by, sign, i, _wheel_deg[bid])
    _draw_arm(bx, by, arm_ang, sign, flip_s, body_tint)

    if state not in (GROGGY, GONE, FALL):
        _draw_eye(boss, bx, by, sign)

    if state not in (GONE, FALL, DROP_IN):
        _draw_guard_pips(boss, bx, by, sign, now)

    _tick_smoke(boss, dt, now)
    _draw_smoke(boss)

    if state == DROP_IN:
        _draw_drop_shadow(boss)


# ── 내부 헬퍼 ──────────────────────────────────────────────────────────────

def _draw_body(bx, by, angle_deg, scale_y, tint, flip_s):
    path, sw, sh, sc = BODY
    img   = sprite.load(path)
    out_w = int(sw * sc)
    out_h = int(sh * sc * scale_y)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, sw, sh, math.radians(angle_deg), flip_s,
                            int(bx), int(by), out_w, out_h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_arm(bx, by, arm_ang, sign, flip_s, tint):
    """포신을 ARM_MOUNT 위치에서 pivot_px 기준으로 회전·그린다."""
    path, sw, sh, sc, pivot_px = ARM
    img    = sprite.load(path)
    out_w  = int(sw * sc)
    out_h  = int(sh * sc)
    offset = sw / 2.0 - pivot_px   # 340/2 - 50 = 120  (pivot → 그림 중심)

    ax = bx + sign * ARM_MOUNT[0]
    ay = by + ARM_MOUNT[1]

    a   = math.radians(arm_ang)
    cx  = int(ax + sign * math.cos(a) * offset)
    cy  = int(ay +        math.sin(a) * offset)

    rot = math.radians(arm_ang if sign > 0 else -arm_ang)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, sw, sh, rot, flip_s, cx, cy, out_w, out_h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_wheel(bx, by, sign, idx, wheel_deg):
    """두 바퀴 중 idx 번째를 그린다. 좌우 반전 없음(대칭)."""
    path, sw, sh, sc = WHEEL
    img   = sprite.load(path)
    out_w = int(sw * sc)
    out_h = int(sh * sc)
    ox, oy = WHEEL_OFFSETS[idx]
    wx = int(bx + sign * ox)
    wy = int(by + oy)
    img.clip_composite_draw(0, 0, sw, sh, math.radians(wheel_deg), '', wx, wy, out_w, out_h)


def _draw_rider(boss, bx, by, sign, flip_s, tint):
    rx = int(bx + sign * RIDER_OFFSET[0])
    ry = int(by + RIDER_OFFSET[1])
    state = boss.state
    if state in (GROGGY, COLLAPSE):
        path, _ = sprite.SHEETS['enemy_collapse']
        frame   = int(boss.frame)
    else:
        path, _ = sprite.SHEETS['enemy_walk']
        frame   = 0
    img  = sprite.load(path)
    out  = int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(
        frame * sprite.PLAYER_FRAME, 0,
        sprite.PLAYER_FRAME, sprite.PLAYER_FRAME,
        0, flip_s, rx, ry, out, out)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_eye(boss, bx, by, sign):
    rx    = bx + sign * RIDER_OFFSET[0]
    ry    = by + RIDER_OFFSET[1]
    ex    = int(rx + sign * EYE_OFFSET[0])
    ey    = int(ry + EYE_OFFSET[1])
    alpha = 230 if boss.state == TELL else 140
    img   = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 60, 40)
    pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
    img.clip_composite_draw(0, 0, 256, 256, 0, '', ex, ey, 70, 70)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


def _draw_guard_pips(boss, bx, by, sign, now_ms):
    """조종사 머리 위 가드 게이지 점 3개."""
    rx     = bx + sign * RIDER_OFFSET[0]
    ry     = by + RIDER_OFFSET[1]
    base_x = int(rx)
    base_y = int(ry + 120)
    total  = sprite.BOSS_GUARD_HITS
    filled = boss._guard_count
    state  = boss.state
    img    = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    for i in range(total):
        px = base_x + (i - 1) * 26   # 가운데 정렬 (3개)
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
    """화로 창 빛 — ADD 블렌드, 두 사인 합으로 일렁임."""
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
    """굴뚝 연기·증기 파티클 갱신 및 신규 발생."""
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
