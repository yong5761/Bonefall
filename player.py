import pico2d
import sprite
import camera
import game_world
import sound

IDLE = 0
WALK = 1
JUMP = 2
BLAST = 3
PLANT = 4

GRAVITY = -2000.0
JUMP_VY = 900.0
MOVE_SPEED = 470.0
FOOT_HALF_W = int(sprite.FOOT_HALF_W_SRC * sprite.DRAW_SCALE)
HALF_H = int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE) // 2

_STATE_SHEET = {
    IDLE: 'player_idle',
    WALK: 'player_walk',
    JUMP: 'player_jump',
    BLAST: 'player_blast',
    PLANT: 'player_plant',
}

LAND_SOUND_VY = 220.0


class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.start_x = float(x)
        self.start_y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.state = IDLE
        self.flip = False
        self.frame = 0.0
        self._blast_vx = 0.0
        self._blast_elapsed = 0.0
        self._blast_air_elapsed = 0.0
        self._control_vx = 0.0
        self.died = False
        self._freeze_remaining = 0.0
        self._trip_remaining = 0.0
        self._hazard_grace = 0.0

    def hazard_hit(self, vx, vy):
        if self._hazard_grace > 0.0:
            return False
        self.receive_blast(vx, vy)
        self._hazard_grace = sprite.HAZARD_GRACE
        return True

    def handle_event(self, event):
        if self._trip_remaining > 0.0:
            return
        if event.type == pico2d.SDL_KEYDOWN:
            if event.key == pico2d.SDLK_SPACE and self.state not in (JUMP, BLAST, PLANT):
                self.vy = JUMP_VY
                sound.play('jump')
                self.state = JUMP
                self.frame = 0.0
            elif event.key == pico2d.SDLK_z and self.state not in (PLANT, BLAST):
                import bomb
                target = None
                for c in game_world.get_cannons():
                    if c.in_reach(self.x, self.y):
                        target = c
                        break
                if target is not None and not bomb.is_busy():
                    bomb.reserve()
                    target.load(bomb.get_type())
                else:
                    bomb.throw(self.x, self.y, self.flip)
                self.state = PLANT
                self.frame = 0.0

    def trip(self, t):
        self._trip_remaining = max(self._trip_remaining, t)

    def freeze(self, vx):
        self._freeze_remaining = sprite.PLAYER_FREEZE_TIME
        self.vx = vx

    def receive_blast(self, vx, vy):
        self.vx = vx
        self.vy = vy
        self._blast_vx = vx
        self._blast_elapsed = 0.0
        self._blast_air_elapsed = 0.0
        self.state = BLAST
        self.frame = 0.0
        spd = (vx * vx + vy * vy) ** 0.5
        if spd < 1.0:
            sdx, sdy = 0.0, 1.0
        else:
            sdx, sdy = vx / spd, vy / spd
        camera.shake(20, sprite.BLAST_DECAY, sdx, sdy)

    def update(self, frame_time, keys):
        self._hazard_grace = max(0.0, self._hazard_grace - frame_time)
        if self._freeze_remaining > 0.0:
            self._freeze_remaining -= frame_time
            if self._freeze_remaining <= 0.0:
                self._freeze_remaining = 0.0
                sound.play('ice_break')
            prev_y = self.y
            on_ground = self._on_ground()
            if not on_ground:
                self.vy += GRAVITY * frame_time
            else:
                self.vy = 0.0
            self.x += self.vx * frame_time
            self.y += self.vy * frame_time
            half_sprite_w = int(sprite.BODY_HALF_W_SRC * sprite.DRAW_SCALE)
            self.x = max(float(half_sprite_w), min(1920.0 - half_sprite_w, self.x))
            if not on_ground and self.vy <= 0:
                saved = self.frame
                self._try_land(prev_y)
                self.frame = saved
            if self.y < -300:
                self._reset()
            return

        if self._trip_remaining > 0.0:
            self._trip_remaining = max(0.0, self._trip_remaining - frame_time)
            keys = []

        if self.state == PLANT:
            left = pico2d.SDLK_LEFT in keys
            right = pico2d.SDLK_RIGHT in keys
            if left and not right:
                plant_target = -MOVE_SPEED
                self.flip = True
            elif right and not left:
                plant_target = MOVE_SPEED
                self.flip = False
            else:
                plant_target = 0.0
            from tile import ice_at as _ice_at
            if _ice_at(self.x, self.y - HALF_H):
                rate = sprite.ICE_PLAYER_DECEL if plant_target == 0.0 else sprite.ICE_PLAYER_ACCEL
                step = rate * frame_time
                diff = plant_target - self.vx
                if abs(diff) <= step:
                    self.vx = plant_target
                else:
                    self.vx += step if diff > 0 else -step
            else:
                self.vx = plant_target
            on_ground = self._on_ground()
            if not on_ground:
                self.vy += GRAVITY * frame_time
            else:
                self.vy = 0.0
            prev_y = self.y
            self.x += self.vx * frame_time
            self.y += self.vy * frame_time
            half_sprite_w = int(sprite.BODY_HALF_W_SRC * sprite.DRAW_SCALE)
            self.x = max(float(half_sprite_w), min(1920.0 - half_sprite_w, self.x))
            if not on_ground and self.vy <= 0:
                saved_frame = self.frame
                self._try_land(prev_y)
                self.frame = saved_frame
            plant_count = sprite.SHEETS[_STATE_SHEET[PLANT]][1]
            self.frame += sprite.PLANT_FPS * frame_time
            if self.frame >= plant_count:
                self.frame = 0.0
                if self._on_ground():
                    self.state = WALK if (left or right) else IDLE
                else:
                    self.state = JUMP
            if self.y < -300:
                self._reset()
            return

        if self.state == BLAST:
            from tile import ice_at
            on_ground = self._on_ground()
            if on_ground:
                self._blast_air_elapsed = 0.0
                on_ice = ice_at(self.x, self.y - HALF_H)
                mult = sprite.ICE_SLIDE_MULT if on_ice else 1.0
                self._blast_elapsed += frame_time / (sprite.BLAST_DECAY * mult)
            else:
                self._blast_air_elapsed += frame_time
                self._blast_elapsed += (frame_time * sprite.BLAST_AIR_DECAY_RATIO
                                        / sprite.BLAST_DECAY)
            ratio = max(0.0, 1.0 - self._blast_elapsed)
            self.vx = self._blast_vx * ratio
            left = pico2d.SDLK_LEFT in keys
            right = pico2d.SDLK_RIGHT in keys
            if left and not right:
                self._control_vx = -MOVE_SPEED * sprite.AIR_CONTROL_RATIO
                self.flip = True
            elif right and not left:
                self._control_vx = MOVE_SPEED * sprite.AIR_CONTROL_RATIO
                self.flip = False
            else:
                self._control_vx = 0.0
            prev_y = self.y
            self.vy += GRAVITY * frame_time
            self.x += (self.vx + self._control_vx) * frame_time
            self.y += self.vy * frame_time
            half_sprite_w = int(sprite.BODY_HALF_W_SRC * sprite.DRAW_SCALE)
            self.x = max(float(half_sprite_w), min(1920.0 - half_sprite_w, self.x))
            prev_feet = prev_y - HALF_H
            curr_feet = self.y - HALF_H
            landed = False
            for tile in game_world.get_tiles():
                if self.x + FOOT_HALF_W <= tile.left_x or self.x - FOOT_HALF_W >= tile.right_x:
                    continue
                if prev_feet >= tile.surface_y and curr_feet <= tile.surface_y:
                    self.y = tile.surface_y + HALF_H
                    if self.vy < -LAND_SOUND_VY:
                        sound.play('land')
                    self.vy = 0.0
                    landed = True
                    break
            if landed and self._blast_elapsed >= 1.0:
                self.state = WALK if (left or right) else IDLE
            elif self._blast_air_elapsed >= sprite.BLAST_AIR_LIMIT:
                self.state = WALK if (left or right) else IDLE
            if self.y < -300:
                self._reset()
            blast_count = sprite.SHEETS['player_blast'][1]
            self.frame = min(self._blast_elapsed * blast_count, float(blast_count - 1))
            return

        left = pico2d.SDLK_LEFT in keys
        right = pico2d.SDLK_RIGHT in keys

        if left and not right:
            target_vx = -MOVE_SPEED
            self.flip = True
        elif right and not left:
            target_vx = MOVE_SPEED
            self.flip = False
        else:
            target_vx = 0.0

        from tile import ice_at
        if self.state != JUMP and ice_at(self.x, self.y - HALF_H):
            rate = sprite.ICE_PLAYER_DECEL if target_vx == 0.0 else sprite.ICE_PLAYER_ACCEL
            step = rate * frame_time
            diff = target_vx - self.vx
            if abs(diff) <= step:
                self.vx = target_vx
            else:
                self.vx += step if diff > 0 else -step
        else:
            self.vx = target_vx

        if self.state == JUMP:
            self.vy += GRAVITY * frame_time

        prev_y = self.y
        self.x += self.vx * frame_time
        self.y += self.vy * frame_time

        half_sprite_w = int(sprite.BODY_HALF_W_SRC * sprite.DRAW_SCALE)
        self.x = max(float(half_sprite_w), min(1920.0 - half_sprite_w, self.x))

        if self.state == JUMP:
            if self.vy <= 0 and self._try_land(prev_y):
                self.state = WALK if (left or right) else IDLE
        else:
            if not self._on_ground():
                self.state = JUMP
                self.vy = 0.0
            else:
                self.state = WALK if (left or right) else IDLE

        if self.y < -300:
            self._reset()

        if self.state == IDLE:
            self.frame = (self.frame + sprite.IDLE_FPS * frame_time) % sprite.SHEETS[_STATE_SHEET[IDLE]][1]
        elif self.state == WALK:
            self.frame = (self.frame + sprite.WALK_FPS * frame_time) % sprite.SHEETS[_STATE_SHEET[WALK]][1]
        else:
            if self.vy > 820:
                self.frame = 0.0
            elif self.vy > 730:
                self.frame = 1.0
            elif self.vy > 640:
                self.frame = 2.0
            elif self.vy > 550:
                self.frame = 3.0
            elif self.vy > 460:
                self.frame = 4.0
            elif self.vy > 375:
                self.frame = 5.0
            elif self.vy > 290:
                self.frame = 6.0
            elif self.vy > 205:
                self.frame = 7.0
            elif self.vy > 125:
                self.frame = 8.0
            elif self.vy > 45:
                self.frame = 9.0
            elif self.vy > -45:
                self.frame = 10.0
            elif self.vy > -125:
                self.frame = 11.0
            elif self.vy > -205:
                self.frame = 12.0
            elif self.vy > -290:
                self.frame = 13.0
            elif self.vy > -375:
                self.frame = 14.0
            elif self.vy > -460:
                self.frame = 15.0
            elif self.vy > -550:
                self.frame = 16.0
            elif self.vy > -640:
                self.frame = 17.0
            elif self.vy > -730:
                self.frame = 18.0
            elif self.vy > -820:
                self.frame = 19.0
            else:
                self.frame = 20.0

    def _try_land(self, prev_y):
        prev_feet = prev_y - HALF_H
        curr_feet = self.y - HALF_H
        for tile in game_world.get_tiles():
            if self.x + FOOT_HALF_W <= tile.left_x or self.x - FOOT_HALF_W >= tile.right_x:
                continue
            if prev_feet > tile.surface_y and curr_feet <= tile.surface_y:
                self.y = tile.surface_y + HALF_H
                if self.vy < -LAND_SOUND_VY:
                    sound.play('land')
                self.vy = 0.0
                self.frame = 0.0
                return True
        return False

    def _on_ground(self):
        feet_y = self.y - HALF_H
        for tile in game_world.get_tiles():
            if self.x + FOOT_HALF_W <= tile.left_x or self.x - FOOT_HALF_W >= tile.right_x:
                continue
            if abs(feet_y - tile.surface_y) <= 4:
                return True
        return False

    def _reset(self):
        import bomb
        bomb.remove_active()
        self.x = self.start_x
        self.y = self.start_y
        self.vx = 0.0
        self.vy = 0.0
        self.state = IDLE
        self.frame = 0.0
        self.died = True
        self._trip_remaining = 0.0

    def draw(self):
        draw_y = self.y + camera.oy - sprite.FOOT_MARGIN * sprite.DRAW_SCALE
        tint = sprite.FROZEN_TINT if self._freeze_remaining > 0.0 else None
        if self._trip_remaining > 0.0 and self.state != BLAST:
            path, _ = sprite.SHEETS['player_blast']
            frame_idx = 8
        else:
            path, _ = sprite.SHEETS[_STATE_SHEET[self.state]]
            frame_idx = int(self.frame)
        sprite.draw_frame(
            path, frame_idx, sprite.PLAYER_SRC, sprite.PLAYER_SRC,
            self.x + camera.ox, draw_y, self.flip, tint=tint,
            scale=sprite.PLAYER_FRAME * sprite.DRAW_SCALE / sprite.PLAYER_SRC
        )
