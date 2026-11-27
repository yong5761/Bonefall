import pico2d
import sprite
import camera
import sound
from tile import Tile, TILE_SHEET, TILE_SRC, _group_on

_EXPAND_SPEED = 5.0   # _shown 단위/초 (0.2초에 완전히 펴지고 접힘)


class Bridge(Tile):
    def __init__(self, left_x, surface_y, w, group):
        sz = int(TILE_SRC * sprite.DRAW_SCALE)
        self.tile_index      = 4
        self.is_weak         = False
        self.is_ice          = False
        self._breaking       = False
        self._break_elapsed  = 0.0
        self._prev_step      = 0
        self.w               = int(w)
        self.group           = int(group)
        self.left_x          = float(left_x)
        self.surface_y       = float(surface_y)
        self.right_x         = float(left_x) + self.w * sz
        self.cx              = float(left_x) + self.w * sz / 2.0
        self.cy              = self.surface_y - sz / 2.0
        self.active          = _group_on(self.group)
        self._shown          = 1.0 if self.active else 0.0
        self._prev_group     = self.active

    def update(self, frame_time):
        curr = _group_on(self.group)
        if curr != self._prev_group:
            self.active      = curr
            self._prev_group = curr
            sound.play('lever_pull')
            camera.shake(4, 0.12, 0, 1)
        target = 1.0 if self.active else 0.0
        if self._shown < target:
            self._shown = min(self._shown + _EXPAND_SPEED * frame_time, target)
        elif self._shown > target:
            self._shown = max(self._shown - _EXPAND_SPEED * frame_time, target)

    def draw(self):
        if self._shown <= 0.0:
            return
        sz      = int(TILE_SRC * sprite.DRAW_SCALE)
        alpha   = max(0, min(255, int(self._shown * 255)))
        y_drop  = (1.0 - self._shown) * 40   # 접힐수록 아래로
        tint    = sprite.tile_tint()
        img     = sprite.load(TILE_SHEET)
        if tint is not None:
            pico2d.SDL_SetTextureColorMod(img.texture, tint[0], tint[1], tint[2])
        pico2d.SDL_SetTextureAlphaMod(img.texture, alpha)
        for i in range(self.w):
            if self.w == 1:
                frame_idx = 4
            elif i == 0:
                frame_idx = 4   # 왼쪽 끝
            elif i == self.w - 1:
                frame_idx = 6   # 오른쪽 끝
            else:
                frame_idx = 5   # 가운데
            tile_cx = self.left_x + (i + 0.5) * sz
            img.clip_composite_draw(
                frame_idx * TILE_SRC, 0, TILE_SRC, TILE_SRC,
                0, '',
                int(tile_cx + camera.ox),
                int(self.cy + camera.oy - y_drop),
                sz, sz)
        if tint is not None:
            pico2d.SDL_SetTextureColorMod(img.texture, 255, 255, 255)
        pico2d.SDL_SetTextureAlphaMod(img.texture, 255)
