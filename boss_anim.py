"""보스용 스프링 보간 헬퍼. 다른 보스도 재사용 가능."""


class Spring:
    """반암시적 오일러 스프링."""

    def __init__(self, value=0.0, stiffness=200.0, damping=12.0):
        self.value = float(value)
        self.vel   = 0.0
        self._k    = float(stiffness)
        self._d    = float(damping)

    def update(self, target, dt):
        self.vel   += (self._k * (target - self.value) - self._d * self.vel) * dt
        self.value += self.vel * dt
        return self.value

    def kick(self, dv):
        self.vel += float(dv)

    def snap(self, v):
        self.value = float(v)
        self.vel   = 0.0


# bid -> {'arm_ang': Spring, ...}
_springs: dict = {}
_new_set: set  = set()


def get(bid):
    if bid not in _springs:
        _springs[bid] = {
            'arm_ang':   Spring(-20.0, 260, 16),
            'body_ang':  Spring(  0.0, 120, 12),
            'body_sy':   Spring(  1.0, 300, 10),
            'body_sx':   Spring(  1.0, 300, 10),
            'bob_y':     Spring(  0.0, 150, 14),
            'rider_y':   Spring(  0.0,  90,  9),
            'rider_ang': Spring(  0.0,  70,  8),
        }
        _new_set.add(bid)
    return _springs[bid]


def is_new(bid):
    if bid in _new_set:
        _new_set.discard(bid)
        return True
    return False


def remove(bid):
    _springs.pop(bid, None)
    _new_set.discard(bid)
