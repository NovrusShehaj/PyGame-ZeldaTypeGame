"""The settings menu driven by input: navigation, remapping, conflicts and cancelling.

Navigation goes through the fake keyboard; a *captured* key has to arrive as a
real ``KEYDOWN`` event, because that is what the capture reads. Each binding
test therefore posts the event and then releases the key, so it is not left
held for the following frame.
"""

import pygame

from game.input import Action, parse_key
from game.scenes.settings_menu import SettingsScene
from game.settings import key_name


def _open(game):
    """Push the settings menu over gameplay and return it."""
    menu = SettingsScene(game)
    game.scenes.push(menu)
    return menu


def _press(game, fake_keys, key: int) -> None:
    """Hold ``key`` for one frame, then release it and settle."""
    fake_keys.press(key)
    game.step()
    fake_keys.release(key)
    game.step()


def _send_key(game, key: int) -> None:
    """Post a real press and release, as the window would, and step twice."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    game.step()
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))
    game.step()


def test_navigation_wraps_both_ways(game, fake_keys):
    menu = _open(game)
    _press(game, fake_keys, pygame.K_UP)
    assert menu.index == len(menu.rows) - 1
    _press(game, fake_keys, pygame.K_DOWN)
    assert menu.index == 0


def test_confirm_on_back_returns_to_the_previous_scene(game, fake_keys):
    menu = _open(game)
    menu.index = menu.rows.index("back")
    _press(game, fake_keys, pygame.K_RETURN)
    assert menu not in game.scenes.stack


def test_confirmation_activates_a_toggle(game, fake_keys):
    menu = _open(game)
    menu.index = menu.rows.index("fps")
    before = game.settings.show_fps
    _press(game, fake_keys, pygame.K_RETURN)
    assert game.settings.show_fps is not before


def test_escape_cancels_a_capture_without_binding(game, fake_keys):
    menu = _open(game)
    menu.index = menu.rows.index("controls")
    _press(game, fake_keys, pygame.K_RETURN)
    action = menu._control_actions[menu._control_index]
    assert menu.capturing == action.value
    before = list(game.settings.keybinds[action.value])

    _press(game, fake_keys, pygame.K_ESCAPE)
    assert menu.capturing is None
    assert "cancelled" in menu.message.lower()
    assert game.settings.keybinds[action.value] == before


def test_a_captured_key_does_not_also_move_the_menu(game, fake_keys):
    """The remap key must be consumed, not treated as navigation."""
    menu = _open(game)
    menu.index = menu.rows.index("controls")
    _press(game, fake_keys, pygame.K_RETURN)
    action = menu._control_actions[menu._control_index]
    assert action is Action.MOVE_UP
    index_before = menu._control_index

    # Up is a menu direction. Re-binding move_up to its own arrow must not also
    # scroll the list, which is what would happen if capture did not consume it.
    _send_key(game, pygame.K_UP)
    assert menu.capturing is None
    assert game.settings.keybinds["move_up"] == ["up"]
    assert menu._control_index == index_before
    assert menu.index == menu.rows.index("controls")


def test_a_conflicting_key_is_rejected_and_explained(game, fake_keys):
    menu = _open(game)
    menu.index = menu.rows.index("controls")
    _press(game, fake_keys, pygame.K_RETURN)  # capturing move_up
    _send_key(game, pygame.K_SPACE)  # attack already owns space
    assert "already bound" in menu.message
    assert game.settings.keybinds["move_up"] != ["space"]


def test_button_capture_binds_and_closes(game):
    menu = _open(game)
    menu.capturing = "magic"
    pygame.event.post(pygame.event.Event(pygame.JOYBUTTONDOWN, button=9, joy=0))
    game.step()
    assert menu.capturing is None
    assert game.settings.buttons["magic"] == 9
    assert "button 9" in menu.message


def test_a_conflicting_button_is_rejected(game):
    menu = _open(game)
    taken = game.settings.buttons["attack"]
    menu.capturing = "magic"
    pygame.event.post(pygame.event.Event(pygame.JOYBUTTONDOWN, button=taken, joy=0))
    game.step()
    assert "already bound" in menu.message
    assert game.settings.buttons["magic"] != taken


def test_browsing_the_control_list_moves_and_returns(game, fake_keys):
    menu = _open(game)
    menu.index = menu.rows.index("controls")
    first = menu._control_index
    _press(game, fake_keys, pygame.K_DOWN)
    assert menu._control_index == (first + 1) % len(menu._control_actions)
    _press(game, fake_keys, pygame.K_UP)
    assert menu._control_index == first
    _press(game, fake_keys, pygame.K_ESCAPE)  # leave the list
    assert menu.index == menu.rows.index("back")


def test_the_menu_paints_over_the_scene(game):
    from game.config import HEIGHT, WIDTH

    menu = _open(game)
    blank = pygame.Surface((WIDTH, HEIGHT))
    blank.fill((0, 0, 0))
    surface = blank.copy()
    menu.draw(surface)
    assert pygame.image.tobytes(surface, "RGB") != pygame.image.tobytes(blank, "RGB")

    menu.message = "a note"
    menu.capturing = "attack"
    menu.draw(surface)  # the message path draws without raising


def test_every_row_has_a_readable_label_and_value(game):
    menu = _open(game)
    for row in menu.rows:
        assert menu.labels[row]
        assert isinstance(menu._value(row), str)
    assert menu._value("master").endswith("%")
    assert menu._value("scale").endswith("x")
    assert ":" in menu._value("controls")


def test_the_default_bindings_survive_a_round_trip_through_names(game):
    """``key_name`` must produce names ``parse_key`` reads back to the same code."""
    for names in game.settings.keybinds.values():
        for name in names:
            code = parse_key(name)
            assert parse_key(key_name(code)) == code


def test_remapping_through_the_menu_applies_to_the_live_input(game, fake_keys):
    """A rebind made in the menu works on the next frame, with no restart."""
    menu = _open(game)
    menu.index = menu.rows.index("controls")
    _press(game, fake_keys, pygame.K_RETURN)  # capture the first action
    action = menu._control_actions[menu._control_index]
    assert action is Action.MOVE_UP

    _send_key(game, pygame.K_l)
    assert game.settings.keybinds["move_up"] == ["l"]
    assert game.input._bindings[Action.MOVE_UP] == (pygame.K_l,)

    # Back to gameplay: the new key moves the player up.
    menu.index = menu.rows.index("back")
    _press(game, fake_keys, pygame.K_RETURN)
    assert menu not in game.scenes.stack
    player = game.level.player
    before_y = player.pos.y
    fake_keys.press(pygame.K_l)
    for _ in range(10):
        game.step()
    fake_keys.release(pygame.K_l)
    assert player.pos.y < before_y
