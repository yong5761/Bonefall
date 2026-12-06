import pico2d

_cache = {}
_VOLUME = {
    'jump': 40,
    'land': 48,
    'throw': 40,
    'explosion_push': 80,
    'explosion_pull': 80,
    'bone_collapse': 56,
    'stage_clear': 72,
    'ui_move': 40,
    'ui_select': 56,
}


_MIN_GAP = {
    'land': 0.12,
    'bone_collapse': 0.05,
}
_last = {}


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
        wav.set_volume(_VOLUME.get(name, 56))
        _cache[name] = wav
    wav.play()


def clear():
    _cache.clear()
