import sprite
import fx
import game_world
from boss_hazards import FallingRock

_PUFF_INTERVAL = 0.12


class RockDropper:
    def __init__(self, x, period, delay, knock_dir):
        self.x = float(x)
        self._period = period
        self._knock_dir = int(knock_dir)
        self._timer = 0.0
        self._next_spawn = delay
        self._puff_t = 0.0

    def update(self, frame_time):
        self._timer += frame_time
        if self._timer >= self._next_spawn:
            FallingRock(self.x, self._knock_dir)
            self._next_spawn += self._period
            self._puff_t = 0.0
            return
        warn_start = self._next_spawn - sprite.BOSS_RAIN_WARN
        if self._timer >= warn_start:
            self._puff_t += frame_time
            if self._puff_t >= _PUFF_INTERVAL:
                self._puff_t -= _PUFF_INTERVAL
                fx.trigger_dust_puff(self.x, 1060, 18)

    def draw(self):
        pass
