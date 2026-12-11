import json

_SAVE_PATH = 'save.json'
_DEFAULTS = {'bgm': 6, 'sfx': 4}
_cleared = 0
_play_time = 0.0
_settings = dict(_DEFAULTS)


def _read():
    global _cleared, _play_time
    try:
        with open(_SAVE_PATH, 'r') as f:
            data = json.load(f)
    except Exception:
        data = {}
    _cleared = data.get('cleared', 0)
    t = data.get('play_time', 0.0)
    _play_time = float(t) if isinstance(t, (int, float)) else 0.0
    for k, v in data.get('settings', {}).items():
        if k in _DEFAULTS and isinstance(v, int):
            _settings[k] = max(0, min(10, v))


def _write():
    try:
        with open(_SAVE_PATH, 'w') as f:
            json.dump({'cleared': _cleared, 'play_time': _play_time,
                       'settings': _settings}, f)
    except Exception:
        pass


_read()


def load():
    return _cleared


def save(cleared):
    global _cleared
    if cleared <= _cleared:
        return
    _cleared = cleared
    _write()


def load_play_time():
    return _play_time


def save_play_time(t):
    global _play_time
    _play_time = max(0.0, float(t))
    _write()


def get_setting(key):
    return _settings.get(key, _DEFAULTS.get(key, 10))


def set_setting(key, value):
    _settings[key] = max(0, min(10, int(value)))
    _write()
