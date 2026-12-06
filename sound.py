import pico2d
import save_data

_cache = {}
_VOLUME = {
    'jump': 44,
    'land': 40,
    'throw': 36,
    'explosion_push': 96,
    'explosion_pull': 90,
    'bone_collapse': 70,
    'skull_pop': 72,
    'boss_hit': 110,
    'ice_freeze': 72,
    'ice_break': 64,
    'lever_pull': 64,
    'lever_ready': 56,
    'stage_clear': 80,
    'ui_move': 40,
    'ui_select': 56,
}


_MIN_GAP = {
    'land': 0.12,
    'bone_collapse': 0.05,
    'skull_pop': 0.05,
}
_last = {}


def _volume_of(name):
    return int(_VOLUME.get(name, 56) * save_data.get_setting('sfx') / 10)


def apply_volume():
    for name, wav in _cache.items():
        wav.set_volume(_volume_of(name))


def play(name):
    gap = _MIN_GAP.get(name)
    if gap is not None:
        now = pico2d.get_time()
        if now - _last.get(name, -99.0) < gap:
            return
        _last[name] = now
    wav = _cache.get(name)
    if wav is None:
        wav = pico2d.load_wav('assets/sfx/' + name + '.wav')
        wav.set_volume(_volume_of(name))
        _cache[name] = wav
    wav.play()


def clear():
    _cache.clear()
