import math
import os
import re
import subprocess
import sys
import time

import pygame
import pytest

from game.app import App
from game.config import ATTACK_RECOVERY_MS, ATTACK_WINDUP_MS, FPS, TILESIZE
from game.data import load_game_data
from game.paths import BASE_DIR, asset
from game.world.spawns import find_spawn
from game.world.tilemap import import_csv_layout

DATA = load_game_data()
WEAPONS = list(DATA.weapons)
FACING_KEYS = {
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
}
FRAME_MS = 1000 / FPS
FRAME_DT = int(FRAME_MS) / 1000
SWITCH_FRAMES = int(200 / FRAME_MS) + 2


def attack_ms(player, weapon: str) -> int:
    return player.stats.attack_ms + player.weapons[weapon].cooldown_ms


def run_frames(game, count: int) -> None:
    for _ in range(count):
        game.step()


def press(game, fake_keys, key: int) -> None:
    fake_keys.press(key)
    run_frames(game, 1)
    fake_keys.release(key)


def attack(game, fake_keys, facing: str):
    """Face `facing`, attack once and return the weapon sprite and how many frames it lived."""
    press(game, fake_keys, FACING_KEYS[facing])
    assert game.level.player.status == facing

    press(game, fake_keys, pygame.K_SPACE)
    frames = 0
    while game.level.current_attack is None and frames < 20:
        run_frames(game, 1)
        frames += 1
    weapon = game.level.current_attack
    assert weapon is not None
    lived = 0
    while game.level.current_attack is not None:
        run_frames(game, 1)
        lived += 1
        assert lived < 10 * FPS, "attack never ended"
    while game.level.player.attacking:
        run_frames(game, 1)
    return weapon, lived


def assert_lasted(frames: int, duration_ms: int) -> None:
    """The weapon lives about duration/frame frames, plus slack for tick truncation."""
    visible_ms = duration_ms - ATTACK_WINDUP_MS - ATTACK_RECOVERY_MS
    ticks = math.ceil(visible_ms / FRAME_MS)
    assert ticks - 2 <= frames <= ticks + 4


def test_smoke_scripted_input(game, fake_keys, capsys):
    player = game.level.player

    steps = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    for facing, key in FACING_KEYS.items():
        before = pygame.Vector2(player.pos)
        fake_keys.press(key)
        run_frames(game, 10)
        fake_keys.release(key)
        moved = pygame.Vector2(player.pos) - before
        assert player.status == facing
        assert moved.length() == pytest.approx(10 * player.speed * FRAME_DT, abs=1)
        assert moved.normalize() == pygame.Vector2(steps[facing])
    run_frames(game, 1)
    assert player.status == "right_idle"

    seen_weapons = []
    for _ in WEAPONS:
        seen_weapons.append(player.weapon)
        for facing in FACING_KEYS:
            weapon, frames = attack(game, fake_keys, facing)
            assert_lasted(frames, attack_ms(player, player.weapon))
            source = pygame.image.load(
                asset("assets", "graphics", "weapons", player.weapon, f"{facing}.png")
            )
            assert weapon.image.get_size() == source.get_size()
            assert not weapon.alive()
            assert player.status == facing
            run_frames(game, 1)
            assert player.status == f"{facing}_idle"
        press(game, fake_keys, pygame.K_q)
        run_frames(game, SWITCH_FRAMES)
    seen_weapons.append(player.weapon)
    assert seen_weapons == WEAPONS + [WEAPONS[0]]

    energy = player.energy
    press(game, fake_keys, pygame.K_LCTRL)
    assert player.attacking
    assert capsys.readouterr().out == ""
    assert player.energy == pytest.approx(energy - player.spells[player.spell].cost, abs=1)
    run_frames(game, math.ceil(player.attack_duration_ms / FRAME_MS) + 2)
    assert not player.attacking


def test_player_spawns_at_map_marker(game):
    layout = import_csv_layout(asset("assets", "maps", "overworld", "map_Entities.csv"))
    spawn_id = game.level.player.stats.spawn_id
    assert find_spawn(layout, spawn_id, TILESIZE) == (2112, 1344)
    assert game.level.player.rect.topleft == (2112, 1344)
    run_frames(game, 5)
    assert game.level.player.rect.topleft == (2112, 1344)


def test_attack_duration_follows_weapon_cooldown(game, fake_keys):
    player = game.level.player
    frames = {}
    for _ in WEAPONS:
        _, frames[player.weapon] = attack(game, fake_keys, "down")
        press(game, fake_keys, pygame.K_q)
        run_frames(game, SWITCH_FRAMES)
    assert frames["lance"] > frames["rapier"]
    assert frames["lance"] > frames["sword"] > frames["sai"] > frames["rapier"]
    for weapon, count in frames.items():
        assert_lasted(count, attack_ms(player, weapon))


def test_holding_space_attacks_once(game, fake_keys):
    fake_keys.press(pygame.K_SPACE)
    weapons = []
    for _ in range(6 * FPS):
        game.step()
        weapon = game.level.current_attack
        if weapon is not None and (not weapons or weapon is not weapons[-1]):
            weapons.append(weapon)
    fake_keys.release(pygame.K_SPACE)
    assert len(weapons) == 1


def test_holding_q_switches_weapon_once(game, fake_keys):
    player = game.level.player
    fake_keys.press(pygame.K_q)
    run_frames(game, 2 * FPS)
    fake_keys.release(pygame.K_q)
    assert player.weapon == WEAPONS[1]


def test_weapon_switch_has_cooldown(game, fake_keys):
    player = game.level.player
    press(game, fake_keys, pygame.K_q)
    assert player.weapon == WEAPONS[1]
    press(game, fake_keys, pygame.K_q)
    assert player.weapon == WEAPONS[1]
    run_frames(game, SWITCH_FRAMES)
    press(game, fake_keys, pygame.K_q)
    assert player.weapon == WEAPONS[2]


def test_level_updates_before_drawing(game, monkeypatch):
    calls = []
    group = game.level.visible
    monkeypatch.setattr(group, "update", lambda dt: calls.append("update"))
    monkeypatch.setattr(group, "custom_draw", lambda player, surface: calls.append("draw"))
    game.step()
    assert calls == ["update", "draw"]


def test_debug_overlay_off_by_default_and_toggles_with_f3(game):
    assert game.level.debug_visible is False
    run_frames(game, 1)
    clean = game.screen.subsurface((0, 0, 240, 60)).copy()

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    game.step()
    assert game.level.debug_visible is True
    with_debug = game.screen.subsurface((0, 0, 240, 60)).copy()
    assert pygame.image.tobytes(with_debug, "RGB") != pygame.image.tobytes(clean, "RGB")

    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_F3))
    game.step()
    assert game.level.debug_visible is True

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    game.step()
    assert game.level.debug_visible is False
    assert pygame.image.tobytes(game.screen.subsurface((0, 0, 240, 60)), "RGB") == (
        pygame.image.tobytes(clean, "RGB")
    )


def test_esc_opens_the_pause_menu(game):
    assert game.running is True
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    game.handle_events()
    assert game.running is True
    assert game.scenes.top.__class__.__name__ == "PauseScene"


def test_quit_event_stops_the_game(game):
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    game.handle_events()
    assert game.running is False


def test_attack_with_real_clock(display, fake_keys, tmp_path, monkeypatch):
    monkeypatch.setattr("game.save.save_dir", lambda: tmp_path)
    monkeypatch.setattr("game.settings.save_dir", lambda: tmp_path)
    game = App()
    fake_keys.press(pygame.K_RETURN)
    game.step()
    fake_keys.release(pygame.K_RETURN)
    for _ in range(80):
        game.step()
        if game.scenes.top.__class__.__name__ == "GameplayScene":
            break
    player = game.level.player
    fake_keys.press(pygame.K_SPACE)
    for _ in range(8):
        game.step()
        if game.level.current_attack is not None:
            break
    fake_keys.release(pygame.K_SPACE)
    started = time.perf_counter()
    while game.level.current_attack is not None:
        game.step()
    elapsed = time.perf_counter() - started
    visible_ms = player.attack_duration_ms - ATTACK_WINDUP_MS - ATTACK_RECOVERY_MS
    expected_s = visible_ms / 1000
    assert elapsed >= expected_s - 0.15
    assert elapsed < expected_s + 2


def run_headless(args, cwd, timeout):
    env = {**os.environ, "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
    src = str(BASE_DIR / "src")
    previous = env.get("PYTHONPATH")
    env["PYTHONPATH"] = src if not previous else src + os.pathsep + previous
    proc = subprocess.Popen(
        [sys.executable, *args],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        return None, out
    return proc.returncode, out


@pytest.mark.parametrize("cwd", [BASE_DIR, BASE_DIR / "assets"])
def test_module_runs_from_any_directory(cwd):
    returncode, out = run_headless(["-m", "game"], cwd, timeout=2)
    assert returncode is None, out.decode(errors="replace")
    assert b"Traceback" not in out


def test_module_runs_from_unrelated_directory(tmp_path):
    script = "from game.app import App; app = App(); [app.step() for _ in range(5)]; print('OK')"
    returncode, out = run_headless(["-c", script], tmp_path, timeout=30)
    assert returncode == 0, out.decode(errors="replace")
    assert out.strip().endswith(b"OK")


def test_package_has_no_working_directory_relative_asset_paths():
    offenders = [
        path
        for path in (BASE_DIR / "src").rglob("*.py")
        if re.search(r"\.\./", path.read_text(encoding="utf-8"))
    ]
    assert offenders == []
