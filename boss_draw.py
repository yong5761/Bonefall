"""
기계 전차 보스 그리기 모듈.
부품 경로/크기/배율/오프셋은 아래 상수로만 관리.
"""
import math
import pico2d
import sprite
import camera
from boss import (TELL, CHARGE, SLAM_AIR, GROGGY, GONE, DROP_IN,
                  FALL, COLLAPSE, WALK,
                  _ATK_CHARGE, _ATK_SLAM, _ATK_BONE)

# ── 교체 지점 ──────────────────────────────────────────────────────────────
BODY = ('assets/cannon_base.png',   76, 48, 6.0)    # (path, sw, sh, scale)
ARM  = ('assets/cannon_barrel.png', 80, 44, 4.0, 8) # (path, sw, sh, scale, pivot_px)
ARM_MOUNT    = (60,  70)   # 몸 중심 → 팔 회전축 (바라보는 방향 x, 위쪽 y)
RIDER_OFFSET = (40, 150)   # 몸 중심 → 조종사  (바라보는 반대쪽 x, 위쪽 y)
EYE_OFFSET   = (34,  40)   # 조종사 중심 → 눈빛 (바라보는 방향 x, 위쪽 y)
# ──────────────────────────────────────────────────────────────────────────

_LIGHT_PATH  = 'assets/light.png'
_SHADOW_PATH = 'assets/shadow.png'

_STEAM_INTERVAL_MS = 150          # 증기 발생 간격 (ms)
_STEAM_LIFE        = 1.0          # 초
_STEAM_RISE        = 90.0         # 초당 상승 픽셀 (월드)

# 보스별 증기 파티클: id(boss) → [[world_x, world_y, age_sec], ...]
_steam: dict = {}
# 마지막 증기 발생 시각: id(boss) → SDL_GetTicks()
_steam_last: dict = {}
# 마지막 draw 시각: id(boss) → SDL_GetTicks()
_draw_last: dict  = {}


# ── 공개 ──────────────────────────────────────────────────────────────────

def rider_head(boss):
    """조종사 머리의 월드 좌표 (뼈 발사 기준점)."""
    sign        = -1 if boss.flip else 1
    base_draw_y = boss.y - sprite.FOOT_MARGIN * sprite.DRAW_SCALE
    rider_x     = boss.x     - sign * RIDER_OFFSET[0]
    rider_y     = base_draw_y + RIDER_OFFSET[1]
    return (rider_x + sign * EYE_OFFSET[0],
            rider_y + EYE_OFFSET[1])


def draw(boss):
    if boss.state == GONE:
        _steam.pop(id(boss), None)
        _steam_last.pop(id(boss), None)
        _draw_last.pop(id(boss), None)
        return

    # frame_time 추정 (증기 업데이트용)
    bid = id(boss)
    now = pico2d.SDL_GetTicks()
    dt  = (now - _draw_last[bid]) / 1000.0 if bid in _draw_last else 0.016
    dt  = min(dt, 0.05)
    _draw_last[bid] = now

    draw_x = int(boss.x + camera.ox)
    draw_y = boss.y + camera.oy - sprite.FOOT_MARGIN * sprite.DRAW_SCALE
    sign   = -1 if boss.flip else 1
    flip_s = 'h' if boss.flip else ''

    # 플래시 / 색조
    flash       = boss._guard_flash_t < sprite.FLASH_TIME
    body_tint   = sprite.mul_tint((255, 240, 200) if flash else sprite.BOSS_BODY_TINT)
    rider_tint  = sprite.mul_tint(None)

    # ── 상태별 파라미터 ───────────────────────────────────────────────────
    bob_y     = 0.0
    body_ang  = 0.0
    body_sy   = 1.0
    arm_ang   = -20.0
    extra_x   = 0

    state = boss.state
    if state == WALK:
        t        = (boss._cooldown_elapsed % 0.5) / 0.5 * 2.0 * math.pi
        bob_y    = 4.0 * math.sin(t)
        arm_ang  = -20.0 + 6.0 * math.sin(t * 0.5)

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

    elif state == SLAM_AIR:
        arm_ang = 70.0

    elif state in (GROGGY, COLLAPSE):
        body_ang = 15.0 * sign
        bob_y    = -20.0

    elif state == FALL:
        body_ang = boss._fall_elapsed * 90.0

    # 착지 직후 팔 내려침 오버라이드
    if boss._slam_land_t < 0.12:
        arm_ang = 70.0 - (boss._slam_land_t / 0.12) * 130.0

    bx = draw_x + extra_x
    by = draw_y + bob_y

    # ── 그리기 순서: 조종사 → 몸통 → 팔 → 눈빛 → 증기 → 착지 그림자 ────────
    _draw_rider(boss, bx, by, sign, flip_s, rider_tint)
    _draw_body(bx, by, body_ang, body_sy, body_tint, flip_s)
    _draw_arm(bx, by, arm_ang, sign, flip_s, body_tint)

    if state not in (GROGGY, GONE, FALL):
        _draw_eye(boss, bx, by, sign)

    if state in (GROGGY, COLLAPSE):
        _tick_steam(boss, dt, now)
    _draw_steam(boss)

    if state == DROP_IN:
        _draw_drop_shadow(boss)


# ── 내부 헬퍼 ──────────────────────────────────────────────────────────────

def _draw_body(bx, by, angle_deg, scale_y, tint, flip_s):
    path, sw, sh, sc = BODY
    img   = sprite.load(path)
    out_w = int(sw * sc)
    out_h = int(sh * sc * scale_y)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, sw, sh, angle_deg, flip_s,
                            int(bx), int(by), out_w, out_h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_arm(bx, by, arm_ang, sign, flip_s, tint):
    """포신을 ARM_MOUNT 위치에 중심으로 회전·그린다."""
    path, sw, sh, sc, pivot_px = ARM
    img   = sprite.load(path)
    out_w = int(sw * sc)
    out_h = int(sh * sc)
    # 회전축에서 이미지 중심까지의 오프셋
    pivot_d = int(pivot_px * sc)
    offset  = out_w // 2 - pivot_d  # 양수 → 이미지 중심이 회전축 오른쪽

    ax = bx + sign * ARM_MOUNT[0]
    ay = by + ARM_MOUNT[1]

    # facing 방향에 따른 오프셋 회전
    draw_ang = arm_ang if sign > 0 else -arm_ang
    rad      = math.radians(draw_ang)
    cx = int(ax + sign * math.cos(rad) * offset)
    cy = int(ay +        math.sin(rad) * offset)

    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(0, 0, sw, sh, draw_ang, flip_s, cx, cy, out_w, out_h)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_rider(boss, bx, by, sign, flip_s, tint):
    rx = int(bx - sign * RIDER_OFFSET[0])
    ry = int(by + RIDER_OFFSET[1])
    state = boss.state
    if state in (GROGGY, COLLAPSE):
        path, _ = sprite.SHEETS['enemy_collapse']
        frame   = int(boss.frame)
    else:
        path, _ = sprite.SHEETS['enemy_walk']
        frame   = 0
    img   = sprite.load(path)
    out   = int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE)
    pico2d.SDL_SetTextureColorMod(img.texture, *tint)
    img.clip_composite_draw(
        frame * sprite.PLAYER_FRAME, 0,
        sprite.PLAYER_FRAME, sprite.PLAYER_FRAME,
        0, flip_s, rx, ry, out, out)
    pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def _draw_eye(boss, bx, by, sign):
    rx    = bx - sign * RIDER_OFFSET[0]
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


def _tick_steam(boss, dt, now_ms):
    bid = id(boss)
    if bid not in _steam:
        _steam[bid]      = []
        _steam_last[bid] = 0
    # 기존 파티클 갱신
    alive = []
    for p in _steam[bid]:
        p[2] += dt
        p[1] += _STEAM_RISE * dt   # 위로 이동 (월드 y 증가 = 위)
        if p[2] < _STEAM_LIFE:
            alive.append(p)
    _steam[bid] = alive
    # 새 파티클 발생
    if now_ms - _steam_last[bid] >= _STEAM_INTERVAL_MS:
        _steam_last[bid] = now_ms
        body_top_y = boss.y + BODY[2] * BODY[3] * 0.5  # 몸통 꼭대기 (월드)
        _steam[bid].append([float(boss.x), body_top_y, 0.0])


def _draw_steam(boss):
    bid = id(boss)
    if not _steam.get(bid):
        return
    img = sprite.load(_LIGHT_PATH)
    pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
    pico2d.SDL_SetTextureColorMod(img.texture, 160, 160, 160)
    for p in _steam[bid]:
        t     = p[2] / _STEAM_LIFE
        alpha = max(0, int(180 * (1.0 - t)))
        size  = int(30 + 50 * t)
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
