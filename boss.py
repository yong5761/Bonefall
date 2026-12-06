import math
import random
import pico2d
import sprite
import camera
import game_world
import sound
from enemy import (Enemy, SUPPORT_RATIO, WALK, COLLAPSE, FALL,
                   ENEMY_WALK_SPEED, GRAVITY,
                   FALL_DURATION, COLLAPSE_FPS)

_LIGHT_PATH = 'assets/light.png'

TELL     = 10
CHARGE   = 11
SLAM_AIR = 12
GROGGY   = 13
GONE     = 14
DROP_IN  = 15
LEAP_AIR = 16

_ATK_CHARGE = 0
_ATK_SLAM   = 1
_ATK_BONE   = 2
_ATK_RAIN   = 3
_ATK_LEAP   = 4

_P_HALF_H  = int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE) // 2
_P_FOOT_HW = int(sprite.FOOT_HALF_W_SRC * sprite.DRAW_SCALE)


class Shockwave:
    """충격파 — Enemy 를 상속하지 않으므로 get_enemies() 에 잡히지 않는다."""

    def __init__(self, x, surface_y, direction):
        self.x = float(x)
        self.surface_y = float(surface_y)
        self._dir = direction  # +1 오른쪽, -1 왼쪽
        self._elapsed = 0.0

    def update(self, frame_time):
        self.x += sprite.BOSS_WAVE_SPEED * self._dir * frame_time
        self._elapsed += frame_time
        if self._elapsed >= sprite.BOSS_WAVE_LIFE:
            game_world.remove(self)
            return
        if not self._tile_at(self.x):
            game_world.remove(self)
            return
        for p in game_world.get_players():
            feet_y = p.y - _P_HALF_H
            if abs(feet_y - self.surface_y) > 6:
                continue
            if abs(self.x - p.x) < _P_FOOT_HW + 70:
                p.receive_blast(self._dir * sprite.BOSS_WAVE_KNOCK[0],
                                sprite.BOSS_WAVE_KNOCK[1])
                game_world.remove(self)
                return

    def _tile_at(self, x):
        for tile in game_world.get_tiles():
            if x + 1 >= tile.left_x and x - 1 <= tile.right_x:
                if abs(self.surface_y - tile.surface_y) <= 8:
                    return True
        return False

    def draw(self):
        remaining = sprite.BOSS_WAVE_LIFE - self._elapsed
        alpha = int(200 * remaining / 0.3) if remaining <= 0.3 else 200
        alpha = max(0, min(255, alpha))
        img = sprite.load(_LIGHT_PATH)
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_ADD)
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 170, 90)
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        img.clip_composite_draw(0, 0, 256, 256, 0, '',
                                int(self.x + camera.ox),
                                int(self.surface_y + camera.oy),
                                140, 60)
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
        pico2d.SDL_SetTextureBlendMode(img.texture, pico2d.SDL_BLENDMODE_BLEND)


class Boss(Enemy):
    IS_BOSS         = True
    DRAW_SCALE_MULT = sprite.BOSS_DRAW_SCALE_MULT
    WALK_SPEED      = ENEMY_WALK_SPEED * sprite.BOSS_WALK_RATIO
    CONTACT_KNOCK   = (0.0, 0.0)

    def __init__(self, x, y):
        super().__init__(x, y)
        self.half_w             = sprite.BOSS_FOOT_HALF_W
        self._init_x            = float(x)
        self._lives             = sprite.BOSS_LIVES
        self._guard_count       = 0
        self._guard_reset_timer = 0.0
        self._guard_slide_vx    = 0.0
        self._guard_slide_prog  = 0.0
        self._guard_flash_t     = 999.0
        self._groggy_elapsed    = 0.0
        self._cooldown_elapsed  = 0.0
        self._tell_elapsed      = 0.0
        self._next_attack       = _ATK_SLAM
        self._charge_elapsed    = 0.0
        self._charge_hit        = False
        self._charge_dust_t     = 0.0
        self._gone_elapsed      = 0.0
        self._respawn_count     = 0
        self._drop_vy           = 0.0
        self._slam_land_t       = 999.0
        self._groggy_fall       = False
        self._rage_t            = 0.0
        self._leap_vx           = 0.0
        self._double_slammed    = False

    # ------------------------------------------------------------------ blast
    def receive_blast(self, vx, vy):
        if self.state in (DROP_IN, GONE, FALL):
            return
        speed = math.hypot(vx, vy)
        hvx   = math.copysign(speed, vx) if abs(vx) > 1e-3 else 0.0
        self._revival_flip = (hvx > 0)
        if self.state == GROGGY:
            self._slide_vx       = hvx
            self._slide_progress = 0.0
            return
        self._guard_flash_t     = 0.0
        self._guard_reset_timer = 0.0
        self._guard_count += 1
        if self._guard_count >= sprite.BOSS_GUARD_HITS:
            self._guard_count      = 0
            self._guard_slide_vx   = 0.0
            self.state             = GROGGY
            self._groggy_elapsed   = 0.0
            self.frame             = 0.0
            self._slide_vx         = hvx * 0.5
            self._slide_progress   = 0.0
            sound.play('bone_collapse')
            camera.shake(8, 0.2, 0, 1)
        else:
            self._guard_slide_vx   = hvx * sprite.BOSS_BLAST_MULT
            self._guard_slide_prog = 0.0

    def freeze(self, vx):
        self.receive_blast(vx, 0.0)

    # ------------------------------------------------------------------ update
    def update(self, frame_time):
        self._guard_flash_t += frame_time
        self._slam_land_t   += frame_time
        self._rage_t = max(0.0, self._rage_t - frame_time)

        if self.state not in (FALL, GONE, DROP_IN) and self._guard_count > 0:
            self._guard_reset_timer += frame_time
            if self._guard_reset_timer >= sprite.BOSS_GUARD_RESET:
                self._guard_count       = 0
                self._guard_reset_timer = 0.0

        # 가드 살짝 밀림 — GROGGY/FALL/GONE/DROP_IN/SLAM_AIR 제외
        if (self._guard_slide_vx != 0.0 and
                self.state not in (FALL, GONE, DROP_IN, SLAM_AIR, LEAP_AIR, GROGGY)):
            self._guard_slide_prog += frame_time / sprite.BLAST_DECAY
            ratio = max(0.0, 1.0 - self._guard_slide_prog)
            if ratio <= 0.0:
                self._guard_slide_vx = 0.0
            else:
                self.x += self._guard_slide_vx * ratio * frame_time

        if   self.state == WALK:     self._update_boss_walk(frame_time)
        elif self.state == TELL:     self._update_tell(frame_time)
        elif self.state == CHARGE:   self._update_charge(frame_time)
        elif self.state == SLAM_AIR: self._update_slam_air(frame_time)
        elif self.state == LEAP_AIR: self._update_leap_air(frame_time)
        elif self.state == GROGGY:   self._update_groggy(frame_time)
        elif self.state == GONE:     self._update_gone(frame_time)
        elif self.state == DROP_IN:  self._update_drop_in(frame_time)
        elif self.state == COLLAPSE: self._update_collapse(frame_time)
        elif self.state == FALL:     self._update_fall(frame_time)

    # ---------------------------------------------------------------- WALK
    def _update_boss_walk(self, frame_time):
        self._cooldown_elapsed += frame_time
        if self._cooldown_elapsed >= sprite.BOSS_COOLDOWN[self._lives - 1]:
            self._cooldown_elapsed = 0.0
            self._next_attack      = self._choose_attack()
            self._tell_elapsed     = 0.0
            players = game_world.get_players()
            if players:
                self.flip = self.x > players[0].x
            self.state = TELL
            return
        wc = sprite.SHEETS['enemy_walk'][1]
        self.frame = (self.frame + sprite.WALK_FPS * frame_time) % wc
        if not self._on_ground():
            self._enter_fall_grounded()
            return
        vx = -self.WALK_SPEED if self.flip else self.WALK_SPEED
        prev_x = self.x
        self.x += vx * frame_time
        if not self._on_ground():
            self.x    = prev_x
            self.flip = not self.flip

    def _phase(self):
        return 3 - self._lives

    def _choose_attack(self):
        players = game_world.get_players()
        if not players:
            return _ATK_SLAM
        p         = players[0]
        dx        = abs(self.x - p.x)
        feet_diff = abs((self.y - self.half_h) - (p.y - _P_HALF_H))
        phase     = self._phase()

        rain_chance = 0.20 if phase == 0 else 0.25
        if random.random() < rain_chance:
            return _ATK_RAIN

        if self._gap_to(p.x) and random.random() < 0.85:
            return _ATK_LEAP
        if phase >= 1 and feet_diff > 40 and random.random() < 0.6:
            return _ATK_LEAP

        if feet_diff <= 40:
            if dx >= 500:
                return _ATK_CHARGE if random.random() < 0.6 else _ATK_SLAM
            else:
                return _ATK_SLAM if random.random() < 0.7 else _ATK_CHARGE
        return _ATK_BONE

    def _gap_to(self, px):
        step = 40.0 if px > self.x else -40.0
        x = self.x
        while abs(px - x) > 40.0:
            x += step
            if not self._ground_at_x(x):
                return True
        return False

    # ---------------------------------------------------------------- TELL
    def _update_tell(self, frame_time):
        if not self._on_ground():
            self._enter_fall_grounded()
            return
        self._tell_elapsed += frame_time
        tell_time = {_ATK_CHARGE: sprite.BOSS_CHARGE_TELL,
                     _ATK_SLAM:   sprite.BOSS_SLAM_TELL,
                     _ATK_BONE:   sprite.BOSS_BONE_TELL,
                     _ATK_RAIN:   sprite.BOSS_RAIN_TELL,
                     _ATK_LEAP:   sprite.BOSS_LEAP_TELL}[self._next_attack]
        if self._tell_elapsed >= tell_time:
            self._enter_attack()

    def _enter_attack(self):
        if self._next_attack == _ATK_CHARGE:
            self.state           = CHARGE
            self._charge_elapsed = 0.0
            self._charge_hit     = False
        elif self._next_attack == _ATK_SLAM:
            self.state            = SLAM_AIR
            self.vy               = sprite.BOSS_SLAM_JUMP_VY
            self._double_slammed  = False
        elif self._next_attack == _ATK_BONE:
            self._fire_bones()
            self.state             = WALK
            self._cooldown_elapsed = 0.0
        elif self._next_attack == _ATK_RAIN:
            from boss_hazards import RockRain
            players = game_world.get_players()
            tx = players[0].x if players else 960.0
            RockRain(sprite.BOSS_RAIN_COUNT[self._phase()], tx)
            camera.shake(10, 0.4, 0, 1)
            sound.play('explosion_push')
            self.state             = WALK
            self._cooldown_elapsed = 0.0
        elif self._next_attack == _ATK_LEAP:
            self._start_leap()

    # ---------------------------------------------------------------- CHARGE
    def _update_charge(self, frame_time):
        if not self._on_ground():
            self._enter_fall_grounded()
            return
        self._charge_elapsed += frame_time
        if self._charge_elapsed >= sprite.BOSS_CHARGE_MAX:
            self.state             = WALK
            self._cooldown_elapsed = 0.0
            return
        spd = sprite.BOSS_CHARGE_SPEED
        dx  = -spd * frame_time if self.flip else spd * frame_time
        if not self._ground_at_x(self.x + dx * 1.5):
            self.state             = WALK
            self._cooldown_elapsed = 0.0
            return
        new_x = self.x + dx
        if new_x < sprite.BOSS_BODY_HALF_W or new_x > 1920 - sprite.BOSS_BODY_HALF_W:
            self.state             = WALK
            self._cooldown_elapsed = 0.0
            return
        self.x = new_x
        # 돌진 중 바퀴 먼지
        self._charge_dust_t += frame_time
        if self._charge_dust_t >= 0.08:
            self._charge_dust_t = 0.0
            d_sign = -1 if self.flip else 1
            import fx
            fx.trigger_dust_puff(self.x - d_sign * 120, self.y - self.half_h, 30)
        if not self._charge_hit:
            for p in game_world.get_players():
                if (abs(self.x - p.x) < sprite.BOSS_BODY_HALF_W + _P_FOOT_HW and
                        abs(self.y - p.y) < self.half_h + _P_HALF_H):
                    d = -1 if self.flip else 1
                    p.receive_blast(d * sprite.BOSS_CHARGE_KNOCK[0],
                                    sprite.BOSS_CHARGE_KNOCK[1])
                    self._charge_hit = True
                    break

    def _settle_on(self, tile):
        sup = self.half_w * SUPPORT_RATIO
        lo = tile.left_x - sup + 6
        hi = tile.right_x + sup - 6
        if lo <= hi:
            self.x = max(lo, min(hi, self.x))

    def _ground_at_x(self, x):
        feet_y = self.y - self.half_h
        for tile in game_world.get_tiles():
            if x + self.half_w * 0.5 <= tile.left_x:
                continue
            if x - self.half_w * 0.5 >= tile.right_x:
                continue
            if abs(feet_y - tile.surface_y) <= 8:
                return True
        return False

    # ---------------------------------------------------------------- SLAM
    def _update_slam_air(self, frame_time):
        self.vy += GRAVITY * frame_time
        prev_y   = self.y
        self.y  += self.vy * frame_time
        if self.vy <= 0:
            prev_feet = prev_y - self.half_h
            curr_feet = self.y  - self.half_h
            for tile in game_world.get_tiles():
                if self.x + self.half_w <= tile.left_x:
                    continue
                if self.x - self.half_w >= tile.right_x:
                    continue
                if prev_feet >= tile.surface_y and curr_feet <= tile.surface_y:
                    self.y    = tile.surface_y + self.half_h
                    self.vy   = 0.0
                    self._settle_on(tile)
                    self._slam_land(tile.surface_y)
                    return

    def _slam_land(self, surface_y):
        sound.play('explosion_push')
        camera.shake(14, 0.35, 0, 1)
        self._slam_land_t = 0.0
        for d in (-1, 1):
            game_world.add(Shockwave(self.x + d * sprite.BOSS_BODY_HALF_W, surface_y, d))
        if self._phase() >= 2 and not self._double_slammed:
            self._double_slammed = True
            self.state = SLAM_AIR
            self.vy    = sprite.BOSS_SLAM_JUMP_VY
        else:
            self.state             = WALK
            self._cooldown_elapsed = 0.0

    # ---------------------------------------------------------------- GROGGY
    def _update_groggy(self, frame_time):
        self._groggy_elapsed += frame_time
        collapse_frames = sprite.SHEETS['enemy_collapse'][1]
        self.frame = min(self.frame + COLLAPSE_FPS * frame_time, float(collapse_frames - 1))
        if self._slide_vx != 0.0:
            from tile import ice_at
            mult = sprite.ICE_SLIDE_MULT if ice_at(self.x, self.y - self.half_h) else 1.0
            self._slide_progress += frame_time / (sprite.BOSS_ROLL_DECAY * mult)
            ratio = max(0.0, 1.0 - self._slide_progress)
            self.x += self._slide_vx * ratio * frame_time
        if not self._on_ground():
            self._enter_fall_grounded()
            return
        if self._groggy_elapsed >= sprite.BOSS_GROGGY_TIME[self._lives - 1]:
            self.state             = WALK
            self._cooldown_elapsed = 0.0
            self._slide_vx         = 0.0
            self.frame             = 0.0

    # ---------------------------------------------------------------- GONE
    def _update_gone(self, frame_time):
        self._gone_elapsed += frame_time
        if self._gone_elapsed >= sprite.BOSS_RESPAWN_DELAY:
            self._start_drop_in()

    def _start_drop_in(self):
        self._respawn_count += 1
        self.x        = sprite.BOSS_DROP_XS[(self._respawn_count - 1) % len(sprite.BOSS_DROP_XS)]
        self.y        = 1180.0
        self._drop_vy = 0.0
        self.flip     = self.x > 960
        self.frame    = 0.0
        self._guard_count       = 0
        self._guard_reset_timer = 0.0
        self.state    = DROP_IN

    # ---------------------------------------------------------------- DROP_IN
    def _update_drop_in(self, frame_time):
        self._drop_vy += GRAVITY * frame_time
        prev_y         = self.y
        self.y        += self._drop_vy * frame_time
        prev_feet      = prev_y - self.half_h
        curr_feet      = self.y  - self.half_h
        for tile in game_world.get_tiles():
            if self.x + self.half_w <= tile.left_x:
                continue
            if self.x - self.half_w >= tile.right_x:
                continue
            if prev_feet >= tile.surface_y and curr_feet <= tile.surface_y:
                self.y          = tile.surface_y + self.half_h
                self._drop_vy   = 0.0
                self._settle_on(tile)
                self._drop_land(tile.surface_y)
                return

    def _drop_land(self, surface_y):
        sound.play('explosion_push')
        camera.shake(14, 0.35, 0, 1)
        self._slam_land_t = 0.0
        for d in (-1, 1):
            game_world.add(Shockwave(self.x + d * sprite.BOSS_BODY_HALF_W, surface_y, d))
        self.state             = WALK
        self._cooldown_elapsed = 0.0
        self.frame             = 0.0
        if self._lives < 3:
            self._rage_t = sprite.BOSS_RAGE_TIME
            camera.shake(18, 0.6, 0, 1)
            sound.play('explosion_push')
            from boss_hazards import RockRain
            players = game_world.get_players()
            tx = players[0].x if players else 960.0
            RockRain(sprite.BOSS_RAIN_COUNT[self._phase()], tx)

    def _enter_fall_grounded(self):
        self._groggy_fall = (self.state == GROGGY)
        super()._enter_fall_grounded()

    # ---------------------------------------------------------------- FALL override
    def _update_fall(self, frame_time):
        self._fall_elapsed += frame_time
        self.vy += GRAVITY * frame_time
        prev_y   = self.y
        self.x  += self.vx * frame_time
        self.y  += self.vy * frame_time
        prev_feet = prev_y - self.half_h
        curr_feet = self.y  - self.half_h
        sup = self.half_w * SUPPORT_RATIO
        for tile in game_world.get_tiles():
            if self.x + sup <= tile.left_x:
                continue
            if self.x - sup >= tile.right_x:
                continue
            if prev_feet >= tile.surface_y and curr_feet <= tile.surface_y:
                self.y               = tile.surface_y + self.half_h
                self.vy              = 0.0
                self._slide_vx       = self.vx
                self._slide_progress = 0.0
                self.vx              = 0.0
                self._fall_blast_vx  = 0.0
                self._below_threshold = False
                self._fade_elapsed   = 0.0
                sound.play('bone_collapse')
                self.state             = COLLAPSE
                self.frame             = 0.0
                self._collapse_elapsed = 0.0
                self._reviving         = False
                return
        if not self._below_threshold and self.y < self._fade_threshold_y:
            self._below_threshold = True
            self._fade_elapsed    = 0.0
        if self._below_threshold:
            self._fade_elapsed += frame_time
        fall_frames = sprite.SHEETS['enemy_fall'][1]
        t = min(self._fall_elapsed / FALL_DURATION, 1.0)
        self.frame = t * (fall_frames - 1)
        if self.y < -self.half_h or self._fall_elapsed > 5.0:
            self._on_fell_off()

    def _on_fell_off(self):
        self._lives -= 1
        self._groggy_fall = False
        if self._lives > 0:
            self.state            = GONE
            self._gone_elapsed    = 0.0
            self.vx               = 0.0
            self.vy               = 0.0
            self._below_threshold = False
            self._fade_elapsed    = 0.0
            self._fall_elapsed    = 0.0
        else:
            game_world.remove(self)

    # ---------------------------------------------------------------- LEAP
    def _start_leap(self):
        players = game_world.get_players()
        if not players:
            self.state             = WALK
            self._cooldown_elapsed = 0.0
            return
        p  = players[0]
        tx = p.x
        for _ in range(30):
            if self._ground_at_x(tx):
                break
            tx += 40 if tx < self.x else -40
        else:
            self.state             = WALK
            self._cooldown_elapsed = 0.0
            return
        t              = 2.0 * sprite.BOSS_LEAP_VY / 2000.0
        self._leap_vx  = (tx - self.x) / t
        self.vy        = sprite.BOSS_LEAP_VY
        self.flip      = tx < self.x
        self.state     = LEAP_AIR

    def _update_leap_air(self, frame_time):
        self.vy    += GRAVITY * frame_time
        self.x     += self._leap_vx * frame_time
        prev_y      = self.y
        self.y     += self.vy * frame_time
        if self.vy <= 0:
            prev_feet = prev_y - self.half_h
            curr_feet = self.y  - self.half_h
            for tile in game_world.get_tiles():
                if self.x + self.half_w <= tile.left_x:
                    continue
                if self.x - self.half_w >= tile.right_x:
                    continue
                if prev_feet >= tile.surface_y and curr_feet <= tile.surface_y:
                    self.y         = tile.surface_y + self.half_h
                    self.vy        = 0.0
                    self._leap_vx  = 0.0
                    self._settle_on(tile)
                    self._slam_land(tile.surface_y)
                    return
        if self.y < self._fade_threshold_y:
            self._leap_vx = 0.0
            self._enter_fall_grounded()

    # ---------------------------------------------------------------- 뼈 던지기
    def _fire_bones(self):
        players = game_world.get_players()
        if not players:
            return
        p     = players[0]
        dx    = p.x - self.x
        dy    = p.y - self.y
        loft  = sprite.BOSS_BONE_SPEED / 3.0
        base  = math.atan2(dy + loft, dx)
        import boss_draw
        from shot import Shot
        fire_x, fire_y = boss_draw.rider_head(self)
        phase = self._phase()
        if phase >= 2:
            offsets = (-math.radians(20), -math.radians(10), 0.0,
                       math.radians(10), math.radians(20))
        elif phase >= 1:
            offsets = (-math.radians(10), 0.0, math.radians(10))
        else:
            offsets = (0.0,)
        for off in offsets:
            game_world.add(Shot(fire_x, fire_y, base + off,
                                speed=sprite.BOSS_BONE_SPEED,
                                gravity=sprite.BOSS_BONE_GRAVITY))
        sound.play('throw')

    # ---------------------------------------------------------------- draw
    def draw(self):
        import boss_draw; boss_draw.draw(self)
