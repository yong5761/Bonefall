import math
import random
import pico2d
import sprite
import camera
import game_world
import sound
import fx
import blast_fx
from boss_anim import Spring

FLOAT    = 0
SHATTER  = 1
GROUNDED = 2
RECOVER  = 3
GONE     = 4

_ATK_FIST   = 0
_ATK_RAIN   = 1
_ATK_BREATH = 2
_ATK_SWEEP  = 3

_FLOAT_Y       = 720.0
_VULN_Y        = 380.0
_VULN_TIME     = 2.0
_RECOVER_TIME  = 1.0
_GROUNDED_TIMES = (5.0, 5.0, 4.0)
_COOLDOWNS      = (3.0, 2.0, 1.4)
_CRACK_INVULN   = 0.4
_FLOAT_SPEED    = 160.0
_FLOAT_X_MIN    = 300.0
_FLOAT_X_MAX    = 1620.0
_BOB_AMP        = 12.0
_BOB_HZ         = 1.2

_GRAVITY       = -2000.0
_RAIN_COUNTS   = (3, 5, 7)
_RAIN_INTERVAL = 0.18

_FIST_TRACK_T     = 0.9
_FIST_PAUSE_T     = 0.15
_FIST_SPEED       = 2200.0
_FIST_LAND_T      = 0.5
_FIST_HAND2_DELAY = 0.35
_FIST_HIT_HW      = 110
_FIST_HIT_HH      = 160
_FIST_LAUNCH_HW   = 220
_FIST_LAUNCH_VY   = 1450.0

_SWEEP_WARN_T = 0.6
_SWEEP_SPEED  = 1400.0
_SWEEP_YOFFS  = 60.0

_BREATH_T      = 0.8
_ICE_DURATION  = 4.0
_BREATH_RANGE  = 480.0

_GONE_DELAY  = 1.5
_RESPAWN_X   = 960.0
_SHATTER_T   = 0.3

HALF_W = 90
HALF_H = 80
_P_HALF_H = int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE) // 2


class FrostWraith:
    IS_BOSS = True
    BLAST_REACH_BONUS = 120.0

    def __init__(self, x, y):
        self.x           = float(x)
        self.y           = 1300.0
        self._lives      = 3
        self.state       = FLOAT
        self.flip        = False
        self.vx          = 0.0
        self.vy          = 0.0
        self.half_w      = HALF_W
        self.half_h      = HALF_H

        self._y_spring   = Spring(1300.0, 60, 9)
        self._float_bob_t = 0.0

        self._in_vuln       = False
        self._vuln_elapsed  = 0.0
        self._cooldown_elapsed = -2.5

        self._attack     = None
        self._atk_phase  = 0
        self._atk_elapsed = 0.0
        self._last_attack = -1

        # Fist attack
        self._fist_x       = 0.0
        self._fist_y       = 0.0
        self._fist_surface = None
        self._fist_hit     = False
        self._hand2_active = False
        self._hand2_x      = 0.0
        self._hand2_y      = 0.0
        self._hand2_surf   = None
        self._hand2_elapsed = 0.0
        self._hand2_phase  = 0

        # Rain
        self._rain_spawned = 0
        self._rain_timer   = 0.0
        self._rain_count   = 5

        # Breath / ice tiles
        self._frozen_tiles = []  # (tile, timer, orig_is_ice)

        # Sweep
        self._sweep_x     = 0.0
        self._sweep_dir   = 0
        self._sweep_y     = 0.0

        # Crack system
        self._cracks         = 0
        self._crack_invuln_t = 999.0
        self._crack_flash_t  = 999.0

        # SHATTER
        self._shatter_elapsed = 0.0

        # GROUNDED
        self._grounded_elapsed = 0.0
        self._grounded_time    = 5.0
        self._on_floor         = False
        self._groggy_fall      = False

        # RECOVER
        self._recover_elapsed = 0.0
        self._recover_start_y = 0.0

        # GONE
        self._gone_elapsed = 0.0

        # draw
        self._slam_land_t = 999.0

        game_world.add(self)

    def _phase(self):
        return 4 - self._lives   # lives 3→1, phase 1→3

    # ── update ──────────────────────────────────────────────────────────────
    def update(self, frame_time):
        self._crack_invuln_t += frame_time
        self._crack_flash_t  += frame_time
        self._slam_land_t    += frame_time

        # Frozen tile timers
        still = []
        for tile, timer, orig in self._frozen_tiles:
            timer -= frame_time
            if timer <= 0.0:
                tile.is_ice = orig
                tile._frost = False
            else:
                still.append((tile, timer, orig))
        self._frozen_tiles = still

        # Face player
        players = game_world.get_players()
        if players:
            self.flip = players[0].x < self.x

        if   self.state == FLOAT:    self._update_float(frame_time)
        elif self.state == SHATTER:  self._update_shatter(frame_time)
        elif self.state == GROUNDED: self._update_grounded(frame_time)
        elif self.state == RECOVER:  self._update_recover(frame_time)
        elif self.state == GONE:     self._update_gone(frame_time)

    # ── FLOAT ───────────────────────────────────────────────────────────────
    def _update_float(self, frame_time):
        self._float_bob_t += frame_time

        # x tracking
        players = game_world.get_players()
        if players and not self._in_vuln:
            dx = players[0].x - self.x
            if abs(dx) > 1.0:
                self.x += math.copysign(
                    min(abs(dx), _FLOAT_SPEED * frame_time), dx)
        self.x = max(_FLOAT_X_MIN, min(_FLOAT_X_MAX, self.x))

        # y spring target
        if self._in_vuln:
            target_y = self._vuln_target_y()
            self._vuln_elapsed += frame_time
            if self._vuln_elapsed >= _VULN_TIME:
                self._in_vuln = False
                self._cooldown_elapsed = 0.0
        else:
            bob = _BOB_AMP * math.sin(
                self._float_bob_t * 2.0 * math.pi * _BOB_HZ)
            target_y = self._float_target_y() + bob

        self._y_spring.update(target_y, frame_time)
        self.y = self._y_spring.value

        # Attack FSM
        if self._attack is None and not self._in_vuln:
            ph = self._phase()
            if self._cooldown_elapsed >= _COOLDOWNS[ph - 1]:
                self._start_attack()
            else:
                self._cooldown_elapsed += frame_time
        elif self._attack is not None:
            self._update_attack(frame_time)

    def _start_attack(self):
        self._attack      = self._choose_attack()
        self._last_attack = self._attack
        self._atk_phase   = 0
        self._atk_elapsed = 0.0
        players = game_world.get_players()

        if self._attack == _ATK_RAIN:
            ph = self._phase()
            self._rain_count   = _RAIN_COUNTS[ph - 1]
            self._rain_spawned = 0
            self._rain_timer   = 0.0

        elif self._attack == _ATK_FIST:
            if players:
                p = players[0]
                self._fist_x       = p.x
                self._fist_y       = p.y + _P_HALF_H + 420.0
                self._fist_surface = self._find_surface_below(p.x)
            else:
                self._fist_x = self.x
                self._fist_y = _FLOAT_Y
                self._fist_surface = None
            self._fist_hit     = False
            self._hand2_active = False

        elif self._attack == _ATK_SWEEP:
            px = players[0].x if players else 960.0
            if px < 960.0:
                self._sweep_dir = -1
                self._sweep_x   = 1920.0
            else:
                self._sweep_dir = 1
                self._sweep_x   = 0.0
            self._sweep_y = self._find_arena_floor() + _SWEEP_YOFFS

    def _choose_attack(self):
        ph = self._phase()
        pool = [_ATK_FIST, _ATK_RAIN]
        if ph >= 2:
            pool.append(_ATK_BREATH)
        if ph >= 3:
            pool.append(_ATK_SWEEP)
        elif ph >= 2 and random.random() < 0.3:
            pool.append(_ATK_SWEEP)
        choices = [a for a in pool if a != self._last_attack]
        return random.choice(choices if choices else pool)

    def _update_attack(self, frame_time):
        a = self._attack
        if   a == _ATK_FIST:   self._update_fist(frame_time)
        elif a == _ATK_RAIN:   self._update_rain(frame_time)
        elif a == _ATK_BREATH: self._update_breath(frame_time)
        elif a == _ATK_SWEEP:  self._update_sweep(frame_time)

    def _end_attack(self):
        self._attack       = None
        self._in_vuln      = True
        self._vuln_elapsed = 0.0

    # ── FIST ────────────────────────────────────────────────────────────────
    def _update_fist(self, frame_time):
        self._atk_elapsed += frame_time
        ph = self._atk_phase

        if ph == 0:    # tracking 0.7 s
            players = game_world.get_players()
            if players and self._atk_elapsed < _FIST_TRACK_T:
                p = players[0]
                self._fist_x       = p.x
                self._fist_y       = p.y + _P_HALF_H + 420.0
                self._fist_surface = self._find_surface_below(p.x)
            if self._atk_elapsed >= _FIST_TRACK_T:
                self._atk_phase, self._atk_elapsed = 1, 0.0

        elif ph == 1:  # pause 0.15 s
            if self._atk_elapsed >= _FIST_PAUSE_T:
                self._atk_phase, self._atk_elapsed = 2, 0.0

        elif ph == 2:  # falling
            self._fist_y -= _FIST_SPEED * frame_time
            surf = self._fist_surface
            if (surf is not None and self._fist_y <= surf) or self._fist_y < 0:
                if surf is not None:
                    self._fist_y = surf
                self._impact(self._fist_x, surf or 0.0)
                self._atk_phase, self._atk_elapsed = 3, 0.0

        elif ph == 3:  # land wait 0.5 s
            if self._atk_elapsed >= _FIST_LAND_T:
                if self._phase() >= 3:
                    self._start_hand2()
                    self._atk_phase, self._atk_elapsed = 4, 0.0
                else:
                    self._end_attack()

        elif ph == 4:  # hand2 follow-up
            if self._hand2_active:
                self._update_hand2(frame_time)

    def _impact(self, hit_x, surface_y):
        sound.play('explosion_push')
        camera.shake(24, 0.4, 0, 1)
        camera.hitstop(0.05)
        blast_fx.spawn(hit_x, surface_y + 30, 2)
        fx.trigger_debris(hit_x, surface_y)
        fx.trigger_dust_puff(hit_x, surface_y, 120)
        self._slam_land_t = 0.0
        for p in game_world.get_players():
            feet = p.y - _P_HALF_H
            if (abs(p.x - hit_x) < _FIST_LAUNCH_HW and
                    -10.0 <= feet - surface_y <= 60.0):
                sign = 1.0 if p.x >= hit_x else -1.0
                p.hazard_hit(sign * 260.0, _FIST_LAUNCH_VY)

    def _start_hand2(self):
        self._hand2_active  = True
        self._hand2_phase   = 0
        self._hand2_elapsed = 0.0
        players = game_world.get_players()
        if players:
            p = players[0]
            self._hand2_x    = p.x
            self._hand2_y    = p.y + _P_HALF_H + 420.0
            self._hand2_surf = self._find_surface_below(p.x)
        else:
            self._hand2_x    = self.x
            self._hand2_y    = _FLOAT_Y
            self._hand2_surf = None

    def _update_hand2(self, frame_time):
        self._hand2_elapsed += frame_time
        ph = self._hand2_phase

        if ph == 0:    # delay / tracking
            players = game_world.get_players()
            if players and self._hand2_elapsed < _FIST_HAND2_DELAY:
                p = players[0]
                self._hand2_x    = p.x
                self._hand2_y    = p.y + _P_HALF_H + 420.0
                self._hand2_surf = self._find_surface_below(p.x)
            if self._hand2_elapsed >= _FIST_HAND2_DELAY:
                self._hand2_phase, self._hand2_elapsed = 1, 0.0

        elif ph == 1:  # pause
            if self._hand2_elapsed >= _FIST_PAUSE_T:
                self._hand2_phase, self._hand2_elapsed = 2, 0.0

        elif ph == 2:  # falling
            self._hand2_y -= _FIST_SPEED * frame_time
            surf = self._hand2_surf
            if (surf is not None and self._hand2_y <= surf) or self._hand2_y < 0:
                if surf is not None:
                    self._hand2_y = surf
                self._impact(self._hand2_x, surf or 0.0)
                self._hand2_phase, self._hand2_elapsed = 3, 0.0

        elif ph == 3:  # wait
            if self._hand2_elapsed >= _FIST_LAND_T:
                self._hand2_active = False
                self._end_attack()

    # ── RAIN ────────────────────────────────────────────────────────────────
    def _update_rain(self, frame_time):
        self._rain_timer += frame_time
        players = game_world.get_players()
        tx = players[0].x if players else self.x

        while self._rain_spawned < self._rain_count:
            if self._rain_timer < self._rain_spawned * _RAIN_INTERVAL:
                break
            if self._rain_spawned == 0:
                x = tx
            else:
                x = max(60.0, min(1860.0, tx + random.uniform(-600.0, 600.0)))
            from boss_hazards import FallingRock
            FallingRock(x, kind='icicle')
            self._rain_spawned += 1

        if (self._rain_spawned >= self._rain_count and
                self._rain_timer >= (self._rain_count - 1) * _RAIN_INTERVAL + 0.6):
            self._end_attack()

    # ── BREATH ──────────────────────────────────────────────────────────────
    def _update_breath(self, frame_time):
        self._atk_elapsed += frame_time
        if self._atk_elapsed >= _BREATH_T and self._atk_phase == 0:
            players = game_world.get_players()
            if players:
                px = players[0].x
                for tile in game_world.get_tiles():
                    if tile.is_weak or tile.conveyor_dir != 0:
                        continue
                    if tile.tile_index > 3:        # only '#' tile art
                        continue
                    if abs(tile.cx - px) > _BREATH_RANGE:
                        continue
                    if any(t is tile for t, _, _ in self._frozen_tiles):
                        continue
                    orig = tile.is_ice
                    tile.is_ice = True
                    tile._frost = True
                    self._frozen_tiles.append((tile, _ICE_DURATION, orig))
            self._atk_phase = 1

        if self._atk_phase == 1:
            self._end_attack()

    # ── SWEEP ───────────────────────────────────────────────────────────────
    def _update_sweep(self, frame_time):
        self._atk_elapsed += frame_time

        if self._atk_phase == 0:   # warning
            if self._atk_elapsed >= _SWEEP_WARN_T:
                self._atk_phase, self._atk_elapsed = 1, 0.0

        elif self._atk_phase == 1: # sweeping
            prev_x = self._sweep_x
            self._sweep_x += self._sweep_dir * _SWEEP_SPEED * frame_time

            # Hit grounded players in path
            for p in game_world.get_players():
                p_feet = p.y - _P_HALF_H
                if abs(p_feet - self._sweep_y) > 100:
                    continue
                if getattr(p, 'state', -1) in (2, 3):
                    continue
                lo = min(prev_x, self._sweep_x)
                hi = max(prev_x, self._sweep_x)
                if lo - 40 <= p.x <= hi + 40:
                    p.hazard_hit(self._sweep_dir * 1100.0, 450.0)

            done = ((self._sweep_dir > 0 and self._sweep_x > 1940.0) or
                    (self._sweep_dir < 0 and self._sweep_x < -20.0))
            if done:
                self._end_attack()

    # ── SHATTER ─────────────────────────────────────────────────────────────
    def _start_shatter(self):
        self.state = SHATTER
        self._shatter_elapsed = 0.0
        blast_fx.spawn(self.x, self.y, 2)
        for _ in range(3):
            fx.trigger_debris(self.x, self.y)
        camera.shake(24, 0.5, 0, 1)
        camera.hitstop(0.08)
        sound.play('explosion_push')

    def _update_shatter(self, frame_time):
        self._shatter_elapsed += frame_time
        if self._shatter_elapsed >= _SHATTER_T:
            self.state             = GROUNDED
            self.vx                = 0.0
            self.vy                = 0.0
            self._grounded_elapsed = 0.0
            self._on_floor         = False
            self._groggy_fall      = True
            ph = self._phase()
            self._grounded_time = _GROUNDED_TIMES[ph - 1]

    # ── GROUNDED ────────────────────────────────────────────────────────────
    def _update_grounded(self, frame_time):
        if not self._on_floor:
            self.vy += _GRAVITY * frame_time
            prev_y  = self.y
            self.x += self.vx * frame_time
            self.y += self.vy * frame_time
            prev_feet = prev_y  - self.half_h
            curr_feet = self.y  - self.half_h
            support = self.half_w * 0.4
            for tile in game_world.get_tiles():
                if self.x + support <= tile.left_x:  continue
                if self.x - support >= tile.right_x: continue
                if prev_feet >= tile.surface_y > curr_feet:
                    self.y    = tile.surface_y + self.half_h
                    self.vy   = 0.0
                    self.vx  *= 0.8
                    self._on_floor = True
                    sound.play('bone_collapse')
                    camera.shake(10, 0.25, 0, 1)
                    fx.trigger_dust_puff(self.x, tile.surface_y, 50)
                    break
            if self.y < -self.half_h * 3:
                self._on_fell_off()
                return
        else:
            self._grounded_elapsed += frame_time
            # Sliding
            if self.vx != 0.0:
                from tile import ice_at
                if ice_at(self.x, self.y - self.half_h):
                    self.vx -= self.vx * sprite.ICE_TILE_FRICTION * frame_time
                else:
                    decel = math.copysign(
                        min(abs(self.vx), 700.0 * frame_time), self.vx)
                    self.vx -= decel
                if abs(self.vx) < 20:
                    self.vx = 0.0
                self.x += self.vx * frame_time
                self.x = max(60.0, min(1860.0, self.x))
            if not self._check_on_ground():
                self._on_floor = False
            if self.y < -self.half_h * 3:
                self._on_fell_off()
                return
            if self._grounded_elapsed >= self._grounded_time:
                self._start_recover()

    def _check_on_ground(self):
        feet_y = self.y - self.half_h
        support = self.half_w * 0.4
        for tile in game_world.get_tiles():
            if self.x + support <= tile.left_x:  continue
            if self.x - support >= tile.right_x: continue
            if abs(feet_y - tile.surface_y) <= 10:
                return True
        return False

    # ── RECOVER ─────────────────────────────────────────────────────────────
    def _start_recover(self):
        self.state             = RECOVER
        self._recover_elapsed  = 0.0
        self._recover_start_y  = self.y
        self._y_spring.snap(self.y)

    def _update_recover(self, frame_time):
        self._recover_elapsed += frame_time
        t = min(self._recover_elapsed / _RECOVER_TIME, 1.0)
        ease = t * t * (3.0 - 2.0 * t)
        self.y = self._recover_start_y + ease * (_FLOAT_Y - self._recover_start_y)
        if self._recover_elapsed >= _RECOVER_TIME:
            self.y    = _FLOAT_Y
            self._y_spring.snap(_FLOAT_Y)
            self.state             = FLOAT
            self._attack           = None
            self._in_vuln          = False
            self._cooldown_elapsed = 0.0
            self._cracks           = 0
            self._crack_invuln_t   = 999.0
            self._crack_flash_t    = 0.0   # revival white flash

    # ── GONE ────────────────────────────────────────────────────────────────
    def _on_fell_off(self):
        if self._groggy_fall:
            self._lives     -= 1
            self._groggy_fall = False
        if self._lives <= 0:
            for tile, _, orig in self._frozen_tiles:
                tile.is_ice = orig
                tile._frost = False
            self._frozen_tiles.clear()
            game_world.remove(self)
            return
        self.state         = GONE
        self._gone_elapsed = 0.0
        self.vx = self.vy  = 0.0
        self._on_floor     = False
        import cinematic
        camera.shake(20, 0.6, 0, 1)
        cinematic.start_letterbox(1.4, '서리 망령 - 분노')

    def _update_gone(self, frame_time):
        self._gone_elapsed += frame_time
        if self._gone_elapsed >= _GONE_DELAY:
            self._start_drop_in()

    def _start_drop_in(self):
        self.x             = _RESPAWN_X
        self.y             = 1300.0
        self._y_spring.snap(1300.0)
        self.state         = FLOAT
        self._attack       = None
        self._in_vuln      = False
        self._vuln_elapsed = 0.0
        self._cooldown_elapsed = 0.0
        self._cracks           = 0
        self._crack_invuln_t   = 999.0
        self._groggy_fall      = False

    # ── BLAST ───────────────────────────────────────────────────────────────
    def receive_blast(self, vx, vy, blast_type=0):
        if self.state == FLOAT:
            if blast_type == 2:
                blast_fx.spawn(self.x, self.y, 2)
                return
            if self._crack_invuln_t < _CRACK_INVULN:
                return
            self._crack_invuln_t = 0.0
            self._crack_flash_t  = 0.0
            self._cracks = min(3, self._cracks + 1)
            sound.play('ice_break')
            blast_fx.spawn(self.x, self.y, 2)
            fx.trigger_debris(self.x, self.y)
            camera.shake(14, 0.25, 0, 1)
            camera.hitstop(0.07)
            if self._cracks >= 3:
                self._start_shatter()
        elif self.state == GROUNDED:
            if blast_type == 2:
                blast_fx.spawn(self.x, self.y, 2)
                return
            self.vx = vx * 1.4
            if self._on_floor:
                self.vy = min(max(vy * 0.4, 150.0), 450.0)
            else:
                self.vy = max(vy * 0.4, self.vy)
            self._on_floor = False

    # ── HELPERS ─────────────────────────────────────────────────────────────
    def _find_surface_below(self, x):
        best = None
        for tile in game_world.get_tiles():
            if x + 60 <= tile.left_x or x - 60 >= tile.right_x:
                continue
            if best is None or tile.surface_y > best:
                best = tile.surface_y
        return best

    def _find_arena_floor(self):
        best = None
        for tile in game_world.get_tiles():
            if best is None or tile.surface_y < best:
                best = tile.surface_y
        return best if best is not None else 160.0

    def _vuln_target_y(self):
        surf = self._find_surface_below(self.x)
        return (surf if surf is not None else self._find_arena_floor()) + 220.0

    def _float_target_y(self):
        players = game_world.get_players()
        if not players:
            return _FLOAT_Y
        feet = players[0].y - _P_HALF_H
        return min(900.0, max(_FLOAT_Y, feet + 460.0))

    def weak_zone(self):
        surf = self._find_surface_below(self.x)
        if surf is None:
            return None
        import explosion
        bomb_y = surf + int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE) // 4
        reach = explosion.RADIUS + self.BLAST_REACH_BONUS
        dy = self.y - bomb_y
        if dy >= reach:
            return None
        return surf, (reach * reach - dy * dy) ** 0.5

    def draw(self):
        import wraith_draw
        wraith_draw.draw(self)
