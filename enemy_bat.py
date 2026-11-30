import math
import sprite
import sound
from enemy import Enemy, WALK


class BatEnemy(Enemy):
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

    def __init__(self, x, y):
        super().__init__(x, y)
        self.y = float(y)
        self._home_y = self.y
        self._x_min = max(60, x - self.FLY_RANGE)
        self._x_max = min(1860, x + self.FLY_RANGE)
        self._t = 0.0

    def _update_walk(self, frame_time):
        self._t += frame_time
        walk_count = sprite.SHEETS[self.SHEET_WALK][1]
        self.frame = (self.frame + self.ANIM_FPS * frame_time) % walk_count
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

    def receive_blast(self, vx, vy):
        if self.state == WALK:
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
