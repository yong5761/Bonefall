import os
import pico2d

_DIR = 'assets/bgm'
_EXTS = ('.ogg', '.mp3', '.wav')
_VOLUME = 48

_BY_BG = {
    'background_mine.png': 'mine',
    'background_mine_deep.png': 'mine',
    'background_loop.png': 'mine',
    'background_loop_deep.png': 'mine',
    'background_ice.png': 'ice',
    'background_ice_deep.png': 'ice',
    'background_engine.png': 'engine',
    'background_engine_deep.png': 'engine',
}

_ALIAS = {
    'title': 'mine',
}

_cache = {}
_current = None


def _path(name):
    for ext in _EXTS:
        p = os.path.join(_DIR, name + ext)
        if os.path.exists(p):
            return p
    return None


def for_stage(bg_name, has_boss):
    if has_boss:
        return 'boss_wraith' if 'wraith' in bg_name else 'boss_raptor'
    return _BY_BG.get(bg_name, 'mine')


def play(name):
    global _current
    if _path(name) is None:
        name = _ALIAS.get(name, name)
    if name == _current:
        return
    stop()
    p = _path(name)
    if p is None:
        _current = name
        return
    m = _cache.get(name)
    if m is None:
        m = pico2d.load_music(p)
        m.set_volume(_VOLUME)
        _cache[name] = m
    m.repeat_play()
    _current = name


def stop():
    global _current
    if _current is not None:
        m = _cache.get(_current)
        if m is not None:
            m.stop()
    _current = None
