import pico2d
import sprite
import camera
import game_world
import sound
import fx

HALF_W = 40
HALF_H = 56
GRAVITY = -2000.0
_FUSE_TIME = 0.3


class Barrel:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self._vy = 0.0
        self._ignited = False
        self._fuse = 0.0
        self._pulse_t = 0.0

    def receive_blast(self, vx, vy):
        if self._ignited:
            return
        self._ignited = True
        sound.play('lever_pull')
        fx.trigger_debris(self.x, self.y)
        camera.shake(5, 0.12, 0.0, 1.0)

    def update(self, frame_time):
        if self.y < -300:
            game_world.remove(self)
            return
        if not self._on_ground():
            self._vy += GRAVITY * frame_time
            prev_y = self.y
            self.y += self._vy * frame_time
            if self._vy <= 0:
                self._try_land(prev_y)
        else:
            self._vy = 0.0

        if self._ignited:
            self._fuse += frame_time
            self._pulse_t += frame_time
            if self._pulse_t >= 0.1:
                self._pulse_t -= 0.1
                camera.shake(3, 0.06, 0.0, 1.0)
            if self._fuse >= _FUSE_TIME:
                import explosion
                game_world.add(explosion.Explosion(self.x, self.y, 0))
                camera.shake(22, 0.45, 0.0, 1.0)
                game_world.remove(self)
                return

    def _on_ground(self):
        feet_y = self.y - HALF_H
        for tile in game_world.get_tiles():
            if self.x + HALF_W <= tile.left_x or self.x - HALF_W >= tile.right_x:
                continue
            if abs(feet_y - tile.surface_y) <= 4:
                return True
        return False

    def _try_land(self, prev_y):
        prev_feet = prev_y - HALF_H
        curr_feet = self.y - HALF_H
        for tile in game_world.get_tiles():
            if self.x + HALF_W <= tile.left_x or self.x - HALF_W >= tile.right_x:
                continue
            if prev_feet > tile.surface_y and curr_feet <= tile.surface_y:
                self.y = tile.surface_y + HALF_H
                self._vy = 0.0
                return True
        return False

    def draw(self):
        img = sprite.load('assets/barrel.png')
        sx = int(self.x + camera.ox)
        sy = int(self.y + camera.oy - 4)
        if self._ignited:
            blink = int(self._fuse / 0.075) % 2 == 0
            if blink:
                pico2d.SDL_SetTextureColorMod(img.texture, 255, 160, 60)
        img.draw(sx, sy, 112, 112)
        if self._ignited:
            pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
