import os
import pico2d
import save_data

_DIR = 'assets/bgm'
_EXTS = ('.ogg', '.mp3', '.wav')
_FADE_MS = 600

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
_pending_loop = None


def _path(name):
    for ext in _EXTS:
        p = os.path.join(_DIR, name + ext)
        if os.path.exists(p):
            return p
    return None


def _load(key):
    m = _cache.get(key)
    if m is None:
        p = _path(key)
        if p is None:
            return None
        m = pico2d.load_music(p)
        if m is None:
            return None
        _cache[key] = m
    return m


def for_stage(bg_name, has_boss):
    if has_boss:
        return 'boss_wraith' if 'wraith' in bg_name else 'boss_raptor'
    return _BY_BG.get(bg_name, 'mine')


def play(name):
    global _current, _pending_loop
    if _path(name) is None:
        name = _ALIAS.get(name, name)
    if name == _current:
        return
    _pending_loop = None
    _current = name
    loop = _load(name)
    if loop is None:
        pico2d.Mix_HaltMusic()
        return
    apply_volume()
    intro = _load(name + '_intro')
    if intro is not None:
        pico2d.Mix_FadeInMusic(intro.music, 1, _FADE_MS)
        _pending_loop = name
    else:
        pico2d.Mix_FadeInMusic(loop.music, -1, _FADE_MS)


def apply_volume():
    pico2d.Mix_VolumeMusic(int(128 * save_data.get_setting('bgm') / 10))


def update():
    global _pending_loop
    if _pending_loop is None:
        return
    if pico2d.Mix_PlayingMusic():
        return
    m = _cache.get(_pending_loop)
    _pending_loop = None
    if m is not None:
        m.repeat_play()


def stop():
    global _current, _pending_loop
    _pending_loop = None
    _current = None
    pico2d.Mix_HaltMusic()
