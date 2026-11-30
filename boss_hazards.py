import math
import random
import pico2d
import sprite
import camera
import game_world
import sound
import fx


class FallingRock:
    def __init__(self, x, knock_dir=None, kind='rock'):
        self.x = float(x)
        self._kind = kind
        self.y = 1180.0
        self._knock_dir = knock_dir
        self._warn = sprite.BOSS_RAIN_WARN
        self._spin_vel = 0.0 if kind == 'icicle' else random.uniform(3, 5) * random.choice([-1, 1])
        self._angle = 0.0
        self._surface_y = self._find_surface(x)
        game_world.add(self)

    def _dir_for(self, target_x):
        if self._knock_dir == 1:
            return 1.0
        if self._knock_dir == -1:
            return -1.0
        return 1.0 if target_x < 960 else -1.0

    def _find_surface(self, x):
        best = None
        for tile in game_world.get_tiles():
            if x + sprite.BOSS_RAIN_HIT_R <= tile.left_x:
                continue
            if x - sprite.BOSS_RAIN_HIT_R >= tile.right_x:
                continue
            if best is None or tile.surface_y > best:
                best = tile.surface_y
        return best

    def update(self, frame_time):
        if self._warn > 0:
            self._warn -= frame_time
            return
        self._angle += self._spin_vel * frame_time
        self.y -= sprite.BOSS_RAIN_SPEED * frame_time
        for p in game_world.get_players():
            if math.hypot(p.x - self.x, p.y - self.y) < sprite.BOSS_RAIN_HIT_R:
                d = self._dir_for(p.x)
                p.receive_blast(d * sprite.BOSS_RAIN_KNOCK[0], sprite.BOSS_RAIN_KNOCK[1])
                camera.shake(8, 0.15, 0, 1)
                fx.trigger_debris(self.x, self.y)
                game_world.remove(self)
                return
        for e in game_world.get_enemies():
            if getattr(e, 'IS_BOSS', False):
                continue
            if math.hypot(e.x - self.x, e.y - self.y) < sprite.BOSS_RAIN_HIT_R:
                d = self._dir_for(e.x)
                e.receive_blast(d * sprite.BOSS_RAIN_KNOCK[0], sprite.BOSS_RAIN_KNOCK[1])
                camera.shake(8, 0.15, 0, 1)
                fx.trigger_debris(self.x, self.y)
                game_world.remove(self)
                return
        for b in game_world.get_barrels():
            if math.hypot(b.x - self.x, b.y - self.y) < sprite.BOSS_RAIN_HIT_R:
                b.receive_blast(0, 0)
                camera.shake(8, 0.15, 0, 1)
                fx.trigger_debris(self.x, self.y)
                game_world.remove(self)
                return
        if self._surface_y is not None and self.y <= self._surface_y:
            self.y = self._surface_y
            fx.trigger_dust_puff(self.x, self._surface_y, 40)
            camera.shake(6, 0.15, 0, 1)
            sound.play('bone_collapse')
            game_world.remove(self)
            return
        if self.y < -100:
            game_world.remove(self)

    def draw(self):
        if self._surface_y is not None:
            if self._warn > 0:
                progress = 1.0 - self._warn / sprite.BOSS_RAIN_WARN
            else:
                progress = 1.0
            w = int(170 * (0.4 + 0.6 * progress))
            h = max(1, w // 3)
            alpha = int(110 + 130 * progress)
            img = sprite.load('assets/shadow.png')
            pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
            img.draw(int(self.x + camera.ox),
                     int(self._surface_y + camera.oy + 10), w, h)
            pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
        if self._warn <= 0:
            path = 'assets/icicle.png' if self._kind == 'icicle' else 'assets/rock.png'
            img = sprite.load(path)
            pico2d.SDL_SetTextureColorMod(img.texture, *sprite.mul_tint(None))
            img.clip_composite_draw(0, 0, img.w, img.h, self._angle, '',
                                    int(self.x + camera.ox),
                                    int(self.y + camera.oy),
                                    img.w, img.h)
            pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)


class RockRain:
    def __init__(self, count, target_x):
        self._count = count
        self._spawned = 0
        self._target_x = float(target_x)
        self._timer = 0.0
        game_world.add(self)

    def update(self, frame_time):
        self._timer += frame_time
        while (self._spawned < self._count and
               self._timer >= self._spawned * sprite.BOSS_RAIN_INTERVAL):
            if self._spawned == 0:
                x = self._target_x
            else:
                offset = random.uniform(160, 520) * random.choice([-1, 1])
                x = max(60.0, min(1860.0, self._target_x + offset))
            FallingRock(x)
            self._spawned += 1
        if self._spawned >= self._count:
            game_world.remove(self)

    def draw(self):
        pass
