_objects = []
_player = None


def add(obj):
    _objects.append(obj)


def remove(obj):
    if obj in _objects:
        _objects.remove(obj)


def set_player(p):
    global _player
    _player = p


def get_players():
    return [_player] if _player is not None else []


def update(frame_time):
    for obj in list(_objects):
        obj.update(frame_time)


def draw():
    for obj in _objects:
        obj.draw()


def clear():
    _objects.clear()


def get_tiles():
    from tile import Tile
    return [obj for obj in _objects
            if isinstance(obj, Tile) and getattr(obj, 'active', True)]


def get_enemies():
    from enemy import Enemy
    from frost_wraith import FrostWraith
    return [obj for obj in _objects if isinstance(obj, (Enemy, FrostWraith))]


def get_bombs():
    from bomb import Bomb
    return [obj for obj in _objects if isinstance(obj, Bomb)]


def get_explosions():
    from explosion import Explosion
    return [obj for obj in _objects if isinstance(obj, Explosion)]


def draw_tiles():
    from tile import Tile
    for obj in _objects:
        if isinstance(obj, Tile):
            obj.draw()


def draw_enemies():
    from enemy import Enemy
    from frost_wraith import FrostWraith
    for obj in _objects:
        if isinstance(obj, (Enemy, FrostWraith)):
            obj.draw()


def draw_bombs():
    from bomb import Bomb
    for obj in _objects:
        if isinstance(obj, Bomb):
            obj.draw()


def get_levers():
    from lever import Lever
    return [obj for obj in _objects if isinstance(obj, Lever)]


def draw_levers():
    from lever import Lever
    for obj in _objects:
        if isinstance(obj, Lever):
            obj.draw()


def draw_explosions():
    from explosion import Explosion
    for obj in _objects:
        if isinstance(obj, Explosion):
            obj.draw()


def get_switches():
    from switch import Switch
    return [obj for obj in _objects if isinstance(obj, Switch)]


def draw_switches():
    from switch import Switch
    for obj in _objects:
        if isinstance(obj, Switch):
            obj.draw()


def get_cannons():
    from cannon import Cannon
    return [obj for obj in _objects if isinstance(obj, Cannon)]


def draw_cannons():
    from cannon import Cannon
    for obj in _objects:
        if isinstance(obj, Cannon):
            obj.draw()


def get_pads():
    from pad import Pad
    return [obj for obj in _objects if isinstance(obj, Pad)]


def draw_pads():
    from pad import Pad
    for obj in _objects:
        if isinstance(obj, Pad):
            obj.draw()


def get_pipes():
    from pipe import Pipe
    return [obj for obj in _objects if isinstance(obj, Pipe)]


def draw_pipes():
    from pipe import Pipe
    for obj in _objects:
        if isinstance(obj, Pipe):
            obj.draw()


def get_shots():
    from shot import Shot
    return [obj for obj in _objects if isinstance(obj, Shot)]


def draw_shots():
    from shot import Shot
    for obj in _objects:
        if isinstance(obj, Shot):
            obj.draw()


def draw_shockwaves():
    from boss import Shockwave
    for obj in _objects:
        if isinstance(obj, Shockwave):
            obj.draw()


def get_barrels():
    from barrel import Barrel
    return [obj for obj in _objects if isinstance(obj, Barrel)]


def draw_barrels():
    from barrel import Barrel
    for obj in _objects:
        if isinstance(obj, Barrel):
            obj.draw()


def get_falling_rocks():
    from boss_hazards import FallingRock
    return [obj for obj in _objects if isinstance(obj, FallingRock)]


def draw_falling_rocks():
    from boss_hazards import FallingRock
    for obj in _objects:
        if isinstance(obj, FallingRock):
            obj.draw()


def get_droppers():
    from rock_dropper import RockDropper
    return [obj for obj in _objects if isinstance(obj, RockDropper)]


def draw_droppers():
    from rock_dropper import RockDropper
    for obj in _objects:
        if isinstance(obj, RockDropper):
            obj.draw()
