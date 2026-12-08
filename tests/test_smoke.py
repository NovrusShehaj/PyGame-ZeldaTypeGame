import math
import os
import re
import subprocess
import sys
import time

import pygame
import pytest

import main
from paths import BASE_DIR, asset
from settings import FPS, PLAYER_SPAWN_ID, TILESIZE, weapon_data
from support import find_spawn, import_csv_layout

WEAPONS = list(weapon_data)
FACING_KEYS = {
    "up": pygame.K_UP,
    "down": pygame.K_DOWN,
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
}
FRAME_MS = 1000 / FPS
SWITCH_FRAMES = int(200 / FRAME_MS) + 2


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
    weapon = game.level.current_attack
    assert weapon is not None
    frames = 1
    while game.level.current_attack is not None:
        run_frames(game, 1)
        frames += 1
        assert frames < 10 * FPS, "attack never ended"
    return weapon, frames


def assert_lasted(frames: int, duration_ms: int) -> None:
    """The weapon lives ceil(duration / frame) frames, plus one for get_ticks() truncation."""
    ticks = math.ceil(duration_ms / FRAME_MS)
    assert ticks <= frames - 1 <= ticks + 1


def test_smoke_scripted_input(game, fake_keys, capsys):
    player = game.level.player

    # walk in all 4 directions
    steps = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    for facing, key in FACING_KEYS.items():
        before = pygame.Vector2(player.hitbox.center)
        fake_keys.press(key)
        run_frames(game, 10)
        fake_keys.release(key)
        moved = pygame.Vector2(player.hitbox.center) - before
        assert player.status == facing
        assert moved.length() >= 10 * player.speed - 1
        assert moved.normalize() == pygame.Vector2(steps[facing])
    run_frames(game, 1)
    assert player.status == "right_idle"

    # attack in each direction with every weapon, cycling weapons in between
    seen_weapons = []
    for _ in WEAPONS:
        seen_weapons.append(player.weapon)
        for facing in FACING_KEYS:
            weapon, frames = attack(game, fake_keys, facing)
            assert_lasted(frames, player.attack_cooldown + weapon_data[player.weapon]["cooldown"])
            source = pygame.image.load(asset("graphics", "weapons", player.weapon, f"{facing}.png"))
            assert weapon.image.get_size() == source.get_size()
            assert not weapon.alive()
            assert player.status == facing
            run_frames(game, 1)
            assert player.status == f"{facing}_idle"
        press(game, fake_keys, pygame.K_q)
        run_frames(game, SWITCH_FRAMES)
    seen_weapons.append(player.weapon)
    assert seen_weapons == WEAPONS + [WEAPONS[0]]

    # magic
    press(game, fake_keys, pygame.K_LCTRL)
    assert player.attacking
    assert capsys.readouterr().out == "magic\n"
    run_frames(game, math.ceil(player.attack_duration / FRAME_MS) + 2)
    assert not player.attacking


def test_player_spawns_at_map_marker(game):
    layout = import_csv_layout(asset("map", "map_Entities.csv"))
    assert find_spawn(layout, PLAYER_SPAWN_ID, TILESIZE) == (2112, 1344)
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
        assert_lasted(count, player.attack_cooldown + weapon_data[weapon]["cooldown"])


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
    group = game.level.visible_sprites
    monkeypatch.setattr(group, "update", lambda: calls.append("update"))
    monkeypatch.setattr(group, "custom_draw", lambda player: calls.append("draw"))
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

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    game.step()
    assert game.level.debug_visible is False
    assert pygame.image.tobytes(game.screen.subsurface((0, 0, 240, 60)), "RGB") == (
        pygame.image.tobytes(clean, "RGB")
    )


def test_esc_and_quit_stop_the_game(game):
    assert game.running is True
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    game.handle_events()
    assert game.running is False
    game.run()
    assert game.running is False


def test_quit_event_stops_the_game(game):
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    game.handle_events()
    assert game.running is False


def test_attack_with_real_clock(display, fake_keys):
    game = main.Game()
    player = game.level.player
    fake_keys.press(pygame.K_SPACE)
    game.step()
    fake_keys.release(pygame.K_SPACE)
    assert game.level.current_attack is not None
    started = time.perf_counter()
    while game.level.current_attack is not None:
        game.step()
    elapsed = time.perf_counter() - started
    expected_s = (player.attack_cooldown + weapon_data[player.weapon]["cooldown"]) / 1000
    assert elapsed >= expected_s - 0.1
    assert elapsed < expected_s + 2


def run_headless(args, cwd, timeout):
    env = {**os.environ, "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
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


@pytest.mark.parametrize(
    "cwd,args",
    [
        (BASE_DIR, ["code/main.py"]),
        (BASE_DIR / "code", ["main.py"]),
    ],
)
def test_main_runs_from_documented_directories(tmp_path, cwd, args):
    returncode, out = run_headless(args, cwd, timeout=2)
    assert returncode is None, out.decode(errors="replace")
    assert b"Traceback" not in out


def test_main_runs_from_unrelated_directory(tmp_path):
    script = (
        f"import sys; sys.path.insert(0, {str(BASE_DIR / 'code')!r}); "
        "import main; game = main.Game(); "
        "[game.step() for _ in range(10)]; print('OK')"
    )
    returncode, out = run_headless(["-c", script], tmp_path, timeout=30)
    assert returncode == 0, out.decode(errors="replace")
    assert out.strip().endswith(b"OK")


def test_code_has_no_working_directory_relative_asset_paths():
    offenders = [
        path
        for path in (BASE_DIR / "code").glob("*.py")
        if re.search(r"\.\./", path.read_text(encoding="utf-8"))
    ]
    assert offenders == []
