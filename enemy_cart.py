import random
import sprite
import camera
import game_world
import sound
from enemy import Enemy, ENEMY_WALK_SPEED, WALK


class CartEnemy(Enemy):
    SHEET_WALK = 'cart_walk'
    SHEET_COLLAPSE = 'cart_collapse'
    SHEET_FALL = 'cart_fall'
    FRAME_SRC = 200
    DRAW_SCALE_MULT = 1.3
    WALK_SPEED = ENEMY_WALK_SPEED * 1.9
    ANIM_FPS = 28
    CART_PAUSE = 0.5
    CONTACT_KNOCK = (1250.0, 420.0)
    CONTACT_HALF_W = 110.0

    def __init__(self, x, y):
        super().__init__(x, y)
        self._pausing = False
        self._pause_elapsed = 0.0

    def _update_walk(self, frame_time):
        if self._pausing:
            if not self._on_ground():
                self._pausing = False
                self._enter_fall_grounded()
                return
            self._pause_elapsed += frame_time
            if self._pause_elapsed >= self.CART_PAUSE:
                self._pausing = False
                self._pause_elapsed = 0.0
                self.flip = not self.flip
            return
        walk_count = sprite.SHEETS[self.SHEET_WALK][1]
        self.frame = (self.frame + self.ANIM_FPS * frame_time) % walk_count
        if not self._on_ground():
            self._enter_fall_grounded()
            return
        vx = -self.WALK_SPEED if self.flip else self.WALK_SPEED
        prev_x = self.x
        self.x += vx * frame_time
        if not self._on_ground():
            self.x = prev_x
            self._pausing = True
            self._pause_elapsed = 0.0

    def _check_contact(self, frame_time):
        self._contact_cd = max(0.0, self._contact_cd - frame_time)
        if self._pausing:
            return
        if self._contact_cd > 0.0 or self.state != WALK or self.CONTACT_KNOCK[0] <= 0.0:
            return
        for p in game_world.get_players():
            if abs(p.x - self.x) > self.CONTACT_HALF_W + 20.0: continue
            if abs(p.y - self.y) > 90.0 * self.DRAW_SCALE_MULT: continue
            d = -1.0 if self.flip else 1.0
            p.receive_blast(d * self.CONTACT_KNOCK[0], self.CONTACT_KNOCK[1])
            p.trip(sprite.TRIP_TIME)
            camera.hitstop(0.04)
            self._contact_cd = sprite.CONTACT_COOLDOWN
            sound.play('land')
            return

    def draw(self):
        if self._pausing:
            saved_x = self.x
            self.x += random.uniform(-2, 2) * sprite.DRAW_SCALE
            super().draw()
            self.x = saved_x
        else:
            super().draw()
