import math
import sprite
import sound
import game_world
from enemy import Enemy, WALK


class BatEnemy(Enemy):
    IS_FLYING = True
    SHEET_WALK = 'bat_fly'
    SHEET_COLLAPSE = 'bat_collapse'
    SHEET_FALL = 'bat_fall'
    FRAME_SRC = 200
    ANIM_FPS = 18
    FLY_SPEED = 150.0
    FLY_RANGE = 300.0
    BOB_AMP = 12.0
    BOB_SPEED = 2.5
    TAKEOFF_SPEED = 220.0
    CONTACT_KNOCK = (750.0, 350.0)
    CONTACT_HALF_W = 60.0

    def __init__(self, x, y):
        super().__init__(x, y)
        self.y = float(y)
        self._home_y = self.y
        self._x_min = max(60, x - self.FLY_RANGE)
        self._x_max = min(1860, x + self.FLY_RANGE)
        self._t = 0.0
        self._swoop = 0
        self._swoop_target_y = 0.0

    def _update_walk(self, frame_time):
        self._t += frame_time
        walk_count = sprite.SHEETS[self.SHEET_WALK][1]
        self.frame = (self.frame + self.ANIM_FPS * frame_time) % walk_count
        if self._swoop == 0:
            vx = -self.FLY_SPEED if self.flip else self.FLY_SPEED
            self.x += vx * frame_time
            if self.x <= self._x_min:
                self.x = self._x_min
                self.flip = False
            elif self.x >= self._x_max:
                self.x = self._x_max
                self.flip = True
            if self.y < self._home_y:
                self.y = min(self.y + self.TAKEOFF_SPEED * frame_time, self._home_y)
            else:
                self.y = self._home_y + self.BOB_AMP * math.sin(self.BOB_SPEED * self._t)
                for p in game_world.get_players():
                    if abs(p.x - self.x) < sprite.BAT_SWOOP_RANGE_X and p.y < self.y:
                        self._swoop = 1
                        self._swoop_target_y = p.y
                        break
        elif self._swoop == 1:
            self.y -= sprite.BAT_SWOOP_SPEED * frame_time
            if self.y <= self._swoop_target_y or self.y <= self._fade_threshold_y + 100:
                self._swoop = 2
        elif self._swoop == 2:
            self.y += sprite.BAT_SWOOP_RETURN * frame_time
            if self.y >= self._home_y:
                self.y = self._home_y
                self._swoop = 0

    def receive_blast(self, vx, vy):
        if self.state == WALK:
            self._swoop = 0
            self._enter_fall_grounded()
            self.vx = vx * self.BLAST_MULT
            self.vy = max(vy * self.BLAST_MULT, 200.0)
            self._fall_blast_vx = self.vx
            sound.play('bone_collapse')
            return
        super().receive_blast(vx, vy)

    def freeze(self, vx):
        if self.state == WALK:
            self.receive_blast(vx, 0.0)
            return
        super().freeze(vx)
