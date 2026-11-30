import sprite
import camera
import game_world

RADIUS = sprite.BLAST_RADIUS_SRC * sprite.DRAW_SCALE
ANIM_DURATION = 0.3
FRAME_COUNT = 11


class Explosion:
    def __init__(self, x, y, blast_type):
        self.x = float(x)
        self.y = float(y)
        self.blast_type = blast_type
        self.elapsed = 0.0
        sdx = 960.0 - x
        sdy = 540.0 - y
        dist = (sdx * sdx + sdy * sdy) ** 0.5
        if dist < 1.0:
            sdx, sdy = 0.0, 1.0
        else:
            sdx /= dist
            sdy /= dist
        camera.shake(14, 0.35, sdx, sdy)
        camera.hitstop(sprite.HITSTOP_TIME)
        import fx
        fx.trigger_flash()
        fx.trigger_debris(self.x, self.y)
        self._apply_knockback()
        import blast_fx
        blast_fx.spawn(self.x, self.y, self.blast_type)

    def _apply_knockback(self):
        targets = (game_world.get_players() + game_world.get_enemies()
                   + game_world.get_levers() + game_world.get_switches()
                   + game_world.get_barrels())
        for t in targets:
            dx = t.x - self.x
            dy = t.y - self.y
            dist = (dx * dx + dy * dy) ** 0.5
            reach = RADIUS + getattr(t, 'BLAST_REACH_BONUS', 0.0)
            if dist > reach:
                continue
            if dist < 1.0:
                nx, ny = 0.0, 1.0
            else:
                nx, ny = dx / dist, dy / dist
            if self.blast_type == 1:
                nx, ny = -nx, -ny
            speed = sprite.BLAST_SPEED_SRC * sprite.DRAW_SCALE
            if self.blast_type == 2:
                speed *= sprite.ICE_BLAST_MULT
            from frost_wraith import FrostWraith
            if isinstance(t, FrostWraith):
                t.receive_blast(nx * speed, ny * speed, self.blast_type)
            else:
                t.receive_blast(nx * speed, ny * speed)
            if self.blast_type == 2 and hasattr(t, 'freeze'):
                t.freeze(nx * speed)

    def update(self, frame_time):
        self.elapsed += frame_time
        if self.elapsed >= ANIM_DURATION:
            game_world.remove(self)

    def draw(self):
        frame = min(int(self.elapsed / ANIM_DURATION * FRAME_COUNT), FRAME_COUNT - 1)
        bottom_offset = 0 if self.blast_type == 1 else sprite.PLAYER_FRAME
        img = sprite.load('assets/explosion.png')
        out_size = int(sprite.PLAYER_FRAME * sprite.DRAW_SCALE * 1.7)
        img.clip_composite_draw(
            frame * sprite.PLAYER_FRAME, bottom_offset,
            sprite.PLAYER_FRAME, sprite.PLAYER_FRAME,
            0, '',
            self.x + camera.ox, self.y + camera.oy,
            out_size, out_size
        )
