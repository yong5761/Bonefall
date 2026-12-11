import pico2d
import game_framework
import camera
import save_data
import game_world
import stage
import sprite
import bomb
import background
import scenery
import fx
import blast_fx
import ambient_fx
import wall_lights
import hud
import sound
import lever
import tile
import cinematic
import transition
import feedback
import clear_banner
import boss_bar
import bgm
from player import Player

start_stage = 0

_player = None
_stage_idx = 0
_prev_ticks = 0
_keys = None
_intro_elapsed = 99.0
_INTRO_TIME = 1.6
_attempt = 1
_prev_load_idx = -1
_enemies_were_cleared = False
_had_non_boss_enemies = False
_stage_time = 0.0
_total_time = 0.0
carry_time = False


def _load_stage(idx):
    global _stage_idx, _intro_elapsed, _attempt, _prev_load_idx
    global _enemies_were_cleared, _had_non_boss_enemies, _stage_time
    _stage_time = 0.0
    feedback.reset()
    clear_banner.clear()
    bomb.reset_thrown()
    _attempt = _attempt + 1 if idx == _prev_load_idx else 1
    _prev_load_idx = idx
    _stage_idx = idx
    cinematic.clear()
    camera.clear_slowmo()
    _enemies_were_cleared = False
    hud.on_load_stage()
    background.set_stage(idx)
    sprite.set_ambient(sprite.AMBIENT_BY_BG.get(stage.get_bg_name(idx), (255, 255, 255)))
    ambient_fx.set_scene(stage.get_bg_name(idx))
    wall_lights.set_scene(stage.get_bg_name(idx))
    sprite.set_tile_tint(sprite.TILE_TINT_BY_BG.get(stage.get_bg_name(idx)))
    bomb.remove_active()
    game_world.clear()
    for t in stage.build_stage(idx):
        game_world.add(t)
    for mt in stage.build_moving(idx):
        game_world.add(mt)
    for c in stage.build_circles(idx):
        game_world.add(c)
    for sw in stage.build_switches(idx):
        game_world.add(sw)
    for br in stage.build_bridges(idx):
        game_world.add(br)
    for cn in stage.build_cannons(idx):
        game_world.add(cn)
    for pd in stage.build_pads(idx):
        game_world.add(pd)
    for ba in stage.build_barrels(idx):
        game_world.add(ba)
    for dr in stage.build_droppers(idx):
        game_world.add(dr)
    tile.set_conveyor_group(stage.get_conveyor_group(idx))
    for pi in stage.build_pipes(idx):
        game_world.add(pi)
    game_world.set_player(_player)
    for e in stage.build_enemies(idx):
        game_world.add(e)
    _had_non_boss_enemies = any(
        not getattr(e, 'IS_BOSS', False)
        for e in game_world.get_enemies()
    )
    lv = stage.build_lever(idx)
    if lv is not None:
        game_world.add(lv)
    sx, sy = stage.get_player_start(idx)
    _player.x = float(sx)
    _player.y = float(sy)
    _player.start_x = float(sx)
    _player.start_y = float(sy)
    _player.vx = 0.0
    _player.vy = 0.0
    _player.state = 0
    _player.frame = 0.0
    _player._control_vx = 0.0
    _player.died = False
    boss_bar.set_title(stage.get_boss_title(idx))
    bgm.play(bgm.for_stage(stage.get_bg_name(idx), stage.has_boss(idx)))
    if stage.has_boss(idx):
        cinematic.start_letterbox(2.2, stage.get_boss_title(idx))
        camera.shake(18, 0.6, 0, 1)
    _intro_elapsed = 0.0
    fx.clear_particles()
    blast_fx.clear()


def init():
    global _player, _prev_ticks, _keys, _total_time
    _total_time = save_data.load_play_time() if carry_time else 0.0
    hud.init()
    _keys = set()
    _prev_ticks = pico2d.SDL_GetTicks()
    sx, sy = stage.get_player_start(start_stage)
    _player = Player(sx, sy)
    _load_stage(start_stage)


def finish():
    global _player, _prev_load_idx
    bomb.remove_active()
    game_world.clear()
    sprite.set_ambient((255, 255, 255))
    sprite.set_tile_tint(None)
    hud.finish()
    ambient_fx.clear()
    wall_lights.clear()
    _player = None
    _prev_load_idx = -1


def update():
    global _prev_ticks, _intro_elapsed, _enemies_were_cleared, _stage_time, _total_time
    ticks = pico2d.SDL_GetTicks()
    raw_time = (ticks - _prev_ticks) / 1000.0
    frame_time = min(raw_time, 0.05)
    clock_time = min(raw_time, 0.25)
    bgm.update()
    _prev_ticks = ticks

    if _intro_elapsed < _INTRO_TIME:
        _intro_elapsed += frame_time

    if transition.update(frame_time):
        save_data.save(_stage_idx + 1)
        if carry_time:
            save_data.save_play_time(_total_time)
        if _stage_idx + 1 >= stage.STAGE_COUNT:
            import ending_mode
            ending_mode.total_time = _total_time
            game_framework.change_mode(ending_mode)
            return
        _load_stage(_stage_idx + 1)
        return

    if transition.frozen():
        return

    camera.update(frame_time)
    fx.update(frame_time)
    blast_fx.update(frame_time)
    ambient_fx.update(frame_time)
    wall_lights.update(frame_time)
    hud.update(frame_time)
    cinematic.update(frame_time)
    feedback.update(frame_time)
    boss_bar.update(frame_time)
    clear_banner.update(frame_time)

    if cinematic.is_active() or clear_banner.is_active():
        _keys.clear()
    if not transition.active() and not clear_banner.is_active():
        _stage_time += clock_time
        _total_time += clock_time
    if clear_banner.done() and not transition.active():
        transition.begin()

    if camera.is_hitstop():
        return

    eff_ft = frame_time * camera.get_slowmo_scale()
    _player.update(eff_ft, _keys)
    game_world.update(eff_ft)
    tile.update_conveyors(eff_ft)

    if _player.died and not clear_banner.is_active():
        _load_stage(_stage_idx)
    elif not transition.active() and not clear_banner.is_active():
        levers = game_world.get_levers()
        enemies = game_world.get_enemies()
        enemies_cleared = not enemies
        all_doomed = bool(enemies) and all(
            getattr(e, '_below_threshold', False) for e in enemies)
        if (all_doomed and not _enemies_were_cleared
                and _had_non_boss_enemies and not stage.has_boss(_stage_idx)):
            camera.slowmo(0.7, 0.3)
            sound.play('bone_collapse')
            _enemies_were_cleared = True
        if levers:
            stage_done = enemies_cleared and any(lv.state == lever.PULLED for lv in levers)
        else:
            stage_done = enemies_cleared
        if stage_done:
            _start_clear_banner()


def _start_clear_banner():
    m, s = int(_stage_time) // 60, int(_stage_time) % 60
    lines = [('시간', f'{m}:{s:02d}'), ('던진 폭탄', f'{bomb.thrown_count()}개')]
    if stage.has_boss(_stage_idx):
        title = 'assets/txt_victory.png'
    else:
        title = 'assets/txt_clear.png'
        lines.append(('떨어뜨린 적', f'{feedback.fall_count()}'))
    sound.play('stage_clear')
    camera.shake(10, 0.3, 0, 1)
    clear_banner.start(title, lines)


def render():
    if transition.active():
        transition.capture_begin()
    background.draw()
    ambient_fx.draw()
    wall_lights.draw()
    game_world.draw_tiles()
    game_world.draw_levers()
    game_world.draw_switches()
    game_world.draw_cannons()
    game_world.draw_pads()
    game_world.draw_barrels()
    game_world.draw_pipes()
    fx.draw_all_shadows()
    game_world.draw_enemies()
    game_world.draw_bombs()
    game_world.draw_shots()
    game_world.draw_falling_rocks()
    game_world.draw_shockwaves()
    fx.draw_bomb_fuse_lights()
    fx.draw_landing_dust()
    fx.draw_afterimages()
    _player.draw()
    blast_fx.draw_back()
    game_world.draw_explosions()
    blast_fx.draw_front()
    fx.draw_debris()
    fx.draw_falling_tiles()
    fx.draw_wood_chips()
    fx.draw_explosion_lights()
    fx.draw_lever_lights()
    fx.draw_switch_lights()
    fx.draw_rail_lights()
    fx.draw_vignette()
    fx.draw_slowmo_vignette()
    scenery.draw_fore()
    fx.draw_flash()
    hud.draw(_stage_idx, _intro_elapsed, _attempt)
    boss_bar.draw()
    feedback.draw()
    clear_banner.draw()
    cinematic.draw()
    if transition.active():
        transition.capture_end()
        transition.present()
    pico2d.update_canvas()


def handle_events():
    import menu_mode
    events = pico2d.get_events()
    if transition.active():
        for event in events:
            if event.type == pico2d.SDL_QUIT:
                game_framework.quit()
                return
            if event.type == pico2d.SDL_KEYUP:
                _keys.discard(event.key)
        return
    for event in events:
        if event.type == pico2d.SDL_QUIT:
            game_framework.quit()
            return
        elif event.type == pico2d.SDL_KEYDOWN:
            _keys.add(event.key)
            if event.key == pico2d.SDLK_ESCAPE:
                transition.reset()
                game_framework.change_mode(menu_mode)
                return
            elif event.key == pico2d.SDLK_r and not clear_banner.is_active():
                transition.reset()
                _load_stage(_stage_idx)
                return
            elif event.key == pico2d.SDLK_f:
                camera.shake(14, 0.35, 1.0, 0.0)
            elif pico2d.SDLK_1 <= event.key <= pico2d.SDLK_9:
                idx = event.key - pico2d.SDLK_1
                if idx < stage.STAGE_COUNT:
                    transition.reset()
                    _load_stage(idx)
            elif event.key == pico2d.SDLK_PAGEUP:
                if _stage_idx > 0:
                    transition.reset()
                    _load_stage(_stage_idx - 1)
            elif event.key == pico2d.SDLK_PAGEDOWN:
                if _stage_idx + 1 < stage.STAGE_COUNT:
                    transition.reset()
                    _load_stage(_stage_idx + 1)
            elif event.key in (pico2d.SDLK_LSHIFT, pico2d.SDLK_RSHIFT):
                bomb.toggle_type()
                sound.play('ui_move')
            if not cinematic.is_active() and not clear_banner.is_active():
                _player.handle_event(event)
        elif event.type == pico2d.SDL_KEYUP:
            _keys.discard(event.key)


def pause():
    pass


def resume():
    pass
