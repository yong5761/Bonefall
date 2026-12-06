import pico2d

DRAW_SCALE = 2.0
FOOT_MARGIN = 8
WALK_FPS = 28
IDLE_FPS = 24
BLAST_SPEED_SRC = 600
BLAST_DECAY = 0.4
BLAST_AIR_LIMIT = 3.0
BLAST_AIR_DECAY_RATIO = 0.55
MOVING_SPEED = 120.0
CONVEYOR_SPEED = 220.0
HITSTOP_TIME = 0.05
BLAST_RADIUS_SRC = 160
FOOT_HALF_W_SRC = 8
BODY_HALF_W_SRC = 24
THROW_SPEED_SRC = 240
THROW_VY_SRC = 250
PLANT_FPS = 33
PLAYER_FRAME = 100
PLAYER_SRC = 200
AIR_CONTROL_RATIO = 0.5
COLLAPSED_DECAY_MULT = 2.0
WEAK_BREAK_TIME = 1.2
BG_SCALE = 1.03
FLASH_TIME = 0.08
FLASH_ALPHA = 200

ICE_TILE_FRICTION = 0.25
ICE_PLAYER_ACCEL = 1600.0
ICE_PLAYER_DECEL = 320.0
ICE_SLIDE_MULT = 3.0

FREEZE_TIME = 2.5
PLAYER_FREEZE_TIME = 0.8
ICE_BLAST_MULT = 0.35
ICE_DECAY_MULT = 6.0
FROZEN_TINT = (120, 190, 235)

HEAVY_SCALE = 1.3
HEAVY_WALK_RATIO = 0.55
HEAVY_BLAST_MULT = 0.45
HEAVY_STAGGER_TIME = 1.4
HEAVY_TINT = (168, 158, 146)

TURRET_FIRE_PERIOD = 2.2
TURRET_TELEGRAPH = 0.4
TURRET_AIM_LIMIT = 35.0

SHOT_SPEED = 520.0
SHOT_LIFE = 2.0
SHOT_BLAST_SRC = 420
SHOT_HALF = 8

BOSS_DRAW_SCALE_MULT = 1.5
BOSS_FOOT_HALF_W = 60
BOSS_BODY_HALF_W = 230
BOSS_LIVES = 3
BOSS_WALK_RATIO = 0.7
BOSS_BLAST_MULT = 0.15
BOSS_ROLL_DECAY = 1.2
BOSS_GUARD_HITS = 3
BOSS_GUARD_RESET = 7.0
BOSS_GROGGY_TIME = (4.5, 4.0, 3.5)
BOSS_COOLDOWN = (1.6, 1.1, 0.75)
BOSS_RESPAWN_DELAY = 1.5
BOSS_DROP_XS = (1200.0, 720.0)

BOSS_RAIN_TELL     = 0.5
BOSS_RAIN_COUNT    = (4, 5, 6)
BOSS_RAIN_INTERVAL = 0.22
BOSS_RAIN_WARN     = 0.7
BOSS_RAIN_SPEED    = 1600.0
BOSS_RAIN_KNOCK    = (900.0, 550.0)
BOSS_RAIN_HIT_R    = 70.0
BOSS_LEAP_TELL     = 0.45
BOSS_LEAP_VY       = 1300.0
BOSS_RAGE_TIME     = 0.8

BOSS_CHARGE_TELL = 0.6
BOSS_CHARGE_SPEED = 900.0
BOSS_CHARGE_MAX = 1.2
BOSS_CHARGE_KNOCK = (1000.0, 350.0)

BOSS_SLAM_TELL = 0.5
BOSS_SLAM_JUMP_VY = 1100.0
BOSS_WAVE_SPEED = 700.0
BOSS_WAVE_LIFE = 1.4
BOSS_WAVE_KNOCK = (700.0, 900.0)

BOSS_BONE_TELL = 0.4
BOSS_BONE_SPEED = 820.0
BOSS_BONE_GRAVITY = 1400.0

TRIP_TIME = 0.6
CONTACT_COOLDOWN = 0.8
SPAWN_CONTACT_GRACE = 1.5
HAZARD_GRACE = 1.2
BAT_SWOOP_RANGE_X = 140.0
BAT_SWOOP_SPEED = 620.0
BAT_SWOOP_RETURN = 260.0

SHEETS = {
    'player_idle':      ('assets/player_idle.png',      16),
    'player_walk':      ('assets/player_walk.png',      16),
    'player_jump':      ('assets/player_jump.png',      21),
    'player_plant':     ('assets/player_plant.png',     13),
    'player_blast':     ('assets/player_blast.png',     21),
    'enemy_walk':       ('assets/enemy_walk.png',       16),
    'enemy_collapse':   ('assets/enemy_collapse.png',   21),
    'enemy_fall':       ('assets/enemy_fall.png',       9),
    'gunner_walk':      ('assets/gunner_walk.png',      16),
    'gunner_collapse':  ('assets/gunner_collapse.png',  21),
    'gunner_fall':      ('assets/gunner_fall.png',      9),
    'bombs':            ('assets/bombs.png',            6),
    'bomb_push_fuse':   ('assets/bomb_push_fuse.png',   13),
    'bomb_pull_fuse':   ('assets/bomb_pull_fuse.png',   13),
    'bomb_ice_fuse':    ('assets/bomb_ice_fuse.png',    13),
    'tiles':            ('assets/tiles.png',            20),
    'lever':            ('assets/lever.png',            48),
    'switch':           ('assets/switch.png',           48),
    'jumppad':          ('assets/jumppad.png',          64),
    'pipe_mouth':       ('assets/pipe_mouth.png',       64),
    'shot':              ('assets/shot.png',              1),
    'heavy_walk':        ('assets/heavy_walk.png',       16),
    'heavy_collapse':    ('assets/heavy_collapse.png',   21),
    'heavy_fall':        ('assets/heavy_fall.png',        9),
    'bat_fly':           ('assets/bat_fly.png',          12),
    'bat_collapse':      ('assets/bat_collapse.png',     21),
    'bat_fall':          ('assets/bat_fall.png',          9),
    'cart_walk':         ('assets/cart_walk.png',        16),
    'cart_collapse':     ('assets/cart_collapse.png',    21),
    'cart_fall':         ('assets/cart_fall.png',         9),
}

AMBIENT_BY_BG = {
    'background_mine.png':        (232, 212, 190),
    'background_mine_deep.png':   (232, 212, 190),
    'background_loop.png':        (205, 214, 232),
    'background_loop_deep.png':   (205, 214, 232),
    'background_ice.png':         (196, 214, 242),
    'background_ice_deep.png':    (196, 214, 242),
    'background_engine.png':      (238, 206, 184),
    'background_engine_deep.png': (238, 206, 184),
    'background_boss.png':        (240, 200, 176),
}
TILE_TINT_BY_BG = {
    'background_loop.png':      (214, 220, 234),
    'background_loop_deep.png': (214, 220, 234),
    'background_ice.png':       (208, 222, 240),
    'background_ice_deep.png':  (208, 222, 240),
}
_ambient = (255, 255, 255)
_tile_tint = None


def set_ambient(rgb):
    global _ambient
    _ambient = rgb


def set_tile_tint(rgb):
    global _tile_tint
    _tile_tint = rgb


def tile_tint():
    return _tile_tint


def mul_tint(tint):
    if tint is None:
        return _ambient
    return (_ambient[0] * tint[0] // 255,
            _ambient[1] * tint[1] // 255,
            _ambient[2] * tint[2] // 255)


_cache = {}


def load(path):
    if path not in _cache:
        _cache[path] = pico2d.load_image(path)
    return _cache[path]


def draw_frame(path, frame, frame_w, frame_h, x, y, flip=False, tint=None, ambient=True, scale=None):
    img = load(path)
    left = int(frame * frame_w)
    s = DRAW_SCALE if scale is None else scale
    out_w = int(frame_w * s)
    out_h = int(frame_h * s)
    effective_tint = mul_tint(tint) if ambient else tint
    if effective_tint is not None:
        pico2d.SDL_SetTextureColorMod(img.texture, effective_tint[0], effective_tint[1], effective_tint[2])
    img.clip_composite_draw(left, 0, frame_w, frame_h, 0, 'h' if flip else '', x, y, out_w, out_h)
    if effective_tint is not None:
        pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
